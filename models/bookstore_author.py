from odoo import api, fields, models


class BookstoreAuthor(models.Model):
    _name = 'bookstore.author'
    _description = "Auteur"
    _order = 'name'

    name = fields.Char(string="Nom", required=True)
    nationality = fields.Char(string="Nationalité")
    book_ids = fields.Many2many(
        'product.template', 'bookstore_author_product_rel',
        'author_id', 'product_tmpl_id', string="Livres")
    book_count = fields.Integer(string="Nombre de livres", compute='_compute_book_count')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', "Cet auteur existe déjà."),
    ]

    @api.depends('book_ids')
    def _compute_book_count(self):
        for author in self:
            author.book_count = len(author.book_ids)
