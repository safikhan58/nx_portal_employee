# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = 'res.users'

    employee_id = fields.Many2one('hr.employee', compute='_compute_employee_id', string='Linked HR Employee Profile', store=True)

    @api.depends('employee_ids')
    def _compute_employee_id(self):
        for user in self:
            user.employee_id = user.employee_ids[0] if user.employee_ids else False
