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

    # -------------------------------------------------------------------------- shop

    def _get_shop(self):
        """The shop of the record (hook: an extension adds other kinds of shops)."""
        self.ensure_one()
        return self.shop_id

    def _get_shop_values(self):
        """Values giving the same shop to another record (hook)."""
        self.ensure_one()
        return {'shop_id': self.shop_id.id}

    def _get_shop_warehouse(self):
        """Warehouse holding the stock of the shop: the one of its point of sale."""
        self.ensure_one()
        return self.shop_id.picking_type_id.warehouse_id

    # -------------------------------------------------------------------- accounting

    @api.model
    def _get_default_payment_journal(self, company=None):
        """Cash journal of the company, used as default to pay an expense or a debt."""
        company = company or self.env.company
        return self.env['account.journal'].search(
            [('type', '=', 'cash'), ('company_id', '=', company.id)], limit=1)

    def _register_move_payment(self, move, journal, amount, date, memo=None):
        """Pay an invoice or a vendor bill with a native payment, reconciled with it."""
        if not journal:
            raise ValidationError(_("Choose the journal of the payment (cash, mobile money, bank)."))
        wizard = self.env['account.payment.register'].sudo().with_company(move.company_id).with_context(
            active_model='account.move', active_ids=move.ids,
        ).create({
            'journal_id': journal.id,
            'payment_date': date,
            'amount': amount,
            'communication': memo or move.name,
        })
        return wizard._create_payments()

    def _cancel_account_payments(self, payments):
        """Cancel native payments: their reconciliation with the invoice is undone."""
        for payment in payments.sudo().filtered(lambda p: p.state != 'canceled'):
            payment.action_draft()
            payment.action_cancel()

    def _get_journal_account(self, journal_type, company):
        """Default account of the sale or purchase journal of the company."""
        journal = self.env['account.journal'].sudo().search(
            [('type', '=', journal_type), ('company_id', '=', company.id)], limit=1)
        if not journal.default_account_id:
            raise ValidationError(_(
                "The company %s has no %s journal with a default account: set it up in Accounting.",
                company.name, journal_type))
        return journal, journal.default_account_id
