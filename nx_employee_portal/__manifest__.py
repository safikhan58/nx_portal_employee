# -*- coding: utf-8 -*-
{
    'name': 'NerithonX Employee Self-Service Portal',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Portal',
    'summary': 'Core Employee Self-Service Portal for Web Attendance, Time Off, Payslips, Expenses & Announcements',
    'description': """
NerithonX Employee Self-Service Portal (ESS Core)
=================================================
Developed by NerithonX Technologies Pvt. Ltd.
Core features for employee portal:
- Quick Web Check-In / Check-Out & Attendance History
- Time Off / Leave Requests & Balance Tracking
- My Salary & Payslips (View & PDF Download)
- My Reimbursements & Expense Claims
- Company Announcements & Broadcast Notices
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
        'mail',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/announcement_views.xml',
        'views/portal_templates.xml',
        'views/geofence_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
