# -*- coding: utf-8 -*-
import math
from odoo import models, fields, api

class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    in_location_label = fields.Char(
        string="Check-In Location Label",
        compute="_compute_location_telemetry",
        store=True,
        readonly=False
    )
    in_accuracy_radius = fields.Float(string="GPS Accuracy (meters)", default=5.0)
    in_verified_via = fields.Char(
        string="Verification Method",
        compute="_compute_location_telemetry",
        store=True,
        readonly=False
    )
    
    is_in_geofence = fields.Boolean(
        string="In Geofence",
        compute="_compute_location_telemetry",
        store=True
    )

    @api.depends('in_latitude', 'in_longitude', 'employee_id.company_id')
    def _compute_location_telemetry(self):
        for att in self:
            company = att.employee_id.company_id or att.env.company
            center_lat = company.nx_geofence_latitude
            center_lng = company.nx_geofence_longitude
            max_radius = company.nx_geofence_radius or 200.0

            if att.in_latitude and att.in_longitude:
                if not att.in_verified_via:
                    att.in_verified_via = "Mobile Browser GPS"
                if center_lat and center_lng:
                    lat1, lon1 = math.radians(att.in_latitude), math.radians(att.in_longitude)
                    lat2, lon2 = math.radians(center_lat), math.radians(center_lng)
                    dlat = lat2 - lat1
                    dlon = lon2 - lon1
                    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
                    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
                    distance = 6371000 * c  # Earth radius in meters
                    in_fence = (distance <= max_radius)
                    att.is_in_geofence = in_fence
                    if in_fence:
                        att.in_location_label = "Head Office"
                    else:
                        att.in_location_label = f"Field GPS ({att.in_latitude:.4f}, {att.in_longitude:.4f})"
                else:
                    att.is_in_geofence = True
                    att.in_location_label = f"GPS ({att.in_latitude:.4f}, {att.in_longitude:.4f})"
            else:
                att.is_in_geofence = False
                att.in_location_label = "Web Portal (No GPS)"
                att.in_verified_via = "Web Browser (No Location)"

