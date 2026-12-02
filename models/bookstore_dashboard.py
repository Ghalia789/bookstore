from collections import Counter
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.tools.misc import formatLang

from .dashboard_render import render_dashboard


class BookstoreDashboard(models.TransientModel):
    """Écran d'accueil : indicateurs, graphique et historique récent (calculés à l'ouverture)."""
    _name = 'bookstore.dashboard'
    _description = "Tableau de bord Bookstore"

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    dashboard_html = fields.Html(compute='_compute_dashboard_html', sanitize=False)

    def _local(self, dt):
        return fields.Datetime.context_timestamp(self, dt)

    def _stock_location(self):
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        return warehouse.lot_stock_id

    def _collect(self):
        Loan = self.env['bookstore.loan']
        Quant = self.env['stock.quant']
        Line = self.env['sale.order.line']
        MoveLine = self.env['stock.move.line']
        today = fields.Date.context_today(self)
        first_day = fields.Datetime.to_datetime(today.replace(day=1))
        stock_loc = self._stock_location()

        # --- indicateurs ---
        pos_domain = [('order_id.state', 'in', ('paid', 'done', 'invoiced')),
                      ('order_id.date_order', '>=', first_day)]
        PosLine = self.env['pos.order.line']
        sold = PosLine.search(pos_domain + [('product_id.default_code', '=like', 'BK-%')])
        fees = PosLine.search(pos_domain + [('product_id.type', '=', 'service')])
        kpis = {
            'titles': self.env['product.template'].search_count([('default_code', '=like', 'BK-%')]),
            'qty_stock': sum(Quant.search([('location_id', 'child_of', stock_loc.id), ('product_id.default_code', '=like', 'BK-%')]).mapped('quantity')),
            'loans_on_site': Loan.search_count([('state', '=', 'borrowed'), ('loan_type', '=', 'on_site')]),
            'loans_take_home': Loan.search_count([('state', '=', 'borrowed'), ('loan_type', '=', 'take_home')]),
            'loans_late': Loan.search_count([('state', '=', 'borrowed'), ('date_due', '<', today)]),
            'sold_month': sum(sold.mapped('qty')),
            'fees_month': formatLang(self.env, sum(fees.mapped('price_subtotal')),
                                     currency_obj=self.env.company.currency_id),
        }

        # --- mouvements des 7 derniers jours (lignes de mouvement terminées) ---
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]
        start = fields.Datetime.to_datetime(days[0]) - timedelta(days=1)
        counts = Counter()
        for line in MoveLine.search([('state', '=', 'done'), ('product_id.default_code', '=like', 'BK-%'),
                                     ('date', '>=', start)]):
            counts[(self._local(line.date).date(), line.bookstore_move_type)] += line.quantity
        chart_days = [{'label': d.strftime('%d/%m'), 'loan': counts[(d, 'loan')],
                       'return': counts[(d, 'return')], 'sale': counts[(d, 'sale')]} for d in days]

        # --- top livres empruntés, retards, historique récent ---
        top = Loan._read_group([('state', '!=', 'draft')], ['product_id'], ['__count'],
                               order='__count desc', limit=5)
        late = Loan.search([('state', '=', 'borrowed'), ('date_due', '<', today)],
                           order='date_due', limit=5)
        recent = MoveLine.search([('state', '=', 'done'), ('product_id.default_code', '=like', 'BK-%')],
                                 order='date desc, id desc', limit=10)
        return {
            'updated': self._local(fields.Datetime.now()).strftime('%d/%m/%Y %H:%M'),
            'kpis': kpis,
            'days': chart_days,
            'top_books': [(product.display_name, count) for product, count in top],
            'late': [{'ref': l.name, 'partner': l.partner_id.display_name, 'book': l.product_id.display_name,
                      'due': l.date_due.strftime('%d/%m/%Y')} for l in late],
            'recent': [{'date': self._local(m.date).strftime('%d/%m %H:%M'), 'type': m.bookstore_move_type,
                        'book': m.product_id.display_name, 'src': m.location_id.display_name,
                        'dest': m.location_dest_id.display_name, 'picking': m.picking_id.name or ''}
                       for m in recent],
        }

    @api.depends_context('company', 'uid')
    def _compute_dashboard_html(self):
        html = render_dashboard(self._collect())
        for rec in self:
            rec.dashboard_html = html

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    @api.model
    def action_open_dashboard(self):
        record = self.create({})
        return {
            'type': 'ir.actions.act_window',
            'name': _("Tableau de bord"),
            'res_model': self._name,
            'res_id': record.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }

    def action_refresh(self):
        """Bouton « Actualiser » : rouvre un tableau de bord recalculé."""
        return self.env['bookstore.dashboard'].action_open_dashboard()

    def action_new_loan(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _("Nouvel emprunt"),
            'res_model': 'bookstore.loan',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }
