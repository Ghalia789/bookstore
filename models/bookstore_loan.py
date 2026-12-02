from datetime import timedelta

from odoo import Command, api, fields, models, _
from odoo.exceptions import UserError


class BookstoreLoan(models.Model):
    _name = 'bookstore.loan'
    _inherit = ['mail.thread']
    _description = "Emprunt de livre"
    _order = 'id desc'

    name = fields.Char(string="Référence", readonly=True, copy=False,
                       default=lambda self: _("Nouveau"))
    partner_id = fields.Many2one('res.partner', string="Client", required=True, tracking=True)
    product_id = fields.Many2one(
        'product.product', string="Livre", required=True, tracking=True,
        domain="[('default_code', '=like', 'BK-%')]")
    product_tmpl_id = fields.Many2one(
        'product.template', related='product_id.product_tmpl_id', store=True, string="Fiche livre")
    loan_type = fields.Selection(
        [('on_site', "Sur place"), ('take_home', "À emporter")],
        string="Type d'emprunt", required=True, default='take_home', tracking=True)
    date_loan = fields.Datetime(string="Date d'emprunt", readonly=True, copy=False)
    date_due = fields.Date(
        string="Retour prévu", required=True, tracking=True,
        default=lambda self: fields.Date.context_today(self) + timedelta(days=7))
    date_return = fields.Datetime(string="Date de retour", readonly=True, copy=False)
    state = fields.Selection(
        [('draft', "Brouillon"), ('borrowed', "Emprunté"), ('returned', "Retourné")],
        string="État", default='draft', required=True, copy=False, tracking=True)
    picking_out_id = fields.Many2one('stock.picking', string="Transfert aller", readonly=True, copy=False)
    picking_in_id = fields.Many2one('stock.picking', string="Transfert retour", readonly=True, copy=False)
    is_late = fields.Boolean(string="En retard", compute='_compute_is_late')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    @api.depends('state', 'date_due')
    def _compute_is_late(self):
        today = fields.Date.context_today(self)
        for loan in self:
            loan.is_late = loan.state == 'borrowed' and bool(loan.date_due) and loan.date_due < today

    @api.onchange('loan_type')
    def _onchange_loan_type(self):
        today = fields.Date.context_today(self)
        for loan in self:
            loan.date_due = today if loan.loan_type == 'on_site' else today + timedelta(days=7)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("Nouveau")) == _("Nouveau"):
                vals['name'] = self.env['ir.sequence'].next_by_code('bookstore.loan') or _("Nouveau")
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Emplacements
    # ------------------------------------------------------------------
    def _get_stock_location(self):
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1)
        if not warehouse:
            raise UserError(_("Aucun entrepôt trouvé pour cette société."))
        return warehouse.lot_stock_id

    def _get_reading_location(self):
        return self.env.ref('bookstore.location_reading_corner')

    def _get_take_home_location(self):
        return self.env.ref('bookstore.location_take_home')

    # ------------------------------------------------------------------
    # Transfert interne entre le stock, la salle de lecture et les emprunts sortants
    # ------------------------------------------------------------------
    def _do_transfer(self, src, dest):
        """Crée et valide un transfert interne d'une unité du livre."""
        self.ensure_one()
        picking_type = self.env['stock.picking.type'].with_context(active_test=False).search(
            [('code', '=', 'internal'), ('warehouse_id.company_id', '=', self.company_id.id)],
            limit=1)
        if not picking_type:
            raise UserError(_("Aucun type de transfert interne. Activez « Emplacements de "
                              "stockage » dans les réglages de l'inventaire."))
        picking = self.env['stock.picking'].create({
            'picking_type_id': picking_type.id,
            'location_id': src.id,
            'location_dest_id': dest.id,
            'partner_id': self.partner_id.id,
            'origin': self.name,
            'move_ids': [Command.create({
                'name': self.product_id.display_name,
                'product_id': self.product_id.id,
                'product_uom_qty': 1.0,
                'product_uom': self.product_id.uom_id.id,
                'location_id': src.id,
                'location_dest_id': dest.id,
            })],
        })
        picking.action_confirm()
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        picking.with_context(skip_immediate=True, skip_backorder=True,
                             skip_sms=True).button_validate()
        if picking.state != 'done':
            raise UserError(_("Le transfert de stock %s n'a pas pu être validé.", picking.name))
        return picking

    # ------------------------------------------------------------------
    # Boutons
    # ------------------------------------------------------------------
    def action_borrow(self):
        for loan in self:
            if loan.state != 'draft':
                raise UserError(_("Seul un emprunt en brouillon peut être validé."))
            stock_loc = loan._get_stock_location()
            available = self.env['stock.quant']._get_available_quantity(loan.product_id, stock_loc)
            if available < 1:
                raise UserError(_("« %s » n'a pas de stock disponible : emprunt impossible.",
                                  loan.product_id.display_name))
            if loan.loan_type == 'on_site':
                destination = loan._get_reading_location()
                due_date = fields.Date.context_today(loan)
            else:
                destination = loan._get_take_home_location()
                due_date = loan.date_due
            picking = loan._do_transfer(stock_loc, destination)
            loan.write({
                'picking_out_id': picking.id,
                'state': 'borrowed',
                'date_loan': fields.Datetime.now(),
                'date_due': due_date,
            })
            loan.message_post(body=_(
                "Livre sorti du rayon : %(src)s → %(dest)s (transfert %(picking)s).",
                src=stock_loc.display_name, dest=picking.location_dest_id.display_name,
                picking=picking.name))

    def action_return(self):
        for loan in self:
            if loan.state != 'borrowed':
                raise UserError(_("Seul un livre emprunté peut être retourné."))
            if not loan.picking_out_id:
                raise UserError(_("Aucun transfert de sortie n'est associé à cet emprunt."))
            loan_location = (loan._get_reading_location() if loan.loan_type == 'on_site'
                             else loan._get_take_home_location())
            picking = loan._do_transfer(loan_location, loan._get_stock_location())
            loan.write({
                'picking_in_id': picking.id,
                'state': 'returned',
                'date_return': fields.Datetime.now(),
            })
            loan.message_post(body=_(
                "Livre remis en rayon : %(src)s → %(dest)s (transfert %(picking)s).",
                src=loan_location.display_name, dest=picking.location_dest_id.display_name,
                picking=picking.name))
