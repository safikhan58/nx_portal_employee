# -*- coding: utf-8 -*-
import logging
import werkzeug.urls
from odoo import http, fields, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.addons.nx_employee_portal.controllers.main import NxEmployeePortal

_logger = logging.getLogger(__name__)

class NxAdvancedEmployeePortal(NxEmployeePortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        employee = self._get_employee()

        if employee:
            loan_count = 0
            doc_count = 0
            field_duty_count = 0

            if 'nx.loan.request' in request.env:
                loan_count = request.env['nx.loan.request'].sudo().search_count([('employee_id', '=', employee.id)])

            if 'nx.hr.document' in request.env:
                doc_count = request.env['nx.hr.document'].sudo().search_count([
                    ('employee_id', '=', employee.id),
                    ('state', '=', 'issued')
                ])

            if 'nx.field.duty' in request.env:
                field_duty_count = request.env['nx.field.duty'].sudo().search_count([
                    ('employee_id', '=', employee.id),
                    ('state', 'in', ['assigned', 'checked_in'])
                ])

            values.update({
                'loan_count': loan_count,
                'doc_count': doc_count,
                'field_duty_count': field_duty_count,
                'has_advanced_portal': True,
            })

        return values

    # ---------------------------------------------------------
    # 1. Salary Advances & Loans Routes
    # ---------------------------------------------------------
    @http.route(['/my/loans', '/my/loans/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_loans(self, page=1, error=None, success=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Loan = request.env['nx.loan.request'].sudo()
        domain = [('employee_id', '=', employee.id)]
        loan_count = Loan.search_count(domain)

        pager = portal_pager(
            url="/my/loans",
            total=loan_count,
            page=page,
            step=10
        )

        loans = Loan.search(domain, order="request_date desc", limit=10, offset=pager['offset'])

        values = {
            'employee': employee,
            'loans': loans,
            'loan_count': loan_count,
            'page_name': 'loans',
            'pager': pager,
            'default_url': '/my/loans',
            'error_msg': error,
            'success_msg': "Salary advance / loan request submitted successfully!" if success else None,
        }
        return request.render('nx_employee_portal_advanced.portal_my_loans', values)

    @http.route(['/my/loan/create'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_loan_create(self, name=None, amount=None, monthly_installment=None, notes=None, **kw):
        employee = self._get_employee()
        if not employee or not name or not amount or not monthly_installment:
            return request.redirect('/my/loans?error=' + werkzeug.urls.quote('Please fill in all required loan fields.'))

        try:
            request.env['nx.loan.request'].sudo().create({
                'name': name,
                'employee_id': employee.id,
                'amount': float(amount),
                'monthly_installment': float(monthly_installment),
                'notes': notes,
                'state': 'submitted',
            })
        except Exception as e:
            _logger.warning("Error creating loan request: %s", str(e))
            return request.redirect('/my/loans?error=' + werkzeug.urls.quote(str(e)))

        return request.redirect('/my/loans?success=1')

    # ---------------------------------------------------------
    # 2. HR Document Vault Routes
    # ---------------------------------------------------------
    @http.route(['/my/documents', '/my/documents/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_documents(self, page=1, error=None, success=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Doc = request.env['nx.hr.document'].sudo()
        domain = [('employee_id', '=', employee.id)]
        doc_count = Doc.search_count(domain)

        pager = portal_pager(
            url="/my/documents",
            total=doc_count,
            page=page,
            step=10
        )

        documents = Doc.search(domain, order="request_date desc", limit=10, offset=pager['offset'])

        values = {
            'employee': employee,
            'documents': documents,
            'doc_count': doc_count,
            'page_name': 'documents',
            'pager': pager,
            'default_url': '/my/documents',
            'error_msg': error,
            'success_msg': "Document request submitted to HR department!" if success else None,
        }
        return request.render('nx_employee_portal_advanced.portal_my_documents', values)

    @http.route(['/my/document/request'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_document_request(self, name=None, document_type=None, notes=None, **kw):
        employee = self._get_employee()
        if not employee or not name or not document_type:
            return request.redirect('/my/documents?error=' + werkzeug.urls.quote('Please select document title & type.'))

        try:
            request.env['nx.hr.document'].sudo().create({
                'name': name,
                'employee_id': employee.id,
                'document_type': document_type,
                'notes': notes,
                'state': 'requested',
            })
        except Exception as e:
            _logger.warning("Error requesting HR document: %s", str(e))
            return request.redirect('/my/documents?error=' + werkzeug.urls.quote(str(e)))

        return request.redirect('/my/documents?success=1')

    # ---------------------------------------------------------
    # 3. Field Duty & Site Inspection Tracker Routes
    # ---------------------------------------------------------
    @http.route(['/my/field_duties', '/my/field_duties/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_field_duties(self, page=1, error=None, success=None, **kw):
        employee = self._get_employee()
        if not employee:
            return request.render('nx_employee_portal.portal_no_employee_profile')

        Duty = request.env['nx.field.duty'].sudo()
        domain = [('employee_id', '=', employee.id)]
        duty_count = Duty.search_count(domain)

        pager = portal_pager(
            url="/my/field_duties",
            total=duty_count,
            page=page,
            step=10
        )

        duties = Duty.search(domain, order="assigned_date desc", limit=10, offset=pager['offset'])

        values = {
            'employee': employee,
            'duties': duties,
            'duty_count': duty_count,
            'page_name': 'field_duties',
            'pager': pager,
            'default_url': '/my/field_duties',
            'error_msg': error,
            'success_msg': "Field site check-in recorded successfully!" if success else None,
        }
        return request.render('nx_employee_portal_advanced.portal_my_field_duties', values)

    @http.route(['/my/field_duty/checkin'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_field_duty_checkin(self, duty_id=None, latitude=None, longitude=None, notes=None, **kw):
        employee = self._get_employee()
        duty = request.env['nx.field.duty'].sudo().browse(int(duty_id)) if duty_id else None
        if not employee or not duty or duty.employee_id.id != employee.id:
            return request.redirect('/my/field_duties?error=' + werkzeug.urls.quote('Invalid field duty task selection.'))

        try:
            duty.action_site_checkin(lat=latitude, lng=longitude, notes=notes)
        except Exception as e:
            _logger.warning("Error completing site checkin: %s", str(e))
            return request.redirect('/my/field_duties?error=' + werkzeug.urls.quote(str(e)))

        return request.redirect('/my/field_duties?success=1')
