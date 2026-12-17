# -*- coding: utf-8 -*-
{
    'name': 'Script Shop Management',
    'version': '19.0.4.0.0',
    'summary': "Manage your local shops: products, purchases, stock, expenses and debts linked to the accounting, "
               "estimated net profit and a dashboard with charts",
    'description': """
Script Shop Management
======================
Manage your local shops (Point of Sale configurations) from a single Odoo application.

* Flag any Point of Sale as a shop and give it an image.
* Choose in which shops each product is available: a shop's cash register only loads its own products.
* Set a destination shop on purchase orders and stock transfers.
* Stock menu: the products of each shop as cards (in stock / low stock / out of stock) and Transfers history.
* Expenses of each shop (rent, electricity, repairs, transport...), linked to the accounting: the confirmation creates
  the vendor bill and its payment from a cash, mobile money or bank journal, or a shop debt when it is paid later.
  A product loss takes the products out of the stock of the shop (stock scrap).
* Debts in both ways, linked to the accounting: customers who still owe money (credit sales) and debts of the
  shop. A debt on an order reuses the invoice of the order, a debt without an order creates its invoice. Each
  payment is a native payment reconciled with the invoice. Due dates, partial payments, overdue filters.
* Dashboard for the managers: one card per shop (and one for all shops) with a period selector, purchases, local
  sales, real turnover collected, stock, estimated net profit or loss, expenses and debts to date. Indicators open
  the matching lists.
* Charts: turnover, purchases and expenses curves, turnover by shop, expenses by type, detail by shop with its
  debts, best and least selling products.
* Two profiles: User (records the sales, purchases, expenses and debts, only sees his own in the menus of the
  module) and Manager (sees everything, dashboard, cancellations, setup). "Recorded By" on every record.
* Multi-company rules. English and French translations.

Do you also sell online? The paid extension "Script Shop Management Pro" manages your local and online shops together:
websites as shops, shared stock, one list for all the orders, online against local comparison.
""",
    'author': 'Script Consulting',
    'maintainer': 'Script Consulting',
    'website': 'https://maxtemat.github.io/script-consulting',
    'category': 'Sales/Point of Sale',
    'license': 'LGPL-3',
    'depends': ['point_of_sale', 'purchase', 'stock', 'account'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/shop_expense_type_data.xml',
        'views/pos_config_views.xml',
        'views/product_template_views.xml',
        'views/purchase_order_views.xml',
        'views/stock_picking_views.xml',
        'views/purchase_order_list_views.xml',
        'views/pos_order_list_views.xml',
        'views/shop_expense_views.xml',
        'views/shop_debt_views.xml',
        'views/shop_stock_views.xml',
        'views/shop_stock_move_views.xml',
        'views/shop_dashboard_views.xml',
        'views/shop_menus.xml',
    ],
    'images': [
        'static/description/screenshot_2_dashboard.jpg',
        'static/description/screenshot_5_charts.jpg',
        'static/description/screenshot_4_expenses.jpg',
        'static/description/screenshot_6_debts.jpg',
        'static/description/screenshot_7_stock.jpg',
        'static/description/screenshot_1_shops.jpg',
        'static/description/screenshot_3_purchases.jpg',
    ],
    'assets': {
        'web.assets_backend': [
            'script_shop_management/static/src/dashboard/shop_dashboard.js',
            'script_shop_management/static/src/dashboard/shop_dashboard.xml',
            'script_shop_management/static/src/dashboard/shop_dashboard.scss',
            'script_shop_management/static/src/stock/shop_stock_kanban.scss',
        ],
    },
    'application': True,
    'installable': True,
}
