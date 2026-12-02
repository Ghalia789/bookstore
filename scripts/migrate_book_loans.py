# Run from the Odoo folder:
# python odoo-bin shell -c odoo.conf -d YOUR_DB < migrate_loan_types.py

from collections import defaultdict

from odoo import fields
from odoo.exceptions import UserError

env = env(user=env.ref('base.user_admin').id)

Loan = env['bookstore.loan']
Quant = env['stock.quant']
reading = env.ref('bookstore.location_reading_corner')
take_home = env.ref('bookstore.location_take_home')

loans = Loan.search([('state', 'in', ('borrowed', 'returned'))])
loan_types = {}
moves = []
needed_qty = defaultdict(float)

# Classify records and check all required stock transfers before changing anything.
for loan in loans:
    if not loan.date_loan or not loan.date_due:
        raise UserError("Cannot classify loan %s: missing loan date or return date." % loan.name)

    loan_day = fields.Datetime.context_timestamp(loan, loan.date_loan).date()
    if loan.date_due == loan_day:
        loan_type = 'on_site'
        destination = reading
    elif loan.date_due > loan_day:
        loan_type = 'take_home'
        destination = take_home
    else:
        raise UserError("Cannot classify loan %s: its return date is before its loan date." % loan.name)

    loan_types[loan.id] = loan_type

    if loan.state != 'borrowed':
        continue
    if not loan.picking_out_id:
        raise UserError("Cannot locate the active book for loan %s: no outgoing transfer." % loan.name)

    source = loan.picking_out_id.location_dest_id
    if source != destination:
        moves.append((loan, source, destination))
        needed_qty[(loan.company_id.id, source.id, loan.product_id.id)] += 1

for (company_id, source_id, product_id), required in needed_qty.items():
    company = env['res.company'].browse(company_id)
    source = env['stock.location'].browse(source_id)
    product = env['product.product'].browse(product_id)
    available = Quant.with_company(company)._get_available_quantity(product, source)
    if available < required:
        raise UserError(
            "Not enough stock to migrate %s at %s: need %s, have %s."
            % (product.display_name, source.display_name, required, available)
        )

move_by_loan = {loan.id: (source, destination) for loan, source, destination in moves}
moved = 0

for loan in loans:
    loan.write({'loan_type': loan_types[loan.id]})

    if loan.id in move_by_loan:
        source, destination = move_by_loan[loan.id]
        picking = loan._do_transfer(source, destination)
        loan.message_post(
            body="Migration de l'emprunt : transfert de stock %s."
            % picking.name
        )
        moved += 1

env.cr.commit()
print("Loans classified:", len(loans))
print("Active loan copies moved:", moved)
print("Done.")