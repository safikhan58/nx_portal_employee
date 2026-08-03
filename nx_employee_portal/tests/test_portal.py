# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, HttpCase, tagged
from odoo.exceptions import ValidationError

@tagged('post_install', '-at_install', 'almaymaar_portal')
class TestAlmaymaarEmployeePortal(TransactionCase):

    def setUp(self):
        super().setUp()
        self.department = self.env['hr.department'].create({'name': 'Engineering Portal Test'})
        self.employee = self.env['hr.employee'].create({
            'name': 'Test Portal Employee',
            'department_id': self.department.id,
            'work_email': 'test_portal_employee@almaymaar.com'
        })
        portal_group = self.env.ref('base.group_portal')
        self.user = self.env['res.users'].create({
            'name': 'Test Portal Employee User',
            'login': 'test_portal_employee@almaymaar.com',
            'email': 'test_portal_employee@almaymaar.com',
            'group_ids': [(6, 0, [portal_group.id])],
        })
        self.employee.user_id = self.user.id

    def test_01_portal_attendance_toggle(self):
        """Test portal employee check-in and check-out toggle."""
        res = self.employee.action_portal_attendance_toggle(latitude=31.5204, longitude=74.3587)
        self.assertEqual(res['status'], 'checked_in')
        open_att = self.env['hr.attendance'].search([('employee_id', '=', self.employee.id), ('check_out', '=', False)])
        self.assertTrue(open_att)

        res2 = self.employee.action_portal_attendance_toggle(latitude=31.5204, longitude=74.3587)
        self.assertEqual(res2['status'], 'checked_out')
        self.assertFalse(self.env['hr.attendance'].search([('employee_id', '=', self.employee.id), ('check_out', '=', False)]))

    def test_02_announcement_filtering(self):
        """Test targeted announcement visibility rules."""
        ann_all = self.env['almaymaar.portal.announcement'].create({
            'name': 'Company Wide Holiday',
            'content': '<p>Holiday Notice</p>',
            'target_type': 'all',
        })
        ann_dept = self.env['almaymaar.portal.announcement'].create({
            'name': 'Engineering Meeting',
            'content': '<p>Tech Sync</p>',
            'target_type': 'department',
            'department_id': self.department.id,
        })

        announcements = self.env['almaymaar.portal.announcement'].get_announcements_for_employee(self.employee.id)
        self.assertIn(ann_all, announcements)
        self.assertIn(ann_dept, announcements)

    def test_05_multi_company_geofence(self):
        """MED-1: Test multi-company geofence coordinate configuration."""
        company_a = self.env['res.company'].create({
            'name': 'Company Lahore',
            'nx_geofence_latitude': 31.5204,
            'nx_geofence_longitude': 74.3587,
            'nx_geofence_radius': 100.0,
        })
        company_b = self.env['res.company'].create({
            'name': 'Company Karachi',
            'nx_geofence_latitude': 24.8607,
            'nx_geofence_longitude': 67.0011,
            'nx_geofence_radius': 300.0,
        })

        emp_a = self.env['hr.employee'].create({
            'name': 'Emp Lahore',
            'company_id': company_a.id,
        })
        emp_b = self.env['hr.employee'].create({
            'name': 'Emp Karachi',
            'company_id': company_b.id,
        })

        att_a = self.env['hr.attendance'].create({
            'employee_id': emp_a.id,
            'in_latitude': 31.5204,
            'in_longitude': 74.3587,
        })
        att_b = self.env['hr.attendance'].create({
            'employee_id': emp_b.id,
            'in_latitude': 31.5204,
            'in_longitude': 74.3587,
        })

        self.assertTrue(att_a.is_in_geofence)
        self.assertFalse(att_b.is_in_geofence)

        duty_a = self.env['nx.field.duty'].create({
            'name': 'Duty Lahore',
            'employee_id': emp_a.id,
            'company_id': company_a.id,
            'site_name': 'Site Lahore',
        })
        duty_a._onchange_company_geofence()
        self.assertAlmostEqual(duty_a.target_latitude, 31.5204, places=4)
        self.assertAlmostEqual(duty_a.target_longitude, 74.3587, places=4)
        self.assertEqual(duty_a.geofence_radius, 100)

    def test_06_leave_balance_consistency(self):
        """MED-2: Test consistency of leave balance calculation across dashboard and leaves page."""
        leave_type = self.env['hr.leave.type'].create({
            'name': 'Paid Leave Test',
            'requires_allocation': 'yes',
        })
        alloc = self.env['hr.leave.allocation'].create({
            'name': '10 Days Allocation',
            'employee_id': self.employee.id,
            'holiday_status_id': leave_type.id,
            'number_of_days': 10.0,
        })
        if hasattr(alloc, 'action_validate'):
            alloc.action_validate()
        else:
            alloc.sudo().write({'state': 'validate'})

        leave = self.env['hr.leave'].create({
            'name': '3 Days Leave',
            'employee_id': self.employee.id,
            'holiday_status_id': leave_type.id,
            'request_date_from': '2026-08-10',
            'request_date_to': '2026-08-12',
            'number_of_days': 3.0,
        })
        if hasattr(leave, 'action_validate'):
            leave.action_validate()
        elif hasattr(leave, 'action_approve'):
            leave.action_approve()
        else:
            leave.sudo().write({'state': 'validate'})

        from odoo.addons.nx_employee_portal.controllers.main import NxEmployeePortal
        portal_ctrl = NxEmployeePortal()
        balance = portal_ctrl._get_leave_balance(self.employee)

        self.assertEqual(balance['total_allocated'], 10.0)
        self.assertEqual(balance['total_taken'], 3.0)
        self.assertEqual(balance['remaining_days'], 7.0)

    def test_07_dynamic_geolocation_capture(self):
        """Test that device coordinates passed to action_portal_attendance_toggle are dynamic and saved accurately."""
        dynamic_lat = 24.8607
        dynamic_lng = 67.0011
        res = self.employee.action_portal_attendance_toggle(latitude=dynamic_lat, longitude=dynamic_lng)
        self.assertEqual(res['status'], 'checked_in')
        att = res['attendance']
        self.assertAlmostEqual(att.in_latitude, dynamic_lat, places=4)
        self.assertAlmostEqual(att.in_longitude, dynamic_lng, places=4)

        checkout_lat = 24.8615
        checkout_lng = 67.0020
        res2 = self.employee.action_portal_attendance_toggle(latitude=checkout_lat, longitude=checkout_lng)
        self.assertEqual(res2['status'], 'checked_out')
        self.assertAlmostEqual(att.out_latitude, checkout_lat, places=4)
        self.assertAlmostEqual(att.out_longitude, checkout_lng, places=4)

    def test_08_geo1_settings_wizard_configures_geofence(self):
        """GEO-1: Prove geofence fields are settable through res.config.settings wizard.
        Per odoo-development §3 (Constraints) and §4 (Views) — the settings view
        must expose these fields and saving must propagate to res.company."""
        # Use the settings wizard, not direct ORM write, to prove the view works
        settings = self.env['res.config.settings'].create({
            'nx_geofence_latitude': 31.5204,
            'nx_geofence_longitude': 74.3587,
            'nx_geofence_radius': 500.0,
        })
        settings.execute()
        company = self.env.company
        self.assertAlmostEqual(company.nx_geofence_latitude, 31.5204, places=4,
                               msg="Settings wizard should propagate latitude to company")
        self.assertAlmostEqual(company.nx_geofence_longitude, 74.3587, places=4,
                               msg="Settings wizard should propagate longitude to company")
        self.assertAlmostEqual(company.nx_geofence_radius, 500.0, places=1,
                               msg="Settings wizard should propagate radius to company")

    def test_09_geo1_negative_radius_constraint(self):
        """GEO-1: Per odoo-development §3 — negative geofence radius is rejected by @api.constrains."""
        with self.assertRaises(ValidationError):
            self.env['res.company'].create({
                'name': 'Bad Radius Co',
                'nx_geofence_radius': -50.0,
            })

    def test_10_geo2_menu_item_exists(self):
        """GEO-2: Assert ir.ui.menu for geofence tracker is loaded after module install.
        Per odoo-development §1 (manifest conventions) — data files in manifest
        must actually create their records in the database."""
        menu = self.env.ref('nx_employee_portal.menu_hr_field_geofence_tracker', raise_if_not_found=False)
        self.assertTrue(menu, "Geofence tracker menu item should exist after module install")
        self.assertTrue(menu.action, "Menu item should have an associated action")


