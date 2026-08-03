# -*- coding: utf-8 -*-
from odoo import models, fields, api

class NxLoanRequest(models.Model):
    _name = 'nx.loan.request'
    _description = 'Employee Salary Advance & Loan Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'

    name = fields.Char(string='Loan Purpose / Reason', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='cascade', tracking=True)
    amount = fields.Float(string='Requested Loan Amount (PKR)', required=True, tracking=True)
    monthly_installment = fields.Float(string='Monthly Repayment Deduction (PKR)', required=True, tracking=True)
    total_paid_amount = fields.Float(string='Total Amount Repaid (PKR)', default=0.0, tracking=True)
    balance_amount = fields.Float(string='Remaining Balance (PKR)', compute='_compute_balance_amount', store=True)
    
    request_date = fields.Date(string='Request Date', default=fields.Date.context_today, required=True)
    approval_date = fields.Date(string='Approval Date', tracking=True)
    notes = fields.Text(string='Additional Notes / Justification')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Pending Approval'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
        ('paid', 'Disbursed / Active'),
        ('completed', 'Fully Repaid'),
    ], string='Status', default='submitted', tracking=True)

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.depends('amount', 'total_paid_amount')
    def _compute_balance_amount(self):
        for rec in self:
            balance = max(0.0, rec.amount - rec.total_paid_amount)
            rec.balance_amount = balance
            if balance == 0.0 and rec.state == 'paid' and rec.amount > 0:
                rec.state = 'completed'

    def action_approve(self):
        for rec in self:
            rec.write({
                'state': 'approved',
                'approval_date': fields.Date.today()
            })

    def action_refuse(self):
        for rec in self:
            rec.write({'state': 'refused'})

    def action_disburse(self):
        for rec in self:
            rec.write({'state': 'paid'})
