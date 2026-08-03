# -*- coding: utf-8 -*-
import logging
import werkzeug.urls
from odoo import http, fields, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager

_logger = logging.getLogger(__name__)

class NxEmployeePortal(CustomerPortal):

    def _get_employee(self):
        """Retrieve linked employee profile for current user scoped by user_id or email."""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)
        if not employee and user.email:
            employee = request.env['hr.employee'].sudo().search([('work_email', '=', user.email)], limit=1)
        return employee

    def _get_leave_balance(self, employee):
        """Shared helper to compute leave balance (allocated, taken, remaining) for an employee."""
        if not employee or 'hr.leave' not in employee.env:
            return {
                'total_allocated': 0.0,
                'total_taken': 0.0,
                'remaining_days': 0.0,
                'leave_count': 0,
            }

        env = employee.env
        allocations = env['hr.leave.allocation'].sudo().search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate')
        ])
        total_allocated = sum(allocations.mapped('number_of_days')) if allocations else 18.0

        Leave = env['hr.leave'].sudo()
        taken_leaves = Leave.search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate')
        ])
        total_taken = sum(taken_leaves.mapped('number_of_days'))
        remaining_days = max(0.0, total_allocated - total_taken)
        leave_count = Leave.search_count([('employee_id', '=', employee.id)])

        return {
            'total_allocated': total_allocated,
            'total_taken': total_taken,
            'remaining_days': remaining_days,
            'leave_count': leave_count,
        }

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        employee = self._get_employee()

        if employee:
            Attendance = request.env['hr.attendance'].sudo()
            Payslip = request.env['hr.payslip'].sudo()
            Announcement = request.env['almaymaar.portal.announcement'].sudo()

            open_attendance = Attendance.search([
                ('employee_id', '=', employee.id),
                ('check_out', '=', False)
            ], limit=1)

            today = fields.Date.today()
            first_of_month = today.replace(day=1)
            monthly_attendances = Attendance.search([
                ('employee_id', '=', employee.id),
                ('check_in', '>=', first_of_month)
            ])
            monthly_worked_hours = sum(monthly_attendances.mapped('worked_hours'))

            latest_payslip = Payslip.search([
                ('employee_id', '=', employee.id)
            ], order="date_from desc", limit=1)

            announcements = Announcement.get_announcements_for_employee(employee.id)

            # Leaves / Time Off Metrics
            leave_balance = self._get_leave_balance(employee)
            leave_count = leave_balance['leave_count']
            remaining_leave_days = leave_balance['remaining_days']

            # Expense Claims Metrics
            expense_count = 0
            pending_expense_count = 0
            if 'hr.expense' in request.env:
                Expense = request.env['hr.expense'].sudo()
                expense_count = Expense.search_count([('employee_id', '=', employee.id)])
                pending_expense_count = Expense.search_count([
                    ('employee_id', '=', employee.id),
                    ('state', 'in', ['draft', 'reported', 'submitted'])
                ])

            values.update({
                'employee': employee,
                'open_attendance': open_attendance,
                'monthly_worked_hours': round(monthly_worked_hours, 2),
                'latest_payslip': latest_payslip,
                'recent_announcements': announcements[:3],
                'announcement_count': len(announcements),
                'attendance_count': Attendance.search_count([('employee_id', '=', employee.id)]),
                'recent_attendances': Attendance.search([('employee_id', '=', employee.id)], order="check_in desc", limit=5),
                'payslip_count': Payslip.search_count([('employee_id', '=', employee.id)]),
                'leave_count': leave_count,
                'remaining_leave_days': round(remaining_leave_days, 1),
                'expense_count': expense_count,
                'pending_expense_count': pending_expense_count,
            })

        return values

    # ---------------------------------------------------------
    # Attendance Routes
    # ---------------------------------------------------------
    @http.route(['/my/attendance', '/my/attendance/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_attendance(self, page=1, sortby=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Attendance = request.env['hr.attendance'].sudo()
        domain = [('employee_id', '=', employee.id)]

        attendance_count = Attendance.search_count(domain)
        pager = portal_pager(
            url="/my/attendance",
            total=attendance_count,
            page=page,
            step=15
        )

        attendances = Attendance.search(
            domain,
            order="check_in desc",
            limit=15,
            offset=pager['offset']
        )

        open_attendance = Attendance.search([
            ('employee_id', '=', employee.id),
            ('check_out', '=', False)
        ], limit=1)

        values = {
            'employee': employee,
            'attendances': attendances,
            'open_attendance': open_attendance,
            'page_name': 'attendance',
            'pager': pager,
            'default_url': '/my/attendance',
        }
        return request.render('nx_employee_portal.portal_my_attendance', values)

    @http.route(['/my/attendance/history'], type='http', auth='user', website=True)
    def portal_my_attendance_history(self, **kw):
        """Attendance & Location History 60/40 Sub-Page."""
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Attendance = request.env['hr.attendance'].sudo()
        attendances = Attendance.search([('employee_id', '=', employee.id)], order="check_in desc", limit=20)
        selected_att = attendances[0] if attendances else None

        values = {
            'employee': employee,
            'attendances': attendances,
            'selected_att': selected_att,
            'page_name': 'attendance_history',
        }
        return request.render('nx_employee_portal.portal_attendance_history', values)

    @http.route(['/hr/field/geofence'], type='http', auth='user', website=True)
    def hr_field_geofence_dashboard(self, **kw):
        """ERP Field Operations & Geofencing Live Tracker (50/50 Split View)."""
        if not request.env.user.has_group('hr_attendance.group_hr_attendance_manager') \
           and not request.env.user.has_group('hr.group_hr_user'):
            return request.redirect('/my')

        company = request.env.company
        center_lat = company.nx_geofence_latitude or 0.0
        center_lng = company.nx_geofence_longitude or 0.0
        radius = int(company.nx_geofence_radius or 200)

        employees = request.env['hr.employee'].sudo().search([])
        field_team = []
        
        for emp in employees:
            latest_att = request.env['hr.attendance'].sudo().search([
                ('employee_id', '=', emp.id)
            ], order="check_in desc", limit=1)
            
            in_fence = latest_att.is_in_geofence if latest_att else True
            last_sync = latest_att.check_in.strftime('%I:%M %p') if latest_att and latest_att.check_in else 'N/A'
            emp_comp = emp.company_id or company
            lat = latest_att.in_latitude if (latest_att and latest_att.in_latitude) else (emp_comp.nx_geofence_latitude or center_lat)
            lng = latest_att.in_longitude if (latest_att and latest_att.in_longitude) else (emp_comp.nx_geofence_longitude or center_lng)
            
            field_team.append({
                'id': emp.id,
                'name': emp.name,
                'initials': "".join([p[0].upper() for p in emp.name.split()[:2]]) if emp.name else "E",
                'in_fence': in_fence,
                'last_sync': last_sync,
                'lat': lat,
                'lng': lng,
                'job_title': emp.job_title or 'Field Officer',
            })

        values = {
            'field_team': field_team,
            'geofence_center_lat': center_lat,
            'geofence_center_lng': center_lng,
            'geofence_radius': radius,
            'page_name': 'field_geofence',
        }
        return request.render('nx_employee_portal.hr_field_geofence_dashboard', values)

    @http.route(['/my/attendance/toggle'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_attendance_toggle(self, latitude=None, longitude=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.redirect('/my')

        employee.sudo().action_portal_attendance_toggle(latitude=latitude, longitude=longitude)
        return request.redirect('/my/attendance')

    # ---------------------------------------------------------
    # Leaves / Time Off Routes
    # ---------------------------------------------------------
    @http.route(['/my/leaves', '/my/leaves/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_leaves(self, page=1, error=None, success=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Leave = request.env['hr.leave'].sudo()
        domain = [('employee_id', '=', employee.id)]
        leave_count = Leave.search_count(domain)

        pager = portal_pager(
            url="/my/leaves",
            total=leave_count,
            page=page,
            step=10
        )

        leaves = Leave.search(
            domain,
            order="date_from desc",
            limit=10,
            offset=pager['offset']
        )

        # Fetch leave types that the employee is specifically allocated for
        allocations = request.env['hr.leave.allocation'].sudo().search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate')
        ])
        allocated_types = allocations.mapped('holiday_status_id')

        if allocated_types:
            leave_types = allocated_types
        else:
            company_allocs = request.env['hr.leave.allocation'].sudo().search([('state', '=', 'validate')])
            company_types = company_allocs.mapped('holiday_status_id')
            if company_types:
                leave_types = company_types
            else:
                leave_types = request.env['hr.leave.type'].sudo().search([
                    ('company_id', 'in', [False, employee.company_id.id]),
                    ('name', 'not ilike', 'HK'),
                    ('name', 'not ilike', 'ID '),
                    ('name', 'not ilike', 'IMSS'),
                ])

        leave_balance = self._get_leave_balance(employee)
        total_allocated = leave_balance['total_allocated']
        total_taken = leave_balance['total_taken']
        remaining_days = leave_balance['remaining_days']

        values = {
            'employee': employee,
            'leaves': leaves,
            'leave_types': leave_types,
            'total_allocated': total_allocated,
            'total_taken': total_taken,
            'remaining_days': remaining_days,
            'page_name': 'leaves',
            'pager': pager,
            'default_url': '/my/leaves',
            'error_msg': error,
            'success_msg': "Leave request submitted successfully!" if success else None,
        }
        return request.render('nx_employee_portal.portal_my_leaves', values)

    @http.route(['/my/leave/create'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_leave_create(self, holiday_status_id=None, date_from=None, date_to=None, name=None, **kw):
        employee = self._get_employee()
        if not employee or not holiday_status_id or not date_from or not date_to:
            return request.redirect('/my/leaves?error=' + werkzeug.urls.quote('Please fill in all required fields.'))

        try:
            request.env['hr.leave'].sudo().create({
                'name': name or 'Portal Time-Off Request',
                'employee_id': employee.id,
                'holiday_status_id': int(holiday_status_id),
                'request_date_from': date_from,
                'request_date_to': date_to,
            })
        except Exception as e:
            _logger.warning("Error creating portal leave request: %s", str(e))
            return request.redirect('/my/leaves?error=' + werkzeug.urls.quote(str(e)))

        return request.redirect('/my/leaves?success=1')

    # ---------------------------------------------------------
    # Expenses Routes
    # ---------------------------------------------------------
    @http.route(['/my/expenses', '/my/expenses/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_expenses(self, page=1, error=None, success=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Expense = request.env['hr.expense'].sudo()
        domain = [('employee_id', '=', employee.id)]
        expense_count = Expense.search_count(domain)

        pager = portal_pager(
            url="/my/expenses",
            total=expense_count,
            page=page,
            step=10
        )

        expenses = Expense.search(
            domain,
            order="date desc",
            limit=10,
            offset=pager['offset']
        )

        products = request.env['product.product'].sudo().search([('can_be_expensed', '=', True)])

        values = {
            'employee': employee,
            'expenses': expenses,
            'products': products,
            'page_name': 'expenses',
            'pager': pager,
            'default_url': '/my/expenses',
            'error_msg': error,
            'success_msg': "Expense claim filed successfully!" if success else None,
        }
        return request.render('nx_employee_portal.portal_my_expenses', values)

    @http.route(['/my/expense/create'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_expense_create(self, name=None, product_id=None, unit_amount=None, total_amount=None, price_unit=None, **kw):
        employee = self._get_employee()
        amt = total_amount or unit_amount or price_unit
        if not employee or not name or not product_id or not amt:
            return request.redirect('/my/expenses?error=' + werkzeug.urls.quote('Please fill in all required expense fields.'))

        try:
            val = float(amt)
            request.env['hr.expense'].sudo().create({
                'name': name,
                'employee_id': employee.id,
                'product_id': int(product_id),
                'price_unit': val,
                'total_amount_currency': val,
                'quantity': 1.0,
            })
        except Exception as e:
            _logger.warning("Error creating portal expense claim: %s", str(e))
            return request.redirect('/my/expenses?error=' + werkzeug.urls.quote(str(e)))

        return request.redirect('/my/expenses?success=1')

    # ---------------------------------------------------------
    # Payslips Routes
    # ---------------------------------------------------------
    @http.route(['/my/payslips', '/my/payslips/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_payslips(self, page=1, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Payslip = request.env['hr.payslip'].sudo()
        domain = [('employee_id', '=', employee.id)]

        payslip_count = Payslip.search_count(domain)
        pager = portal_pager(
            url="/my/payslips",
            total=payslip_count,
            page=page,
            step=10
        )

        payslips = Payslip.search(
            domain,
            order="date_from desc",
            limit=10,
            offset=pager['offset']
        )

        values = {
            'employee': employee,
            'payslips': payslips,
            'page_name': 'payslips',
            'pager': pager,
            'default_url': '/my/payslips',
        }
        return request.render('nx_employee_portal.portal_my_payslips', values)

    @http.route(['/my/payslip/pdf/<int:payslip_id>'], type='http', auth='user', website=True)
    def portal_payslip_pdf(self, payslip_id, **kw):
        employee = self._get_employee()
        if not employee:
            return request.redirect('/my')

        payslip = request.env['hr.payslip'].sudo().browse(payslip_id)
        if not payslip.exists() or payslip.employee_id.id != employee.id:
            return request.redirect('/my/payslips')

        pdf_content, _ = request.env['ir.actions.report'].sudo()._render_qweb_pdf(
            'hr_payroll.action_report_payslip', [payslip.id]
        )
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', str(len(pdf_content))),
            ('Content-Disposition', f'inline; filename="Payslip_{payslip.name or payslip.id}.pdf"')
        ]
        return request.make_response(pdf_content, headers=headers)

    # ---------------------------------------------------------
    # Announcements Route
    # ---------------------------------------------------------
    @http.route(['/my/announcements'], type='http', auth='user', website=True)
    def portal_my_announcements(self, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Announcement = request.env['almaymaar.portal.announcement'].sudo()
        announcements = Announcement.get_announcements_for_employee(employee.id)

        values = {
            'employee': employee,
            'announcements': announcements,
            'page_name': 'announcements',
        }
        return request.render('nx_employee_portal.portal_my_announcements', values)
