# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class ShopExpenseType(models.Model):
    _name = 'shop.expense.type'
    _description = "Shop Expense Type"
    _order = 'sequence, id'

    name = fields.Char(string="Name", required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company', string="Company", help="Leave empty to share the type between the companies.")


class ShopExpense(models.Model):
    """Miscellaneous expense of a shop: rent, electricity, repairs, transport...

    A user records and confirms his own expenses, a manager sees them all, cancels and resets them.
    """
    _name = 'shop.expense'
    _description = "Shop Expense"
    _inherit = ['shop.scope.mixin', 'mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(string="Description", required=True, tracking=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today, index=True, tracking=True)
    type_id = fields.Many2one(
        'shop.expense.type', string="Type", required=True, index=True, tracking=True,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    partner_id = fields.Many2one(
        'res.partner', string="Supplier",
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        help="Who was paid.")
    amount = fields.Monetary(
        string="Amount (as paid)", required=True, currency_field='currency_id', tracking=True,
        help="Amount as it was paid, taxes included.")
    note = fields.Text(string="Note")
    state = fields.Selection(
        [('draft', "Draft"), ('confirmed', "Confirmed"), ('cancelled', "Cancelled")],
        string="Status", default='draft', required=True, readonly=True, copy=False, tracking=True, index=True)

    _manager_fields = ('user_id', 'state')

    _check_amount = models.Constraint('CHECK(amount >= 0)', "The amount of an expense cannot be negative.")

    # ------------------------------------------------------------------- protection

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_shop_manager():
            for vals in vals_list:
                if vals.get('state', 'draft') != 'draft':
                    raise AccessError(_("An expense is created as a draft, then confirmed."))
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_confirmed(self):
        if any(expense.state == 'confirmed' for expense in self):
            raise UserError(_("A confirmed expense cannot be deleted: a manager can cancel it first."))

    # ---------------------------------------------------------------------- actions

    def _check_can_confirm(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("Only a draft expense can be confirmed."))
        if self.amount <= 0:
            raise UserError(_("Enter the amount of the expense."))

    def _prepare_confirm_values(self):
        """Values written when the expense is confirmed (hook)."""
        self.ensure_one()
        return {'state': 'confirmed'}

    def action_confirm(self):
        """A user confirms his own draft expenses (the record rules check it), a manager any of them."""
        self.check_access('write')
        for expense in self:
            expense._check_can_confirm()
            expense.sudo().write(expense._prepare_confirm_values())

    def _undo_confirmation(self):
        """Hook: undo what the confirmation did, before a cancellation or a reset to draft."""

    def _prepare_draft_values(self):
        """Values written when the expense is reset to draft (hook)."""
        return {'state': 'draft'}

    def action_cancel(self):
        self._check_shop_manager()
        if any(expense.state == 'cancelled' for expense in self):
            raise UserError(_("This expense is already cancelled."))
        self._undo_confirmation()
        self.sudo().write({'state': 'cancelled'})

    def action_draft(self):
        self._check_shop_manager()
        self._undo_confirmation()
        self.sudo().write(self._prepare_draft_values())
