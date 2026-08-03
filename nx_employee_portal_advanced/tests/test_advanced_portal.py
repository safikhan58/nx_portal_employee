# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError, UserError

@tagged('post_install', '-at_install', 'almaymaar_portal', 'nx_advanced_portal')
class TestNxEmployeePortalAdvanced(TransactionCase):

    def setUp(self):
        super().setUp()
        portal_group = self.env.ref('base.group_portal')

        self.employee = self.env['hr.employee'].create({
            'name': 'Portal Employee Advanced',
            'work_email': 'emp_advanced@almaymaar.com',
            'wage': 0.0,
        })
        self.portal_user = self.env['res.users'].create({
            'name': 'Portal User Advanced',
            'login': 'emp_advanced@almaymaar.com',
            'email': 'emp_advanced@almaymaar.com',
            'password': 'Password123!',
            'group_ids': [(6, 0, [portal_group.id])],
        })
        self.employee.user_id = self.portal_user.id

        self.loan = self.env['nx.loan.request'].create({
            'name': 'Test Loan',
            'employee_id': self.employee.id,
            'amount': 50000.0,
            'monthly_installment': 5000.0,
            'state': 'submitted',
        })

        self.doc = self.env['nx.hr.document'].create({
            'name': 'Test Document',
            'employee_id': self.employee.id,
            'document_type': 'salary_certificate',
            'state': 'requested',
        })

        self.duty = self.env['nx.field.duty'].create({
            'name': 'Test Field Duty',
            'employee_id': self.employee.id,
            'site_name': 'Site A',
            'state': 'assigned',
        })

    def test_01_portal_write_denied(self):
        """HIGH-1: Assert direct write access is denied for portal users on workflow models."""
        with self.assertRaises(AccessError):
            self.loan.with_user(self.portal_user).write({'state': 'paid'})

        with self.assertRaises(AccessError):
            self.doc.with_user(self.portal_user).write({'file_binary': b'fake_cert', 'state': 'issued'})

        with self.assertRaises(AccessError):
            self.duty.with_user(self.portal_user).write({'state': 'completed'})

    def test_02_get_employee_wage_no_guess(self):
        """HIGH-2: Assert UserError is raised when generating PDF for employee with no wage."""
        with self.assertRaises(UserError):
            self.doc.get_employee_wage()

        with self.assertRaises(UserError):
            self.doc.action_generate_pdf()

        self.assertFalse(self.doc.file_binary)

    def test_03_controller_inheritance(self):
        """LOW-1: Verify controller inheritance from NxEmployeePortal."""
        from odoo.addons.nx_employee_portal_advanced.controllers.main import NxAdvancedEmployeePortal
        from odoo.addons.nx_employee_portal.controllers.main import NxEmployeePortal
        self.assertTrue(issubclass(NxAdvancedEmployeePortal, NxEmployeePortal))
        self.assertEqual(NxAdvancedEmployeePortal._get_employee, NxEmployeePortal._get_employee)

    def test_04_field_duty_checkin_dynamic_coords(self):
        """Test field duty check-in captures dynamic coordinates instead of hardcoded Peshawar coordinates."""
        dynamic_lat = 31.5204
        dynamic_lng = 74.3587
        self.duty.action_site_checkin(lat=dynamic_lat, lng=dynamic_lng)
        self.assertEqual(self.duty.state, 'checked_in')
        self.assertAlmostEqual(self.duty.checkin_latitude, dynamic_lat, places=4)
        self.assertAlmostEqual(self.duty.checkin_longitude, dynamic_lng, places=4)

    def test_05_geo5_field_duty_multi_company_geofence_cascade(self):
        """GEO-5: Verify field duty records default geofence coordinates from their
        own company, not the other company's. Per odoo-development §3 (multi-company
        pattern) — reading company-specific settings must use the record's company_id."""
        company_lahore = self.env['res.company'].create({
            'name': 'Lahore Office GEO5',
            'nx_geofence_latitude': 31.5204,
            'nx_geofence_longitude': 74.3587,
            'nx_geofence_radius': 150.0,
        })
        company_karachi = self.env['res.company'].create({
            'name': 'Karachi Office GEO5',
            'nx_geofence_latitude': 24.8607,
            'nx_geofence_longitude': 67.0011,
            'nx_geofence_radius': 300.0,
        })

        emp_lahore = self.env['hr.employee'].create({
            'name': 'Emp Lahore GEO5',
            'company_id': company_lahore.id,
        })
        emp_karachi = self.env['hr.employee'].create({
            'name': 'Emp Karachi GEO5',
            'company_id': company_karachi.id,
        })

        duty_lahore = self.env['nx.field.duty'].create({
            'name': 'Duty Lahore GEO5',
            'employee_id': emp_lahore.id,
            'company_id': company_lahore.id,
            'site_name': 'Lahore Site',
        })
        duty_lahore._onchange_company_geofence()
        self.assertAlmostEqual(duty_lahore.target_latitude, 31.5204, places=4,
                               msg="Lahore duty should get Lahore company coords")
        self.assertAlmostEqual(duty_lahore.target_longitude, 74.3587, places=4)
        self.assertEqual(duty_lahore.geofence_radius, 150)

        duty_karachi = self.env['nx.field.duty'].create({
            'name': 'Duty Karachi GEO5',
            'employee_id': emp_karachi.id,
            'company_id': company_karachi.id,
            'site_name': 'Karachi Site',
        })
        duty_karachi._onchange_company_geofence()
        self.assertAlmostEqual(duty_karachi.target_latitude, 24.8607, places=4,
                               msg="Karachi duty should get Karachi company coords, not Lahore")
        self.assertAlmostEqual(duty_karachi.target_longitude, 67.0011, places=4)
        self.assertEqual(duty_karachi.geofence_radius, 300)
