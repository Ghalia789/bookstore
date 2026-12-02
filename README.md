# Bookstore - Cafe / Bookshop

An Odoo 18 application for managing book metadata, customer loans, book stock movements, and operational reporting. The module integrates with Odoo products, inventory, sales, and contacts.

## What the module provides

### Book and author catalog

- Extends product templates with an ISBN (not copied when duplicating a product), linked authors, a count of active loan records, and a loan history. Each loan record represents one copy; draft loans are excluded from the loan count.
- Provides an Authors menu with author name, nationality, linked books, and a computed book count. Author names must be unique.
- The loan product selector and bookstore-specific dashboard/movement reports identify books by an internal reference (`default_code`) beginning with `BK-`. The separate `link_authors.py` helper also selects books using this prefix.
- From a book's product form, the loan smart button opens its non-draft loan records; the form also shows the current active-loan count and a read-only loan history.

### Customer loans

- Creates loan records for a customer and a book product variant. Each record gets a reference such as `EMP/00001`.
- Supports two loan types:
  - **On-site:** the due date is set to today and the book is transferred to the Reading Corner.
  - **Take-home:** the due date defaults to seven days from today and can be set before the loan is validated; the book is transferred to the External Loans location.
- Loan states are **Draft**, **Borrowed**, and **Returned**. A draft can be validated with **Borrow**; an active loan can be completed with **Return**.
- Validating a loan checks that at least one unit is available in the company's warehouse stock, then creates and validates an internal stock transfer for one unit. Returning a loan transfers one unit back to warehouse stock.
- Stores the outbound and return transfers, loan and return timestamps, due date, and company. The record's chatter tracks changes to the customer, book, loan type, due date, and state, and logs each stock movement.
- Flags overdue active loans and highlights them in the loan list. Search filters are available for borrowed, overdue, and returned records, with grouping by customer, loan type, or state.
- A PDF loan ticket can be printed with the customer, book, loan type, ISBN (when present), dates, state, and return instructions.
- The list is ordered newest first; returned loans are visually muted, and active overdue loans are highlighted. The loan analysis graph groups by loan week and state; its pivot groups by book and state.

### Dashboard and analysis

The **Dashboard > Home** screen calculates its figures when opened and provides **Refresh** and **New Loan** actions. It includes:

- Number of catalog titles and quantity in the warehouse stock location.
- Current on-site loans, take-home loans, and overdue loans.
- Book units sold and service-item subtotals from point-of-sale orders in paid, done, or invoiced states for the current month.
- A seven-day chart of completed stock-movement quantities for book loans, returns, and sales, shown in the user's local date.
- The five books with the most non-draft loan records (each record counts once).
- Up to five overdue loans, ordered by due date, and the ten most recent completed book stock movements.

Other Dashboard menus provide:

- **Where are the books?** A pivot of positive stock quantities by book and internal location.
- **Movement History:** completed `BK-` book stock movements in list, graph, or pivot views. Movements are classified as loan, return, sale, receipt, or other; filters include this month and each movement type.
- **Loan Analysis:** non-draft loans in graph, pivot, or list views.
- Movement history classifies a move into the Reading Corner or External Loans as a loan, a move out of either location as a return, a move to a customer location as a sale, and a move from a supplier location as a receipt. Other moves are classified as other.

### Security roles

- **Cashier (Caissier):** can read authors; create, read, and edit loans but cannot delete them; and use the dashboard. The role also implies Odoo internal-user, stock-user, and sales-user groups.
- **Manager (Gérant):** inherits the cashier role and has full create/read/edit/delete access to authors and loans. The module assigns the Odoo root and admin users to this group.
- The Bookstore menu is visible to cashier and manager group members.

## Setup and operating notes

- Install the module with its declared Odoo dependencies: `base`, `mail`, `product`, `stock`, and `sale`.
- Enable **Storage Locations** in Inventory so internal transfers can be used. The module creates the **Reading Corner** and **External Loans** internal locations and an `EMP/` loan sequence.
- A warehouse for the loan's company and an internal transfer operation type must be available. Loan validation fails with an explicit error if stock, warehouse, or transfer setup is missing.
- The dashboard reads `pos.order.line` to calculate its monthly POS figures. Point of Sale should be installed and configured for the dashboard to open successfully; it is not listed as a declared dependency in this module's manifest.
- The on-site ticket advises returning the book to the Reading Corner today. The take-home ticket advises returning it there before the due date.
- The loan ticket is a report bound to loan records and is available from the record's print/report actions.
- The module adds access-control entries for its author, loan, and dashboard models. It does not declare record rules in this module.

## Administrative shell helpers

These are standalone scripts, not automatic installation steps. Run them from an Odoo shell connected to the intended database, with administrator access. The scripts commit their changes to the database.

| Script | Purpose and behavior |
|---|---|
| `fix_books.py` | Run with `odoo-bin shell -c odoo.conf -d YOUR_DB < fix_books.py`. Selects products whose reference starts with `BK-` or whose category is one of Romans, Essais, Poésie, Théâtre, Jeunesse, or BD. Marks them sellable, consumable, and storable; enables POS availability when that field exists. By default, also enables POS availability for `DR-`/`PA-` cafe items. Gives book variants five units in the current company's first warehouse only when their total quantity in that warehouse is zero or less. Existing positive stock is left unchanged; the quantity and cafe option are configurable at the top of the script. |
| `fix_cafe.py` | Sets products with `DR-` or `PA-` references to non-storable. This is a separate correction from `fix_books.py`. |
| `link_authors.py` | For `BK-` products whose name contains ` - `, reads author names from the portion after the last separator, splits names on ` et `, creates missing author records, and links them to the book. Products without that separator are skipped. It does not infer nationality. |
| `migrate_book_loans.py` | Run with `python odoo-bin shell -c odoo.conf -d YOUR_DB < migrate_book_loans.py`. For existing borrowed/returned loans, infers on-site vs take-home from the loan and due dates, with an explicit `EMP/00007` override. It pre-checks required stock transfers and available quantities before writing; active loans with an unexpected outgoing location are transferred to the inferred destination. Missing dates, an active loan without an outgoing transfer, insufficient stock, or an unclassified date order stop the migration with an error. Add confirmed exceptions to `MANUAL_LOAN_TYPES` before rerunning. |

`fix_books.py` and `link_authors.py` are designed to be safe to rerun for their described changes. Review the target database, company, products, and stock before running any helper; they make committed data changes rather than providing UI actions.

## Main navigation

- **Bookstore > Dashboard:** Home, Where are the books?, Movement History, and Loan Analysis.
- **Bookstore > Loans:** create and manage loan records.
- **Bookstore > Authors:** manage authors and their book links.
