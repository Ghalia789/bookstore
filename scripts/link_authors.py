env = env(user=env.ref('base.user_admin').id)

def link_authors():
    Author = env['bookstore.author']
    books = env['product.template'].search([('default_code', '=like', 'BK-%')])
    created = linked = skipped = 0
    for book in books:
        if ' - ' not in book.name:
            skipped += 1
            continue
        names = [n.strip() for n in book.name.rsplit(' - ', 1)[1].split(' et ') if n.strip()]
        for name in names:
            author = Author.search([('name', '=', name)], limit=1)
            if not author:
                author = Author.create({'name': name})
                created += 1
            if author not in book.author_ids:
                book.write({'author_ids': [(4, author.id)]})
                linked += 1
    print("Books:", len(books), "| authors created:", created, "| links added:", linked, "| skipped (no ' - ' in name):", skipped)

link_authors()
env.cr.commit()
print("Done.")