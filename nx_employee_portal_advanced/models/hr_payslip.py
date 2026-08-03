# -*- coding: utf-8 -*-
from odoo import models, api

class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def compute_sheet(self):
        for slip in self:
            if slip.employee_id:
                active_loans = self.env['nx.loan.request'].sudo().search([
                    ('employee_id', '=', slip.employee_id.id),
                    ('state', '=', 'paid')
                ])
                loan_input_type = self.env['hr.payslip.input.type'].sudo().search([('code', '=', 'LOAN')], limit=1)
                
                if loan_input_type:
                    monthly_total = 0.0
                    for loan in active_loans:
                        rem_balance = loan.balance_amount if loan.balance_amount > 0 else loan.amount
                        monthly_total += min(loan.monthly_installment, rem_balance)

                    loan_line = slip.input_line_ids.filtered(lambda l: l.input_type_id.id == loan_input_type.id)
                    if loan_line:
                        loan_line.write({'amount': monthly_total})
                    elif monthly_total > 0:
                        slip.write({
                            'input_line_ids': [(0, 0, {
                                'input_type_id': loan_input_type.id,
                                'amount': monthly_total,
                            })]
                        })
        return super(HrPayslip, self).compute_sheet()

    def action_payslip_done(self):
        res = super(HrPayslip, self).action_payslip_done()
        for slip in self:
            if slip.employee_id:
                active_loans = self.env['nx.loan.request'].sudo().search([
                    ('employee_id', '=', slip.employee_id.id),
                    ('state', '=', 'paid')
                ])
                loan_input_type = self.env['hr.payslip.input.type'].sudo().search([('code', '=', 'LOAN')], limit=1)
                if loan_input_type and active_loans:
                    loan_line = slip.input_line_ids.filtered(lambda l: l.input_type_id.id == loan_input_type.id)
                    if loan_line and loan_line.amount > 0:
                        deducted_rem = loan_line.amount
                        for loan in active_loans:
                            if deducted_rem <= 0:
                                break
                            current_bal = loan.balance_amount if loan.balance_amount > 0 else loan.amount
                            pay_amount = min(deducted_rem, current_bal, loan.monthly_installment)
                            loan.sudo().write({
                                'total_paid_amount': loan.total_paid_amount + pay_amount
                            })
                            deducted_rem -= pay_amount
                            if loan.balance_amount <= 0:
                                loan.sudo().write({'state': 'completed'})
        return res
