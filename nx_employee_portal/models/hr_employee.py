# -*- coding: utf-8 -*-
from odoo import models, fields, api

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    portal_attendance_state = fields.Selection([
        ('checked_in', 'Checked In'),
        ('checked_out', 'Checked Out')
    ], compute='_compute_portal_attendance_state', string='Portal Attendance Status')

    @api.depends('attendance_ids.check_out')
    def _compute_portal_attendance_state(self):
        for emp in self:
            open_attendance = emp.attendance_ids.filtered(lambda a: not a.check_out)
            emp.portal_attendance_state = 'checked_in' if open_attendance else 'checked_out'

    def action_portal_attendance_toggle(self, latitude=None, longitude=None):
        """Toggle check-in / check-out status for portal employee safely."""
        self.ensure_one()
        open_attendance = self.env['hr.attendance'].sudo().search([
            ('employee_id', '=', self.id),
            ('check_out', '=', False)
        ], limit=1)

        now = fields.Datetime.now()
        if open_attendance:
            vals = {'check_out': now}
            if latitude and longitude:
                try:
                    vals['out_latitude'] = float(latitude)
                    vals['out_longitude'] = float(longitude)
                except (ValueError, TypeError):
                    pass
            open_attendance.write(vals)
            return {'status': 'checked_out', 'attendance': open_attendance}
        else:
            vals = {
                'employee_id': self.id,
                'check_in': now,
            }
            if latitude and longitude:
                try:
                    vals['in_latitude'] = float(latitude)
                    vals['in_longitude'] = float(longitude)
                except (ValueError, TypeError):
                    pass
            new_att = self.env['hr.attendance'].sudo().create(vals)
            return {'status': 'checked_in', 'attendance': new_att}
