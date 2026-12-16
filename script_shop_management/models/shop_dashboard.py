# -*- coding: utf-8 -*-
from datetime import datetime, time, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError
from odoo.fields import Domain

SOLD_STATES = ('paid', 'done', 'invoiced')
PURCHASE_STATES = ('purchase', 'done')
TOP_LIMIT = 5


class ShopDashboard(models.AbstractModel):
    """Data provider of the Script Shop Management dashboard (no table).

    A dashboard scope is a local shop (point of sale) or all the local shops. The hooks `_get_scope` and
    `_get_extra_data` let an extension module widen the scope and add indicators.
    """
    _name = 'shop.dashboard'
    _description = "Shop Dashboard"

    # ----------------------------------------------------------------------- access

    @api.model
    def _check_access_group(self):
        """The dashboard shows the sales of the shops: managers only, the users record."""
        if not self.env.user.has_group('script_shop_management.group_shop_manager'):
            raise AccessError(_("Only a manager can open the shop dashboard."))

    @api.model
    def _get_shops(self):
        return self.env['pos.config'].search([('is_shop', '=', True)])

    # ------------------------------------------------------------------------ cards

    @api.model
    def get_shops(self):
        """Cards of the dashboard: all the shops, then each local shop."""
        self._check_access_group()
        company = self.env.company
        shops = self._get_shops()
        cards = [{
            'key': 'all',
            'id': False,
            'website_id': False,
            'name': _("All shops"),
            'image_url': f'/web/image/res.company/{company.id}/logo',
            'shop_count': len(shops),
        }]
        for shop in shops:
            cards.append({
                'key': f'shop_{shop.id}',
                'id': shop.id,
                'website_id': False,
                'name': shop.name,
                'image_url': f'/web/image/pos.config/{shop.id}/shop_image?unique={shop.write_date.timestamp()}'
                             if shop.shop_image else '/web/static/img/placeholder.png',
                'shop_count': 1,
                'local': True,
                'online': False,
            })
        return cards

    # ------------------------------------------------------------------------- data

    @api.model
    def _to_utc(self, day, end=False):
        """Convert a local date (YYYY-MM-DD) to a naive UTC datetime, in the user's timezone."""
        tz = pytz.timezone(self.env.user.tz or 'UTC')
        day = fields.Date.from_string(day)
        local = tz.localize(datetime.combine(day + timedelta(days=1 if end else 0), time.min))
        return local.astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def _get_scope(self, shop_id, website_id=False):
        """Records the indicators are computed on."""
        shops = self.env['pos.config'].browse(shop_id) if shop_id else self._get_shops()
        return {'shops': shops}

    @api.model
    def get_data(self, shop_id, date_from, date_to, website_id=False):
        """Indicators of a local shop, or of all the local shops."""
        self._check_access_group()
        scope = self._get_scope(shop_id, website_id)
        scope.update(start=self._to_utc(date_from), end=self._to_utc(date_to, end=True))
        data = {
            'currency_id': self.env.company.currency_id.id,
            'purchases': self._get_purchases(**scope),
            'sales': self._get_sales(**scope),
            'stock': self._get_stock(**scope),
            'expenses': self._get_expenses(**scope),
            'timeline': self._get_timeline(**scope),
            'by_shop': self._get_by_shop(**scope) if not (shop_id or website_id) else [],
            'top_products': self._get_products(most=True, **scope),
            'flop_products': self._get_products(most=False, **scope),
        }
        data.update(self._get_extra_data(shop_id=shop_id, website_id=website_id, **scope))
        return data

    @api.model
    def _get_extra_data(self, **scope):
        """Hook: indicators added by the extension modules."""
        return {}

    # ----------------------------------------------------------------------- sales

    @api.model
    def _get_sold_orders(self, shops, start, end):
        return self.env['pos.order'].search([
            ('config_id', 'in', shops.ids),
            ('state', 'in', SOLD_STATES),
            ('date_order', '>=', start),
            ('date_order', '<', end),
        ])

    @api.model
    def _get_sales(self, shops, start, end, **kw):
        """Sales of the local shops (point of sale orders, refunds counted as negative orders)."""
        orders = self._get_sold_orders(shops, start, end)
        refunds = orders.filtered('is_refund')
        return {
            'count': len(orders) - len(refunds),
            'refund_count': len(refunds),
            'amount': sum(orders.mapped('amount_total')),
        }

    # -------------------------------------------------------------------- purchases

    @api.model
    def _get_purchase_shop_domain(self, shops, **kw):
        return [('shop_id', 'in', shops.ids)]

    @api.model
    def _get_purchase_orders(self, shops, start, end, **kw):
        domain = [
            ('state', 'in', PURCHASE_STATES),
            ('date_approve', '>=', start),
            ('date_approve', '<', end),
            *self._get_purchase_shop_domain(shops, **kw),
        ]
        return self.env['purchase.order'].search(domain)

    @api.model
    def _get_purchases(self, shops, start, end, **kw):
        orders = self._get_purchase_orders(shops, start, end, **kw)
        return {'count': len(orders), 'amount': sum(orders.mapped('amount_total'))}

    # ------------------------------------------------------------------------ stock

    @api.model
    def _get_warehouses(self, shops, **kw):
        return shops.picking_type_id.warehouse_id

    @api.model
    def _get_received_shop_domain(self, shops, **kw):
        return [('shop_id', 'in', shops.ids)]

    @api.model
    def _get_stock(self, shops, start, end, **kw):
        locations = self._get_warehouses(shops, **kw).lot_stock_id
        quants = self.env['stock.quant'].search([('location_id', 'child_of', locations.ids)]) if locations else \
            self.env['stock.quant']
        received = self.env['stock.picking'].search_count([
            ('state', '=', 'done'),
            ('date_done', '>=', start),
            ('date_done', '<', end),
            ('picking_type_code', '=', 'incoming'),  # receipts only, not the deliveries to the customers
            *self._get_received_shop_domain(shops, **kw),
        ])
        return {
            'quantity': sum(quants.mapped('quantity')),
            'value': sum(q.quantity * q.product_id.standard_price for q in quants),
            'received_transfers': received,
        }

    # --------------------------------------------------------------------- expenses

    @api.model
    def _get_day_range(self, start, end):
        """First and last local day of a period given in UTC."""
        tz = pytz.timezone(self.env.user.tz or 'UTC')
        first = pytz.utc.localize(start).astimezone(tz).date()
        last = pytz.utc.localize(end - timedelta(seconds=1)).astimezone(tz).date()
        return first, last

    @api.model
    def _get_expense_shop_domain(self, shops, **kw):
        return Domain('shop_id', 'in', shops.ids)

    @api.model
    def _get_confirmed_expenses(self, shops, start, end, **kw):
        first, last = self._get_day_range(start, end)
        return self.env['shop.expense'].search(Domain([
            ('state', '=', 'confirmed'),
            ('date', '>=', first),
            ('date', '<=', last),
            ('company_id', 'in', self.env.companies.ids),
        ]) & Domain(self._get_expense_shop_domain(shops, **kw)))

    @api.model
    def _get_expenses(self, shops, start, end, **kw):
        """Confirmed expenses of the period, and their split by type."""
        expenses = self._get_confirmed_expenses(shops, start, end, **kw)
        by_type = []
        for expense_type, amount, count in self.env['shop.expense']._read_group(
                [('id', 'in', expenses.ids)], ['type_id'], ['amount:sum', '__count']):
            by_type.append({'id': expense_type.id, 'name': expense_type.name, 'amount': amount, 'count': count})
        by_type.sort(key=lambda line: -line['amount'])
        return {'amount': sum(expenses.mapped('amount')), 'count': len(expenses), 'by_type': by_type}

    # --------------------------------------------------------------------- timeline

    @api.model
    def _get_timeline_bucket(self, start, end):
        """Points of the curves: one per day, or per month on long periods.

        Returns the list of the points, the function giving the point of a local day, and the label format.
        """
        first, last = self._get_day_range(start, end)
        monthly = (last - first).days > 62
        bucket = (lambda day: day.replace(day=1)) if monthly else (lambda day: day)
        keys, day = [], first
        while day <= last:
            if not keys or bucket(day) != keys[-1]:
                keys.append(bucket(day))
            day += timedelta(days=1)
        return keys, bucket, '%m/%Y' if monthly else '%d/%m'

    @api.model
    def _get_curve(self, start, end, values):
        """Curve of (date, amount) pairs. A datetime is in UTC, a date is already a local day."""
        tz = pytz.timezone(self.env.user.tz or 'UTC')
        keys, bucket, _label_format = self._get_timeline_bucket(start, end)
        curve = dict.fromkeys(keys, 0.0)
        for day, amount in values:
            if isinstance(day, datetime):
                day = pytz.utc.localize(day).astimezone(tz).date()
            curve[bucket(day)] += amount
        return [round(curve[key], 2) for key in keys]

    @api.model
    def _get_timeline(self, shops, start, end, **kw):
        """Turnover of the shops (tax excluded, net of refunds), purchases and expenses over the period."""
        keys, _bucket, label_format = self._get_timeline_bucket(start, end)
        return {
            'labels': [key.strftime(label_format) for key in keys],
            'sales': self._get_curve(start, end, [
                (order.date_order, order.amount_total - order.amount_tax)
                for order in self._get_sold_orders(shops, start, end)]),
            'purchases': self._get_curve(start, end, [
                (order.date_approve, order.amount_total)
                for order in self._get_purchase_orders(shops, start, end, **kw)]),
            'expenses': self._get_curve(start, end, [
                (expense.date, expense.amount)
                for expense in self._get_confirmed_expenses(shops, start, end, **kw)]),
        }

    # ---------------------------------------------------------------------- by shop

    @api.model
    def _get_by_shop(self, shops, start, end, **kw):
        """Turnover (tax excluded) and expenses of each shop, for the "all shops" card."""
        orders = self._get_sold_orders(shops, start, end)
        result = []
        for shop in shops:
            shop_orders = orders.filtered(lambda order: order.config_id == shop)
            result.append({
                'id': shop.id,
                'name': shop.name,
                'amount': round(sum(shop_orders.mapped('amount_total')) - sum(shop_orders.mapped('amount_tax')), 2),
                'expenses': self._get_expenses(shop, start, end)['amount'],
            })
        return result

    # --------------------------------------------------------------------- products

    @api.model
    def _get_sold_quantities(self, shops, start, end, **kw):
        """Quantity sold by product id."""
        lines = self.env['pos.order.line']._read_group([
            ('order_id.config_id', 'in', shops.ids),
            ('order_id.state', 'in', SOLD_STATES),
            ('order_id.date_order', '>=', start),
            ('order_id.date_order', '<', end),
        ], ['product_id'], ['qty:sum'])
        return {product.id: qty for product, qty in lines}

    @api.model
    def _get_catalog_domain(self, shops, **kw):
        """Products assigned to the shops."""
        return Domain('product_tmpl_id.shop_ids', 'in', shops.ids)

    @api.model
    def _get_products(self, shops, start, end, most, **kw):
        """Most (or least) sold products over the period, zero sales included in the least sold ones."""
        sold = self._get_sold_quantities(shops, start, end, **kw)
        if most:
            ranking = sorted((item for item in sold.items() if item[1] > 0), key=lambda item: -item[1])
        else:
            # Products assigned to the shops but never (or hardly) sold come first
            catalog = self.env['product.product'].search(self._get_catalog_domain(shops, **kw))
            ranking = sorted(((product.id, sold.get(product.id, 0)) for product in catalog),
                             key=lambda item: item[1])
        ranking = ranking[:TOP_LIMIT]
        names = {product.id: product.display_name
                 for product in self.env['product.product'].sudo().browse([item[0] for item in ranking])}
        return [{'id': product_id, 'name': names[product_id], 'qty': qty} for product_id, qty in ranking]
