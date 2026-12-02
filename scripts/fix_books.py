# Run with: odoo-bin shell -c odoo.conf -d YOUR_DB < fix_books.py
# Makes books (and optionally cafe items) available in POS, and gives books with no stock an initial quantity.
# Safe to re-run: books that already have stock are left untouched.
DEFAULT_QTY = 5            # stock given to books that currently have 0 in the main warehouse
INCLUDE_CAFE_IN_POS = True # also make drinks/pastries (DR-/PA- references) available in POS
BOOK_CATEGORIES = ['Romans', 'Essais', 'Poésie', 'Théâtre', 'Jeunesse', 'BD']
env = env(user=env.ref('base.user_admin').id)

def fix_books():
    T = env['product.template']
    has_pos = 'available_in_pos' in T._fields
    books = T.search(['|', ('default_code', '=like', 'BK-%'), ('categ_id.name', 'in', BOOK_CATEGORIES)])
    print("Books found:", len(books))
    vals = {'sale_ok': True, 'type': 'consu', 'is_storable': True}
    if has_pos:
        vals['available_in_pos'] = True
    else:
        print("POS module not installed: skipping 'available in POS'.")
    books.write(vals)
    if INCLUDE_CAFE_IN_POS and has_pos:
        cafe = T.search(['|', ('default_code', '=like', 'DR-%'), ('default_code', '=like', 'PA-%')])
        cafe.write({'sale_ok': True, 'available_in_pos': True})
        print("Cafe items made available in POS:", len(cafe))
    warehouse = env['stock.warehouse'].search([('company_id', '=', env.company.id)], limit=1)
    location = warehouse.lot_stock_id
    Quant = env['stock.quant']
    new_quants = Quant
    for product in books.product_variant_ids:
        quants = Quant.search([('product_id', '=', product.id), ('location_id', 'child_of', location.id)])
        if sum(quants.mapped('quantity')) <= 0:
            new_quants |= Quant.with_context(inventory_mode=True).create({
                'product_id': product.id,
                'location_id': location.id,
                'inventory_quantity': DEFAULT_QTY,
            })
    new_quants.action_apply_inventory()
    print("Books given an initial stock of %s: %s" % (DEFAULT_QTY, len(new_quants)))

fix_books()
env.cr.commit()
print("Done.")