# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PortalAnnouncement(models.Model):
    _name = 'almaymaar.portal.announcement'
    _description = 'Employee Portal Announcement & Notification'
    _order = 'create_date desc, priority desc'

    name = fields.Char(string='Title', required=True)
    content = fields.Html(string='Content', required=True)
    date_start = fields.Date(string='Start Date', default=fields.Date.context_today, required=True)
    date_end = fields.Date(string='End Date')
    active = fields.Boolean(string='Active', default=True)
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Important'),
        ('2', 'Urgent')
    ], string='Priority', default='0', required=True)

    target_type = fields.Selection([
        ('all', 'All Employees'),
        ('department', 'Specific Department'),
        ('employee', 'Specific Employees')
    ], string='Target Audience', default='all', required=True)

    department_id = fields.Many2one('hr.department', string='Department')
    employee_ids = fields.Many2many('hr.employee', 'portal_announcement_employee_rel', 'announcement_id', 'employee_id', string='Target Employees')

    @api.model
    def get_announcements_for_employee(self, employee_id=None):
        """Retrieve active announcements applicable to the given employee or current user."""
        today = fields.Date.context_today(self)
        domain = [
            ('active', '=', True),
            ('date_start', '<=', today),
            '|', ('date_end', '=', False), ('date_end', '>=', today)
        ]
        
        announcements = self.search(domain)
        if not employee_id:
            return announcements.filtered(lambda a: a.target_type == 'all')

        employee = self.env['hr.employee'].browse(employee_id)
        filtered = announcements.filtered(
            lambda a: a.target_type == 'all' or
                      (a.target_type == 'department' and a.department_id.id == employee.department_id.id) or
                      (a.target_type == 'employee' and employee.id in a.employee_ids.ids)
        )
        return filtered
