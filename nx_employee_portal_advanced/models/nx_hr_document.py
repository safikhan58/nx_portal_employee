# -*- coding: utf-8 -*-
import base64
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class NxHrDocument(models.Model):
    _name = 'nx.hr.document'
    _description = 'HR Document Vault & Certificate Requests'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_issued desc, id desc'

    name = fields.Char(string='Document Title', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='cascade', tracking=True)
    document_type = fields.Selection([
        ('salary_certificate', 'Salary Certificate'),
        ('experience_letter', 'Experience & Employment Letter'),
        ('tax_certificate', 'FBR Annual Tax Deduction Certificate'),
        ('contract', 'Employment Contract Copy'),
        ('other', 'Other HR Letter / Document'),
    ], string='Document Type', default='salary_certificate', required=True, tracking=True)
    
    file_binary = fields.Binary(string='Document File (PDF)', attachment=True)
    file_name = fields.Char(string='File Name')
    request_date = fields.Date(string='Request Date', default=fields.Date.context_today)
    date_issued = fields.Date(string='Date Issued', tracking=True)
    notes = fields.Text(string='Special Purpose / Remarks')
    rejection_reason = fields.Text(string='Rejection Reason / Feedback', tracking=True)

    state = fields.Selection([
        ('requested', 'Request Pending'),
        ('issued', 'Issued & Ready'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired / Archival'),
    ], string='Status', default='requested', tracking=True)

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def get_employee_wage(self):
        self.ensure_one()
        if not self.employee_id.wage:
            raise UserError(_(
                "Cannot generate this document: %(employee)s has no wage set on "
                "their HR record. Set the wage before issuing a salary/tax certificate.",
                employee=self.employee_id.name,
            ))
        return self.employee_id.wage

    def action_generate_pdf(self):
        for rec in self:
            pdf_content, _ = self.env['ir.actions.report'].sudo()._render_qweb_pdf(
                'nx_employee_portal_advanced.action_report_hr_document', res_ids=[rec.id]
            )
            
            doc_code = dict(rec._fields['document_type'].selection).get(rec.document_type, 'document').lower().replace(' ', '_')
            emp_name = rec.employee_id.name.replace(' ', '_') if rec.employee_id else 'employee'
            filename = f"{doc_code}_{emp_name}_{rec.id}.pdf"

            rec.write({
                'file_binary': base64.b64encode(pdf_content),
                'file_name': filename,
            })
        return True

    def action_issue(self):
        for rec in self:
            if not rec.file_binary:
                rec.action_generate_pdf()
            rec.write({
                'state': 'issued',
                'date_issued': fields.Date.today()
            })

    def action_reject(self, reason=None):
        for rec in self:
            vals = {'state': 'rejected'}
            if reason:
                vals['rejection_reason'] = reason
            rec.write(vals)