@tagged('post_install', '-at_install', 'almaymaar_portal')
class TestPortalSecurityHttp(HttpCase):

    def setUp(self):
        super().setUp()
        portal_group = self.env.ref('base.group_portal')
        
        self.emp_a = self.env['hr.employee'].create({'name': 'Employee A', 'work_email': 'emp_a@test.com'})
        self.user_a = self.env['res.users'].create({
            'name': 'User A',
            'login': 'user_a_portal',
            'email': 'emp_a@test.com',
            'password': 'Password123!',
            'group_ids': [(6, 0, [portal_group.id])],
        })
        self.emp_a.user_id = self.user_a.id

        self.emp_b = self.env['hr.employee'].create({'name': 'Employee B', 'work_email': 'emp_b@test.com'})
        self.user_b = self.env['res.users'].create({
            'name': 'User B',
            'login': 'user_b_portal',
            'email': 'emp_b@test.com',
            'password': 'Password123!',
            'group_ids': [(6, 0, [portal_group.id])],
        })
        self.emp_b.user_id = self.user_b.id

        self.user_c = self.env['res.users'].create({
            'name': 'User C No Employee',
            'login': 'user_c_portal',
            'email': 'user_c@test.com',
            'password': 'Password123!',
            'group_ids': [(6, 0, [portal_group.id])],
        })

        struct = self.env['hr.payroll.structure'].search([], limit=1)
        if not struct:
            struct = self.env['hr.payroll.structure'].create({'name': 'Test Struct'})
        self.payslip_b = self.env['hr.payslip'].create({
            'name': 'Payslip B',
            'employee_id': self.emp_b.id,
            'struct_id': struct.id,
        })

    def test_03_payslip_pdf_security(self):
        """CRIT-1: Negative test for payslip PDF authorization bypass."""
        self.authenticate('user_c_portal', 'Password123!')
        res_c = self.url_open(f'/my/payslip/pdf/{self.payslip_b.id}', allow_redirects=False)
        self.assertIn(res_c.status_code, (301, 302, 303))
        self.assertNotIn(b'%PDF', res_c.content)
        self.assertNotIn(b'Payslip B', res_c.content)

        self.authenticate('user_a_portal', 'Password123!')
        res_a = self.url_open(f'/my/payslip/pdf/{self.payslip_b.id}', allow_redirects=False)
        self.assertIn(res_a.status_code, (301, 302, 303))
        self.assertNotIn(b'%PDF', res_a.content)
        self.assertNotIn(b'Payslip B', res_a.content)

    def test_04_geofence_dashboard_security(self):
        """CRIT-2: Negative test for geofence dashboard route security."""
        self.authenticate('user_a_portal', 'Password123!')
        res = self.url_open('/hr/field/geofence', allow_redirects=False)
        self.assertIn(res.status_code, (301, 302, 303))
        self.assertNotIn(b'field_team', res.content)
        self.assertNotIn(b'Employee B', res.content)

    def test_11_geo3_geolocation_script_once_in_attendance_page(self):
        """GEO-3: Verify the geolocation script block appears exactly once in the
        rendered attendance page HTML. Per odoo-development §11 (code hygiene) —
        duplicate script blocks would cause double-binding of form submit listeners."""
        self.authenticate('user_a_portal', 'Password123!')
        res = self.url_open('/my/attendance', allow_redirects=True)
        body = res.text
        # The guard pattern uses __nxGeoScriptInitialized exactly twice per script
        # instance (one if-check + one assignment). 2 = exactly one script block.
        guard_count = body.count('__nxGeoScriptInitialized')
        self.assertEqual(guard_count, 2,
                         f"Geolocation init guard should appear exactly twice (check+set in one script), found {guard_count}")
        # Count occurrences of getCurrentPosition — should be exactly 1 per script
        geo_api_count = body.count('getCurrentPosition')
        self.assertEqual(geo_api_count, 1,
                         f"getCurrentPosition should appear exactly once, found {geo_api_count}")

    # GEO-4 manual verification note:
    # The insecure-context warning (id="nx_insecure_context_warning") is rendered client-side
    # by JavaScript when window.isSecureContext === false. Since HttpCase tests run over
    # localhost (a secure context), we cannot trigger the insecure path in automated tests.
    # Manual QA steps:
    # 1. Access the portal attendance page over plain HTTP (not HTTPS, not localhost)
    # 2. Verify a Bootstrap alert-warning with id="nx_insecure_context_warning" appears
    #    above the check-in form with text about HTTPS requirement
    # 3. Access the same page over HTTPS or localhost
    # 4. Verify no such warning appears
    # 5. In both cases, verify the check-in button still functions (form submits without GPS)
