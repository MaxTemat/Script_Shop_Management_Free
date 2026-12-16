# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    shop_id = fields.Many2one(
        'pos.config',
        string="Destination Shop",
        domain="[('is_shop', '=', True), ('company_id', '=', company_id)]",
        index=True,
        tracking=True,
        help="Shop that will receive the products of this purchase.",
    )

    @api.constrains('shop_id', 'company_id')
    def _check_shop_company(self):
        for record in self:
            if record.shop_id and record.shop_id.company_id != record.company_id:
                raise ValidationError(_(
                    "The shop %(shop)s does not belong to the company %(company)s.",
                    shop=record.shop_id.display_name,
                    company=record.company_id.display_name,
                ))

    @api.model
    def _get_shop_purchase_action(self):
        """Purchases of the shops: a user sees the ones he recorded (buyer), a manager all of them.

        The restriction is made here, in the menu of the module, and not by a record rule on the purchase
        orders: such a rule would also apply in the Purchase and Inventory apps, where a user must be able to
        receive the goods ordered by somebody else.
        """
        action = self.env['ir.actions.act_window']._for_xml_id('script_shop_management.shop_purchase_order_action')
        if not self.env.user.has_group('script_shop_management.group_shop_manager'):
            action['domain'] = [('shop_id', '!=', False), ('user_id', '=', self.env.uid)]
        return action
