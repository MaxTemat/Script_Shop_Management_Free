# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError

MANAGER_GROUP = 'script_shop_management.group_shop_manager'


class ShopScopeMixin(models.AbstractModel):
    """A record of one shop, recorded by a user.

    A user only sees and changes what he recorded himself (record rules), a manager sees and changes everything.
    """
    _name = 'shop.scope.mixin'
    _description = "Shop Scope"

    company_id = fields.Many2one(
        'res.company', string="Company", required=True, default=lambda self: self.env.company, index=True)
    currency_id = fields.Many2one(related='company_id.currency_id', string="Currency", store=True)
    shop_id = fields.Many2one(
        'pos.config', string="Shop", index=True, tracking=True,
        domain="[('is_shop', '=', True), ('company_id', '=', company_id)]",
    )
    user_id = fields.Many2one(
        'res.users', string="Recorded By", default=lambda self: self.env.user, required=True, index=True,
        tracking=True, copy=False,
        help="A user only sees what he recorded himself. Only a manager can change it.")

    # Fields only a manager can change once the record exists
    _manager_fields = ('user_id',)

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_shop_manager():
            for vals in vals_list:
                if vals.get('user_id', self.env.uid) != self.env.uid:
                    raise AccessError(_("A user can only record in his own name."))
        return super().create(vals_list)

    def write(self, vals):
        if not self._is_shop_manager():
            protected = [name for name in self._manager_fields if name in vals]
            if protected:
                raise AccessError(_(
                    "Only a manager can change: %s.",
                    ", ".join(self._fields[name].get_description(self.env)['string'] for name in protected)))
        return super().write(vals)

    @api.constrains('shop_id', 'company_id')
    def _check_shop_scope(self):
        for record in self:
            if not record.shop_id:
                raise ValidationError(_("Choose the shop."))
            if not record.shop_id.is_shop:
                raise ValidationError(_("%s is not flagged as a shop.", record.shop_id.display_name))
            if record.shop_id.company_id != record.company_id:
                raise ValidationError(_(
                    "The shop %(shop)s does not belong to the company %(company)s.",
                    shop=record.shop_id.display_name, company=record.company_id.display_name))

    def _is_shop_manager(self):
        return self.env.su or self.env.user.has_group(MANAGER_GROUP)

    def _check_shop_manager(self):
        if not self._is_shop_manager():
            raise AccessError(_("Only a manager can do this."))
