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
    is_product_loss = fields.Boolean(
        string="Product Loss",
        help="The expense asks for a product and a quantity, and can take the product out of the stock.",
    )
    account_id = fields.Many2one(
        'account.account', string="Expense Account", company_dependent=True,
        domain="[('account_type', 'in', ('expense', 'expense_direct_cost', 'expense_depreciation'))]",
        help="Account of the vendor bill created by the expense. "
             "Empty: the default account of the purchase journal.")


class ShopExpense(models.Model):
    """Miscellaneous expense of a shop: rent, electricity, repairs, transport...

    The confirmation creates the vendor bill and its payment, or a shop debt if the expense is paid later. A product
    loss takes the products out of the stock of the shop. A user records and confirms his own expenses, a manager sees them all, cancels and resets them.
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
    is_product_loss = fields.Boolean(related='type_id.is_product_loss')
    paid_now = fields.Boolean(
        string="Paid Now", default=True,
        help="Ticked: the vendor bill is paid at once from the payment journal. "
             "Unticked: it stays to be paid and a shop debt is created.")
    journal_id = fields.Many2one(
        'account.journal', string="Paid From", check_company=True,
        domain="[('type', 'in', ('cash', 'bank')), ('company_id', '=', company_id)]",
        default=lambda self: self._get_default_payment_journal(),
        help="Cash, mobile money or bank journal of the payment.")
    move_id = fields.Many2one('account.move', string="Vendor Bill", readonly=True, copy=False, index='btree_not_null')
    payment_ids = fields.Many2many(
        'account.payment', 'shop_expense_account_payment_rel', 'expense_id', 'payment_id',
        string="Payments", readonly=True, copy=False)
    product_id = fields.Many2one(
        'product.product', string="Product", domain="[('type', '=', 'consu')]", check_company=True)
    quantity = fields.Float(string="Quantity", digits='Product Unit')
    deduct_stock = fields.Boolean(
        string="Take Out of Stock", compute='_compute_deduct_stock', store=True, readonly=False,
        help="The confirmation takes the quantity out of the stock of the shop (stock scrap). "
             "This cannot be undone.")
    scrap_id = fields.Many2one('stock.scrap', string="Scrap", readonly=True, copy=False)
    state = fields.Selection(
        [('draft', "Draft"), ('confirmed', "Confirmed"), ('cancelled', "Cancelled")],
        string="Status", default='draft', required=True, readonly=True, copy=False, tracking=True, index=True)

    _manager_fields = ('user_id', 'state', 'scrap_id', 'move_id', 'payment_ids')

    _check_amount = models.Constraint('CHECK(amount >= 0)', "The amount of an expense cannot be negative.")
    _check_quantity = models.Constraint('CHECK(quantity >= 0)', "The quantity cannot be negative.")

    # --------------------------------------------------------------------- computes

    @api.depends('type_id')
    def _compute_deduct_stock(self):
        for expense in self:
            expense.deduct_stock = expense.type_id.is_product_loss

    @api.onchange('type_id')
    def _onchange_type_id(self):
        if not self.type_id.is_product_loss:
            self.product_id = False
            self.quantity = 0.0

    @api.onchange('product_id', 'quantity', 'type_id')
    def _onchange_loss_amount(self):
        """A loss is worth the quantity at the cost price of the product (the amount can be changed)."""
        if self.type_id.is_product_loss and self.product_id and self.quantity:
            self.amount = self.quantity * self.product_id.standard_price

    # ------------------------------------------------------------------- protection

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_shop_manager():
            for vals in vals_list:
                if vals.get('state', 'draft') != 'draft' or vals.get('scrap_id') or vals.get('move_id'):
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
        if self.is_product_loss:
            # A product loss may be worth nothing (product without a cost price)
            if self.deduct_stock and (not self.product_id or self.quantity <= 0):
                raise UserError(_("Choose the product and the quantity lost."))
            return
        if self.amount <= 0:
            raise UserError(_("Enter the amount of the expense."))
        if not self.partner_id:
            raise UserError(_("Choose the supplier: the expense is recorded as a vendor bill."))
        if self.paid_now and not self.journal_id:
            raise UserError(_("Choose the journal the expense is paid from."))

    def _prepare_confirm_values(self):
        """Values written when the expense is confirmed: what the confirmation created."""
        self.ensure_one()
        values = {'state': 'confirmed'}
        if not self.is_product_loss:
            values.update(self._create_accounting())
        elif self.deduct_stock:
            values['scrap_id'] = self._create_scrap().id
        return values

    def action_confirm(self):
        """A user confirms his own draft expenses (the record rules check it), a manager any of them."""
        self.check_access('write')
        for expense in self:
            expense._check_can_confirm()
            expense.sudo().write(expense._prepare_confirm_values())

    def _undo_confirmation(self):
        """Cancel the payments and the vendor bill of the expense. A stock scrap cannot be undone."""
        self._check_stock_not_moved()
        debts = self.env['shop.debt'].sudo().search([('expense_id', 'in', self.ids)])
        if debts.payment_ids:
            raise UserError(_("The debt of this expense has payments: cancel them first."))
        debts.write({'is_cancelled': True})
        for expense in self.sudo():
            self._cancel_account_payments(expense.payment_ids)
            if expense.move_id.state == 'posted':
                expense.move_id.button_draft()
            if expense.move_id.state == 'draft':
                expense.move_id.button_cancel()

    def _prepare_draft_values(self):
        """Values written when the expense is reset to draft."""
        return {'state': 'draft', 'move_id': False, 'payment_ids': [(5, 0, 0)]}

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

    # ------------------------------------------------------------- accounting and stock

    def _create_accounting(self):
        """Vendor bill of the expense, then its payment, or a shop debt if it is paid later."""
        self.ensure_one()
        company = self.company_id
        journal, default_account = self._get_journal_account('purchase', company)
        account = self.type_id.with_company(company).account_id or default_account
        move = self.env['account.move'].sudo().with_company(company).create({
            'move_type': 'in_invoice',
            'partner_id': self.partner_id.id,
            'invoice_date': self.date,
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
        values = {'move_id': move.id}
        if self.paid_now:
            payments = self._register_move_payment(move, self.journal_id, self.amount, self.date, self.name)
            values['payment_ids'] = [(6, 0, payments.ids)]
        else:
            self.env['shop.debt'].sudo().create({
                'direction': 'payable',
                'partner_id': self.partner_id.id,
                'name': self.name,
                'date': self.date,
                'amount': self.amount,
                'expense_id': self.id,
                'move_id': move.id,
                'company_id': company.id,
                'user_id': self.user_id.id,
                **self._get_shop_values(),
            })
        return values

    def _create_scrap(self):
        """Take the lost products out of the stock of the shop, with a native stock scrap."""
        self.ensure_one()
        warehouse = self._get_shop_warehouse()
        if not warehouse:
            raise UserError(_(
                "The shop %s has no warehouse: the stock cannot be reduced. "
                "Untick \"Take Out of Stock\" or set the warehouse of the shop.", self._get_shop().display_name))
        product = self.product_id
        if not product.is_storable:
            raise UserError(_("The product %s is not tracked in the stock: it cannot be taken out of it.",
                              product.display_name))
        if product.tracking != 'none':
            raise UserError(_(
                "The product %s is tracked by lot or serial number: scrap it from the Inventory app.",
                product.display_name))
        scrap = self.env['stock.scrap'].with_company(self.company_id).create({
            'product_id': product.id,
            'product_uom_id': product.uom_id.id,
            'scrap_qty': self.quantity,
            'location_id': warehouse.lot_stock_id.id,
            'origin': self.name,
            'company_id': self.company_id.id,
        })
        if not scrap.check_available_qty():
            available = product.with_context(location=warehouse.lot_stock_id.id).qty_available
            raise UserError(_(
                "Not enough stock of %(product)s in %(warehouse)s: %(available)s available, %(needed)s needed.",
                product=product.display_name, warehouse=warehouse.display_name,
                available=available, needed=self.quantity))
        scrap.do_scrap()
        return scrap

    def _check_stock_not_moved(self):
        for expense in self:
            if expense.scrap_id:
                raise UserError(_(
                    "The stock was already reduced (scrap %s): this cannot be undone. "
                    "Enter a stock adjustment from the Inventory app if needed.", expense.scrap_id.name))
