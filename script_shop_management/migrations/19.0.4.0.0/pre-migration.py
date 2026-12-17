# -*- coding: utf-8 -*-
PRO, FREE = 'script_shop_management_pro', 'script_shop_management'

# Views, menus, rights and data that came with the Pro before version 4
RECORDS = (
    'shop_debt_%', 'shop_stock_%', 'menu_shop_stock%', 'menu_shop_debts%', 'access_shop_debt_%', 'access_shop_stock_%',
    'expense_type_product_loss',
    'model_shop_debt%', 'model_shop_stock%', 'field_shop_debt%', 'field_shop_stock%',
    'selection__shop_debt%', 'selection__shop_stock%',
)


def migrate(cr, version):
    """The debts, the accounting of the expenses and the stock of the shops were in the Pro: they are now in this
    module. Their records change module, so that the update keeps them instead of creating them again."""
    cr.execute("""
        UPDATE ir_model_data data
           SET module = %s
         WHERE data.module = %s
           AND data.name LIKE ANY(%s)
           AND data.name NOT LIKE %s
           AND data.name NOT LIKE %s
           AND NOT EXISTS (SELECT 1 FROM ir_model_data other WHERE other.module = %s AND other.name = data.name)
    """, [FREE, PRO, [name.replace('_', r'\_') for name in RECORDS], r'%\_\_shop\_website\_id', r'%\_\_sale\_order\_id', FREE])
