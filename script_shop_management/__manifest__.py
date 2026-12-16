# -*- coding: utf-8 -*-
{
    'name': 'Script Shop Management',
    'version': '19.0.3.1.0',
    'summary': "Manage your local shops from one place: products per shop, purchases, expenses, "
               "User and Manager profiles and a dashboard with charts",
    'description': """
Script Shop Management
======================
Manage your local shops (Point of Sale configurations) from a single Odoo application.

* Flag any Point of Sale as a shop and give it an image.
* Choose in which shops each product is available: a shop's cash register only loads its own products.
* Set a destination shop on purchase orders and stock transfers.
* Miscellaneous expenses of each shop (rent, electricity, repairs, transport...), with expense types.
* Two profiles: User (records the sales, purchases and expenses, only sees his own in the menus of the
  module) and Manager (sees everything, dashboard, cancellations, setup). "Recorded By" on the orders,
  purchases and expenses.
* Dashboard for the managers: one card per shop (and one for all shops) with a period selector, purchases,
  local sales, stock and expenses. Indicators open the matching lists.
* Charts: turnover, purchases and expenses curves, turnover by shop, expenses by type, detail by shop,
  best and least selling products.
* Charts: turnover, purchases and expenses curves, turnover by shop, expenses by type, detail by shop,
  best and least selling products.
* Dedicated Purchases, Orders and Expenses menus with quick search by shop, product and user.
* English and French translations.

Looking for local and online shops, shared stock, sales analysis, expenses and debts linked to the accounting, the real
turnover collected and the estimated net profit? See the paid extension "Script Shop Management Pro".
""",
    'author': 'Script Consulting',
    'maintainer': 'Script Consulting',
    'website': 'https://maxtemat.github.io/script-consulting',
    'category': 'Sales/Point of Sale',
    'license': 'LGPL-3',
    'depends': ['point_of_sale', 'purchase', 'stock'],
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
        'views/shop_dashboard_views.xml',
        'views/shop_menus.xml',
    ],
    'images': [
        'static/description/screenshot_2_dashboard.jpg',
        'static/description/screenshot_5_charts.jpg',
        'static/description/screenshot_1_shops.jpg',
        'static/description/screenshot_3_purchases.jpg',
        'static/description/screenshot_4_expenses.jpg',
    ],
    'assets': {
        'web.assets_backend': [
            'script_shop_management/static/src/dashboard/shop_dashboard.js',
            'script_shop_management/static/src/dashboard/shop_dashboard.xml',
            'script_shop_management/static/src/dashboard/shop_dashboard.scss',
        ],
    },
    'application': True,
    'installable': True,
}
