# -*- coding: utf-8 -*-
{
    'name': 'NerithonX Employee Portal Advanced Extensions',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Portal',
    'summary': 'Advanced ESS Extensions: Salary Advances & Loans, HR Document Vault, and Field Duty & Site Tracker',
    'description': """
NerithonX Employee Self-Service Portal (Advanced Addon)
======================================================
Developed by NerithonX Technologies Pvt. Ltd.
Glued extension module extending `nx_employee_portal` with zero extra internal user licenses:
1. Salary Advance & Emergency Loan Requests (Apply, Approval Tracking, Installment Plan)
2. HR Document Vault (Self-Service Certificates: Salary Slips, Tax Statements, Experience Letters)
3. Field Duty & Site Inspection Tracker (Site Assignments, Field GPS Check-In & Photo Proofs)
    """,
    'author': 'NerithonX Technologies Pvt. Ltd',
    'website': 'https://nerithonx.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'portal',
        'hr',
        'hr_attendance',
        'hr_payroll',
        'hr_holidays',
        'hr_expense',
        'nx_employee_portal',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/nx_loan_views.xml',
        'views/nx_hr_document_views.xml',
        'views/hr_document_report_templates.xml',
        'views/nx_field_duty_views.xml',
        'views/portal_advanced_templates.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
