# -*- coding: utf-8 -*-
from odoo import api, models


class PosOrder(models.Model):
    _inherit = 'pos.order'

    @api.model
    def _get_shop_pos_order_action(self):
        """Orders of the shops: a user sees the ones he recorded, a manager all of them.

        The restriction is made here, in the menu of the module, and not by a record rule on the point of sale
        orders: such a rule would also apply in the Point of Sale app, where the closing of a session and the
        refunds need the orders of all the cashiers.
        """
        action = self.env['ir.actions.act_window']._for_xml_id('script_shop_management.shop_pos_order_action')
        if not self.env.user.has_group('script_shop_management.group_shop_manager'):
            action['domain'] = [('config_id.is_shop', '=', True), ('user_id', '=', self.env.uid)]
        return action
