# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ShopDebtPaymentWizard(models.TransientModel):
    """Register a (partial) payment on a debt."""
    _name = 'shop.debt.payment.wizard'
    _description = "Register a Debt Payment"

    debt_id = fields.Many2one('shop.debt', string="Debt", required=True, readonly=True)
    currency_id = fields.Many2one(related='debt_id.currency_id')
    amount_residual = fields.Monetary(related='debt_id.amount_residual', string="Remaining")
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    amount = fields.Monetary(string="Amount", required=True, currency_field='currency_id')
    company_id = fields.Many2one(related='debt_id.company_id')
    journal_id = fields.Many2one(
        'account.journal', string="Journal", required=True,
        domain="[('type', 'in', ('cash', 'bank')), ('company_id', '=', company_id)]",
        default=lambda self: self.env['shop.debt']._get_default_payment_journal(),
        help="Cash, mobile money or bank journal of the payment.")
    note = fields.Char(string="Note")

    @api.onchange('debt_id')
    def _onchange_debt_id(self):
        self.amount = self.debt_id.amount_residual

    def action_register(self):
        self.ensure_one()
        if self.amount <= 0:
            raise UserError(_("A payment must be positive."))
        self.env['shop.debt.payment'].create({
            'debt_id': self.debt_id.id,
            'date': self.date,
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'note': self.note,
        })
        return {'type': 'ir.actions.act_window_close'}
