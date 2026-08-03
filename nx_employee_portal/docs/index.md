# Almaymaar Employee Self-Service (ESS) Portal

## Overview
The `almaymaar_employee_portal` module extends Odoo 19 Enterprise Portal (`base.group_portal`) to provide a complete Employee Self-Service interface for field workers, corporate staff, and remote employees.

## Key Modules & Features

### 1. Web Check-In / Check-Out (`/my/attendance`)
- **Web & Mobile Attendance**: Allows portal employees to check-in and check-out with a single tap.
- **HTML5 Geolocation Tagging**: Captures GPS latitude & longitude (`in_latitude`, `in_longitude`, `out_latitude`, `out_longitude`) for field validation.
- **Attendance History**: Monthly attendance table showing check-in time, check-out time, active sessions, and worked hours.

### 2. Payslip & Salary History (`/my/payslips`)
- **Salary Overview**: Displays monthly basic wage, allowances, deductions, and net payable salary.
- **PDF Download**: Direct route (`/my/payslip/pdf/<id>`) allowing employees to download official payslip PDFs.

### 3. Company Announcements & Notifications (`/my/announcements`)
- **Targeted Notices**: Announcements can be targeted to **All Employees**, **Specific Departments**, or **Individual Employees**.
- **Priority Alerts**: Supports Normal, Important, and Urgent priority flags.

### 4. Tasks & Project Tracking (`/my/tasks`)
- Native integration with Odoo `project` portal allowing employees to view assigned tasks and track progress.

---

## Installation Guide
1. Place the `almaymaar_employee_portal` folder in `/opt/odoo/staging-custom-addons/`.
2. Update the Odoo Apps list:
   - In Odoo Backend, activate Developer Mode -> Apps -> **Update Apps List**.
   - Search `Almaymaar Employee Self-Service Portal` and click **Install**.
3. Link Users to Employees:
   - Under **HR -> Employees**, set the **Related User** field (`user_id`) to the employee's Portal User account.
