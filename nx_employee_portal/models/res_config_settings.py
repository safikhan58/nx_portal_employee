# -*- coding: utf-8 -*-
from odoo import models, fields

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    nx_geofence_latitude = fields.Float(
        related='company_id.nx_geofence_latitude',
        readonly=False,
        string="Geofence Latitude"
    )
    nx_geofence_longitude = fields.Float(
        related='company_id.nx_geofence_longitude',
        readonly=False,
        string="Geofence Longitude"
    )
    nx_geofence_radius = fields.Float(
        related='company_id.nx_geofence_radius',
        readonly=False,
        string="Geofence Radius (Meters)"
    )
