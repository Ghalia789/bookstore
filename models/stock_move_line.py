from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    bookstore_move_type = fields.Selection(
        [('loan', "Emprunt"), ('return', "Retour"), ('sale', "Vente"),
         ('receipt', "Réception"), ('other', "Autre")],
        string="Type de mouvement", compute='_compute_bookstore_move_type', store=True)

    @api.depends('location_id', 'location_dest_id')
    def _compute_bookstore_move_type(self):
        reading = self.env.ref('bookstore.location_reading_corner', raise_if_not_found=False)
        take_home = self.env.ref('bookstore.location_take_home', raise_if_not_found=False)
        for line in self:
            if ((reading and line.location_dest_id == reading)
                    or (take_home and line.location_dest_id == take_home)):
                move_type = 'loan'
            elif ((reading and line.location_id == reading)
                    or (take_home and line.location_id == take_home)):
                move_type = 'return'
            elif line.location_dest_id.usage == 'customer':
                move_type = 'sale'
            elif line.location_id.usage == 'supplier':
                move_type = 'receipt'
            else:
                move_type = 'other'
            line.bookstore_move_type = move_type
