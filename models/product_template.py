from odoo import api, fields, models, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    isbn = fields.Char(string="ISBN", copy=False)
    author_ids = fields.Many2many(
        'bookstore.author', 'bookstore_author_product_rel',
        'product_tmpl_id', 'author_id', string="Auteurs")
    loan_ids = fields.One2many('bookstore.loan', 'product_tmpl_id', string="Historique des emprunts")
    loan_count = fields.Integer(string="Emprunts", compute='_compute_loan_count')
    borrowed_count = fields.Integer(string="Exemplaires actuellement empruntés", compute='_compute_loan_count')

    @api.depends('loan_ids.state')
    def _compute_loan_count(self):
        for tmpl in self:
            loans = tmpl.loan_ids.filtered(lambda l: l.state != 'draft')
            tmpl.loan_count = len(loans)
            tmpl.borrowed_count = len(loans.filtered(lambda l: l.state == 'borrowed'))

    def action_view_loans(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Emprunts de %s", self.display_name),
            'res_model': 'bookstore.loan',
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'domain': [('product_tmpl_id', '=', self.id), ('state', '!=', 'draft')],
        }
