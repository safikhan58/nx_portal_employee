# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ResCompany(models.Model):
    _inherit = 'res.company'

    nx_geofence_latitude = fields.Float(string="Geofence Latitude", digits=(16, 6))
    nx_geofence_longitude = fields.Float(string="Geofence Longitude", digits=(16, 6))
    nx_geofence_radius = fields.Float(string="Geofence Radius (Meters)", default=200.0)

    @api.constrains('nx_geofence_radius')
    def _check_geofence_radius_non_negative(self):
        """Enforce non-negative geofence radius — negative radius is nonsensical."""
        for company in self:
            if company.nx_geofence_radius < 0:
                raise ValidationError(
                    _("Geofence radius for company '%s' must be zero or positive.", company.name)
                )
