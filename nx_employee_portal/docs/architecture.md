# Architecture & Extensibility Blueprint

## Technical Architecture

### 1. Data Models
- **`almaymaar.portal.announcement`**: Stores company-wide and department announcements.
- **`hr.employee` (Extension)**: Adds `portal_attendance_state` and `action_portal_attendance_toggle` helper method.
- **`res.users` (Extension)**: Adds computed helper link `employee_id`.

### 2. Controllers & Routing
- **`AlmaymaarEmployeePortal`** inherits `CustomerPortal` (`odoo.addons.portal.controllers.portal.CustomerPortal`).
- Routes:
  - `/my/attendance`: Attendance Dashboard & Check-In/Out UI
  - `/my/attendance/toggle`: Action route handling Check-In/Check-Out with GPS
  - `/my/payslips`: Payslip History Page
  - `/my/payslip/pdf/<id>`: PDF Payslip Generator
  - `/my/announcements`: Company Notices

### 3. Security Model
- **`base.group_portal`**: Read-only access to employee's own records.
- Record rules ensure strict data isolation: Employees can ONLY view their own payslips (`hr.payslip`) and attendance (`hr.attendance`).

---

## Future Feature Roadmap & Extensions

The module is designed with modular inheritance to easily support future HRMIS portal features:

1. **Leave & Time-Off Management (`/my/leaves`)**:
   - Allow portal employees to apply for leave with attachment upload.
   - Live leave balance counters (Casual, Sick, Annual).

2. **Loan & Advance Salary Requests (`/my/loans`)**:
   - Portal form to submit advance salary / loan requests.
   - Real-time approval workflow status.

3. **Expense Claims (`/my/expenses`)**:
   - Photo/receipt upload from smartphone camera for field expense reimbursement.

4. **Employee Document Wallet (`/my/documents`)**:
   - Access to signed contracts, tax withholding certificates, and experience letters.
