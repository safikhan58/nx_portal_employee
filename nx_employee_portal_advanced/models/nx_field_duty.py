# -*- coding: utf-8 -*-
from odoo import models, fields, api

class NxFieldDuty(models.Model):
    _name = 'nx.field.duty'
    _description = 'Field Duty & Site Inspection Tracker (No Project License)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'assigned_date desc, id desc'

    name = fields.Char(string='Field Duty / Inspection Title', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Assigned Field Employee', required=True, ondelete='cascade', tracking=True)
    site_name = fields.Char(string='Site Location Name', required=True)
    description = fields.Text(string='Task Instructions / Scope of Work')
    
    target_latitude = fields.Float(string='Target Latitude', digits=(10, 6), default=lambda self: self.env.company.nx_geofence_latitude)
    target_longitude = fields.Float(string='Target Longitude', digits=(10, 6), default=lambda self: self.env.company.nx_geofence_longitude)
    geofence_radius = fields.Integer(string='Geofence Radius (Meters)', default=lambda self: int(self.env.company.nx_geofence_radius or 200))

    @api.onchange('company_id', 'employee_id')
    def _onchange_company_geofence(self):
        comp = self.company_id or self.employee_id.company_id or self.env.company
        if comp.nx_geofence_latitude:
            self.target_latitude = comp.nx_geofence_latitude
        if comp.nx_geofence_longitude:
            self.target_longitude = comp.nx_geofence_longitude
        if comp.nx_geofence_radius:
            self.geofence_radius = int(comp.nx_geofence_radius)

    assigned_date = fields.Date(string='Assigned Date', default=fields.Date.context_today, required=True)
    checkin_time = fields.Datetime(string='Site Check-In Time', tracking=True)
    completion_time = fields.Datetime(string='Completion Time', tracking=True)

    checkin_latitude = fields.Float(string='Check-In Latitude', digits=(10, 6))
    checkin_longitude = fields.Float(string='Check-In Longitude', digits=(10, 6))
    checkin_photo = fields.Binary(string='Site Photo Proof', attachment=True)
    checkin_notes = fields.Text(string='Field Check-In Notes / Report')

    state = fields.Selection([
        ('assigned', 'Assigned'),
        ('checked_in', 'Checked In at Site'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='assigned', tracking=True)

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def action_site_checkin(self, lat=None, lng=None, notes=None):
        for rec in self:
            vals = {
                'state': 'checked_in',
                'checkin_time': fields.Datetime.now(),
            }
            if lat:
                vals['checkin_latitude'] = float(lat)
            if lng:
                vals['checkin_longitude'] = float(lng)
            if notes:
                vals['checkin_notes'] = notes
            rec.write(vals)

    def action_complete(self):
        for rec in self:
            rec.write({
                'state': 'completed',
                'completion_time': fields.Datetime.now(),
            })
