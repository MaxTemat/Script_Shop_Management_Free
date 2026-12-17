# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    is_shop_warehouse = fields.Boolean(
        string="Is the Stock of a Shop",
        compute='_compute_is_shop_warehouse',
        search='_search_is_shop_warehouse',
    )

    @api.model
    def _get_shop_warehouses(self):
        """Warehouses that are the stock of a shop."""
        return self.env['pos.config'].sudo().search([('is_shop', '=', True)]).picking_type_id.warehouse_id

    def _compute_is_shop_warehouse(self):
        shop_warehouses = self._get_shop_warehouses()
        for warehouse in self:
            warehouse.is_shop_warehouse = warehouse in shop_warehouses

    @api.model
    def _search_is_shop_warehouse(self, operator, value):
        # the ORM may give '=' as 'in' [True]: handle =, !=, in and not in
        if operator not in ('=', '!=', 'in', 'not in'):
            raise NotImplementedError(operator)
        values = value if isinstance(value, (list, tuple, set)) else [value]
        positive = (operator in ('=', 'in')) == any(values)
        return [('id', 'in' if positive else 'not in', self._get_shop_warehouses().ids)]

    # ---------------------------------------------------- SQL views (stock of the shops)

    @api.model
    def _get_shop_warehouse_queries(self):
        """SELECT queries giving the warehouse of each shop. Hook: an extension adds its shops.

        `website_id` stays empty here: it is the online shop in the Pro extension.
        """
        return ["""
            SELECT spt.warehouse_id AS warehouse_id,
                   cfg.id AS config_id,
                   NULL::integer AS website_id,
                   cfg.name AS shop_name,
                   cfg.company_id AS company_id
              FROM pos_config cfg
              JOIN stock_picking_type spt ON spt.id = cfg.picking_type_id
             WHERE cfg.is_shop AND spt.warehouse_id IS NOT NULL
        """]

    @api.model
    def _get_shop_warehouse_cte(self):
        """`shop_warehouse` table of the SQL views: each warehouse belongs to one shop."""
        return """
            shop_warehouse AS (
                SELECT DISTINCT ON (candidate.warehouse_id)
                       candidate.warehouse_id,
                       candidate.config_id,
                       candidate.website_id,
                       candidate.shop_name,
                       candidate.company_id
                  FROM (%s) candidate
                 ORDER BY candidate.warehouse_id, candidate.config_id NULLS LAST
            )
        """ % " UNION ALL ".join(self._get_shop_warehouse_queries())
