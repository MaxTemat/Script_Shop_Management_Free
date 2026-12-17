# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

OPEN_STATES = ('open', 'partial')


class ShopDebt(models.Model):
    """A debt of a shop: what a customer still owes it, or what it still owes to somebody."""
    _name = 'shop.debt'
    _description = "Shop Debt"
    _inherit = ['shop.scope.mixin', 'mail.thread']
    _order = 'date desc, id desc'
    _mail_post_access = 'read'  # a user can comment a debt he cannot modify

    direction = fields.Selection(
        [('receivable', "To Receive"), ('payable', "To Pay")], string="Direction", required=True,
        default='receivable', tracking=True, index=True,
        help="To Receive: a customer owes money to the shop (credit sale). "
             "To Pay: the shop owes money (supplier, lender, expense paid later).")
    partner_id = fields.Many2one(
        'res.partner', string="Partner", required=True, index=True, tracking=True,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    name = fields.Char(string="Subject", required=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today, index=True)
    due_date = fields.Date(string="Due Date", tracking=True)
    amount = fields.Monetary(
        string="Initial Amount", required=True, currency_field='currency_id', tracking=True,
        help="Amount owed. For a customer debt, enter the amount tax excluded if you can: the real turnover "
             "of the dashboard is tax excluded.")
    payment_ids = fields.One2many('shop.debt.payment', 'debt_id', string="Payments")
    amount_paid = fields.Monetary(
        string="Paid", compute='_compute_amounts', store=True, currency_field='currency_id')
    amount_residual = fields.Monetary(
        string="Remaining", compute='_compute_amounts', store=True, currency_field='currency_id')
    is_cancelled = fields.Boolean(string="Cancelled", copy=False, tracking=True)
    state = fields.Selection(
        [('open', "Open"), ('partial', "Partially Paid"), ('paid', "Paid"), ('cancelled', "Cancelled")],
        string="Status", compute='_compute_state', store=True, index=True, tracking=True)
    is_overdue = fields.Boolean(string="Overdue", compute='_compute_is_overdue', search='_search_is_overdue')

    pos_order_id = fields.Many2one('pos.order', string="Point of Sale Order", copy=False, index='btree_not_null')
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order", copy=False, index='btree_not_null')
    expense_id = fields.Many2one('shop.expense', string="Expense", copy=False, index='btree_not_null')
    move_id = fields.Many2one(
        'account.move', string="Invoice", readonly=True, copy=False, index='btree_not_null',
        help="Customer invoice or vendor bill of the debt: the one of the linked order, or one created by the debt.")
    move_created = fields.Boolean(string="Invoice Created by the Debt", readonly=True, copy=False)

    # a user records the debt and its payments, a manager corrects the amount and cancels
    _manager_fields = ('user_id', 'amount', 'is_cancelled', 'move_id', 'move_created')

    _check_amount = models.Constraint('CHECK(amount > 0)', "The amount of a debt must be positive.")

    # --------------------------------------------------------------------- computes

    @api.depends('amount', 'payment_ids.amount', 'move_id.amount_residual', 'move_id.state')
    def _compute_amounts(self):
        """Paid: the payments of the debt, or what the invoice shows as settled if more.

        A payment entered in Accounting also reduces the debt. A bank payment stays "in process" until the bank
        reconciliation and does not settle the invoice yet: the payment of the debt still counts.
        """
        for debt in self:
            paid = sum(debt.payment_ids.mapped('amount'))
            move = debt.move_id.sudo()
            if move and move.state == 'posted':
                paid = max(paid, debt.amount - move.amount_residual)
            debt.amount_paid = paid
            debt.amount_residual = debt.amount - paid

    @api.depends('amount_residual', 'amount_paid', 'is_cancelled')
    def _compute_state(self):
        for debt in self:
            if debt.is_cancelled:
                debt.state = 'cancelled'
            elif debt.currency_id.compare_amounts(debt.amount_residual, 0) <= 0:
                debt.state = 'paid'
            elif debt.amount_paid:
                debt.state = 'partial'
            else:
                debt.state = 'open'

    @api.depends('due_date', 'state')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for debt in self:
            debt.is_overdue = bool(debt.due_date and debt.due_date < today and debt.state in OPEN_STATES)

    def _search_is_overdue(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError(_("Unsupported search on Overdue."))
        today = fields.Date.context_today(self)
        overdue = [('due_date', '<', today), ('state', 'in', OPEN_STATES)]
        return overdue if (operator == '=') == value else ['!', '&', *overdue]

    # ------------------------------------------------------------------ constraints

    @api.constrains('amount', 'payment_ids')
    def _check_amount_not_below_paid(self):
        for debt in self:
            paid = sum(debt.payment_ids.mapped('amount'))
            if float_compare(debt.amount, paid, precision_rounding=debt.currency_id.rounding) < 0:
                raise ValidationError(_(
                    "The amount of the debt (%(amount)s) cannot be lower than what was already paid (%(paid)s).",
                    amount=debt.amount, paid=paid))

    @api.constrains('date', 'due_date')
    def _check_due_date(self):
        for debt in self:
            if debt.due_date and debt.due_date < debt.date:
                raise ValidationError(_("The due date cannot be before the date of the debt."))

    @api.constrains('pos_order_id')
    def _check_pos_order_not_refund(self):
        for debt in self:
            if debt.pos_order_id.is_refund:
                raise ValidationError(_("A refund cannot be recorded as a debt of the customer."))

    # ---------------------------------------------------------------------- onchange

    @api.onchange('pos_order_id')
    def _onchange_pos_order_id(self):
        order = self.pos_order_id
        if order.is_refund:
            raise UserError(_("A refund cannot be recorded as a debt of the customer."))
        if order:
            self.direction = 'receivable'
            self.partner_id = order.partner_id or self.partner_id
            self.name = self.name or order.name
            self.amount = order.amount_total
            if order.config_id.is_shop:
                self.shop_id = order.config_id
            self.company_id = order.company_id

    @api.onchange('purchase_order_id')
    def _onchange_purchase_order_id(self):
        order = self.purchase_order_id
        if order:
            self.direction = 'payable'
            self.partner_id = order.partner_id
            self.name = self.name or order.name
            self.amount = order.amount_total
            if order.shop_id:
                self.shop_id = order.shop_id
            self.company_id = order.company_id

    @api.onchange('expense_id')
    def _onchange_expense_id(self):
        expense = self.expense_id
        if expense:
            self.direction = 'payable'
            self.partner_id = expense.partner_id or self.partner_id
            self.name = self.name or expense.name
            self.amount = expense.amount
            self.update(expense._get_shop_values())
            self.company_id = expense.company_id

    # -------------------------------------------------------------------- accounting

    @api.model_create_multi
    def create(self, vals_list):
        refunds = self.env['pos.order'].browse([v['pos_order_id'] for v in vals_list if v.get('pos_order_id')])
        if refunds.filtered('is_refund'):
            raise UserError(_("A refund cannot be recorded as a debt of the customer."))
        debts = super().create(vals_list)
        for debt in debts.filtered(lambda d: not d.move_id):
            debt._link_accounting()
        return debts

    def write(self, vals):
        res = super().write(vals)
        if 'amount' in vals and not self.env.context.get('shop_debt_sync'):
            for debt in self.filtered('move_id'):
                debt._update_move_amount()
        return res

    def _link_accounting(self):
        """Invoice of the debt: the one of the linked order (invoiced if needed), or a new one."""
        self.ensure_one()
        move = self._get_order_move()
        created = False
        if not move:
            move = self._create_move()
            created = True
        if move.currency_id.compare_amounts(move.amount_residual, 0) <= 0:
            raise UserError(_("The invoice %s is already paid: there is no debt to record.", move.name))
        self.with_context(shop_debt_sync=True).sudo().write({
            'move_id': move.id,
            'move_created': created,
            'amount': move.amount_residual if not created else move.amount_total,
            'partner_id': move.partner_id.commercial_partner_id.id if not created else self.partner_id.id,
        })

    def _get_open_order_move(self, moves, move_type):
        """Invoice still to be paid among the ones of an order. A draft invoice is posted."""
        moves = moves.filtered(lambda m: m.move_type == move_type and m.state != 'cancel')
        for move in moves.filtered(lambda m: m.state == 'draft'):
            if not move.invoice_date:
                move.invoice_date = self.date
            move.action_post()
        unpaid = moves.filtered(lambda m: m.currency_id.compare_amounts(m.amount_residual, 0) > 0)
        return unpaid[:1] or moves[:1]

    def _get_order_move(self):
        """Posted invoice of the linked order, created with the native invoicing of the order if needed."""
        if self.pos_order_id:
            order = self.pos_order_id.sudo().with_company(self.pos_order_id.company_id)
            if not order.account_move:
                if not order.partner_id:
                    raise UserError(_("Set the customer on the order %s before recording its debt.", order.name))
                order.action_pos_order_invoice()
            return order.account_move
        if self.purchase_order_id:
            order = self.purchase_order_id.sudo().with_company(self.purchase_order_id.company_id)
            if not order.invoice_ids.filtered(lambda m: m.state != 'cancel'):
                order.action_create_invoice()
                if not order.invoice_ids:
                    raise UserError(_(
                        "Nothing to bill yet on the purchase order %s: receive the products first.", order.name))
            return self._get_open_order_move(order.invoice_ids, 'in_invoice')
        return self.env['account.move']

    def _create_move(self):
        """Customer invoice (to receive) or vendor bill (to pay) of a debt that is not linked to an order."""
        company = self.company_id
        receivable = self.direction == 'receivable'
        journal, account = self._get_journal_account('sale' if receivable else 'purchase', company)
        move = self.env['account.move'].sudo().with_company(company).create({
            'move_type': 'out_invoice' if receivable else 'in_invoice',
            'partner_id': self.partner_id.id,
            'invoice_date': self.date,
            'invoice_date_due': self.due_date or self.date,
            'journal_id': journal.id,
            'ref': self.name,
            'company_id': company.id,
            'invoice_line_ids': [(0, 0, {
                'name': self.name,
                'account_id': account.id,
                'quantity': 1.0,
                'price_unit': self.amount,
                'tax_ids': [(6, 0, [])],
            })],
        })
        move.action_post()
        return move

    def _update_move_amount(self):
        """A manager corrects the amount: only on an invoice created by the debt and not paid yet."""
        move = self.move_id.sudo()
        if not self.move_created:
            raise UserError(_("The amount comes from the invoice %s: correct the invoice in Accounting.", move.name))
        if self.payment_ids or move.currency_id.compare_amounts(move.amount_residual, move.amount_total) != 0:
            raise UserError(_("The debt has payments: its amount can no longer be changed."))
        move.button_draft()
        move.invoice_line_ids[:1].price_unit = self.amount
        move.action_post()

    # ---------------------------------------------------------------------- actions

    def action_register_payment(self):
        self.ensure_one()
        if self.state not in OPEN_STATES:
            raise UserError(_("Only an open debt can receive a payment."))
        return {
            'type': 'ir.actions.act_window',
            'name': _("Register Payment"),
            'res_model': 'shop.debt.payment.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_debt_id': self.id},
        }

    def action_cancel(self):
        """Cancel the debt, and the invoice it created. A debt with payments cannot be cancelled."""
        self._check_shop_manager()
        for debt in self.sudo():
            if debt.currency_id.compare_amounts(debt.amount_paid, 0) > 0:
                raise UserError(_("The debt %s has payments: cancel them first.", debt.name))
            if debt.move_created and debt.move_id.state == 'posted':
                debt.move_id.button_draft()
                debt.move_id.button_cancel()
        self.sudo().write({'is_cancelled': True})

    def action_reopen(self):
        self._check_shop_manager()
        for debt in self.sudo():
            if debt.move_created and debt.move_id.state == 'cancel':
                debt.move_id.button_draft()
                debt.move_id.action_post()
        self.sudo().write({'is_cancelled': False})


class ShopDebtPayment(models.Model):
    """A payment on a debt: the money received from the customer, or paid by the shop."""
    _name = 'shop.debt.payment'
    _description = "Shop Debt Payment"
    _order = 'date desc, id desc'

    debt_id = fields.Many2one('shop.debt', string="Debt", required=True, ondelete='restrict', index=True)
    company_id = fields.Many2one(related='debt_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='debt_id.currency_id')
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    amount = fields.Monetary(string="Amount", required=True, currency_field='currency_id')
    journal_id = fields.Many2one(
        'account.journal', string="Journal", required=True,
        domain="[('type', 'in', ('cash', 'bank')), ('company_id', '=', company_id)]",
        help="Cash, mobile money or bank journal of the payment.")
    account_payment_id = fields.Many2one('account.payment', string="Accounting Payment", readonly=True, copy=False)
    note = fields.Char(string="Note")
    user_id = fields.Many2one('res.users', string="Recorded By", default=lambda self: self.env.user,
                              readonly=True, copy=False, index=True)

    _check_amount = models.Constraint('CHECK(amount > 0)', "A payment must be positive.")

    @api.model_create_multi
    def create(self, vals_list):
        payments = super().create(vals_list)
        for payment in payments:
            debt = payment.debt_id.sudo()
            if debt.move_id:
                account_payment = debt._register_move_payment(
                    debt.move_id, payment.journal_id, payment.amount, payment.date, payment.note or debt.name)
                payment.sudo().account_payment_id = account_payment[:1]
        return payments

    @api.ondelete(at_uninstall=False)
    def _unlink_cancel_account_payment(self):
        self.env['shop.debt']._cancel_account_payments(self.account_payment_id)

    @api.constrains('amount', 'debt_id')
    def _check_payment(self):
        for payment in self:
            debt = payment.debt_id.sudo()
            if debt.is_cancelled:
                raise ValidationError(_("The debt %s is cancelled: it cannot receive a payment.", debt.name))
            paid = sum(debt.payment_ids.mapped('amount'))
            if float_compare(paid, debt.amount, precision_rounding=debt.currency_id.rounding) > 0:
                raise ValidationError(_(
                    "The payment is higher than what remains to be paid on %(debt)s (%(residual)s).",
                    debt=debt.name, residual=debt.amount - (paid - payment.amount)))
