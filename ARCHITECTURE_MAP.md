# Architecture Map - electronic_invoice_tn

## 1) Module Metadata
- Name: `Electronic Invoice Tunisia`
- Version: `19.0.1.0.0`
- Depends: `account`, `web`, `sale`, `purchase`
- Python init: `models/__init__.py` imports all model files.

## 2) Backend Models (Python)

### Extended Odoo model
- `account.move` (via `_inherit` in `models/account_move_inherit.py`)
  - Adds e-invoice fields like `is_electronic_invoice`, `electronic_state`, `ttn_reference`, `xml_file`, `signature_hash`, etc.
  - Adds One2many relation: `electronic_invoice_ids -> electronic.invoice`
  - Key methods: `action_generate_electronic_invoice`, `action_sign_invoice`, `action_send_to_ttn`, `action_receive_ttn_status`, `action_generate_xml`, `action_view_electronic_invoices`

### New custom models
- `electronic.invoice` (`models/electronic_invoice.py`)
  - Core e-invoice object linked to `account.move`
  - Relations:
    - `move_id -> account.move`
    - `company_id -> res.company`
    - `partner_id (related) -> res.partner`

- `electronic.invoice.config` (`models/electronic_invoice_config.py`)
  - Configuration model for TTN / Fatoora and signature mode

- `electronic.invoice.log` (`models/electronic_invoice_log.py`)
  - Operational logs (type/status/message/reference)

- `electronic.invoice.test` (`models/electronic_invoice_test.py`)
  - Test flow model for sandbox/production simulation

### Abstract service models (dashboard/API style)
- `electronic.invoice.dashboard` (`models/dashboard.py`)
  - Method: `get_dashboard_data`
- `electronic.invoice.history` (`models/einvoice_history.py`)
  - Method: `get_history_data`
- `electronic.invoice.detail` (`models/einvoice_detail.py`)
  - Method: `get_invoice_detail(invoice_id)`
- `accounting.bilan.dashboard` (`models/accounting_bilan_dashboard.py`)
  - Method: `get_bilan_dashboard_data`

## 3) Cross-model Calls (`self.env[...]`) in project
- `account.move`
- `account.move.line`
- `electronic.invoice`
- `sale.order`
- `res.partner`

## 4) Frontend (OWL/JS)
Files in `static/src/js`:
- `dashboard.js` -> action tag `bid_dashboard`, template `BidDashboardTemplate`
- `einvoice_dashboard.js` -> action tag `einvoice_dashboard_action`, template `electronic_invoice_tn.EInvoiceDashboardTemplate`
- `einvoice_history.js` -> action tag `einvoice_history_action`, template `electronic_invoice_tn.EInvoiceHistoryTemplate`
- `einvoice_detail.js` -> action tag `einvoice_detail_action`, template `electronic_invoice_tn.EInvoiceDetailTemplate`
- `accounting_bilan_dashboard.js` -> action tag `electronic_invoice_tn.accounting_bilan_dashboard`, template `electronic_invoice_tn.AccountingBilanDashboard`
- `electronic_invoice_app.js` -> action tag `electronic_invoice_app`, template `ElectronicInvoiceAppTemplate`

## 5) XML Templates (frontend)
Files in `static/src/xml`:
- `dashboard_template.xml`
- `einvoice_dashboard_template.xml`
- `einvoice_history_template.xml`
- `einvoice_detail_template.xml`
- `accounting_bilan_dashboard_template.xml`
- `electronic_invoice_app.xml`
- plus helper fragments: `home.xml`, `system_status.xml`, `ttn_config.xml`, `invoice_test.xml`, `cachet_form.xml`

## 6) Views, Actions, Menus (backend XML)
Files in `views`:
- `dashboard_action.xml` (client action for global dashboard)
- `einvoice_dashboard_action.xml`
- `einvoice_history_action.xml`
- `einvoice_detail_action.xml`
- `accounting_bilan_dashboard_action.xml`
- `erp_menu.xml` (main menu tree: dashboards, vente, facturation, achats, reporting)
- `account_move_views.xml` (form inheritance for account.move)
- CRUD views/actions:
  - `electronic_invoice_views.xml`
  - `electronic_invoice_config_views.xml`
  - `electronic_invoice_log_views.xml`
  - `electronic_invoice_test_views.xml`

## 7) Security
- `security/ir.model.access.csv`
  - Access rights for custom models.

## 8) Assets Loaded in Backend
Declared in `__manifest__.py -> assets['web.assets_backend']`:
- CSS: `bid_theme.scss`, `electronic_invoice.scss`, `digigo_wizard.scss`, `accounting_bilan_dashboard.scss`
- JS: all dashboard/app scripts
- XML frontend templates

## 9) Practical Audit Workflow (for any Odoo addon)
1. Read `__manifest__.py` (`depends`, `data`, `assets`).
2. Read `models/__init__.py` to list loaded model files.
3. Scan models for `_name`, `_inherit`, relational fields, and `self.env[...]` calls.
4. Scan JS for `registry.category("actions")`, `orm.call`, `doAction`, template names.
5. Match action tags between `views/*.xml` and JS registry.
6. Verify menus in `erp_menu.xml` and security in `ir.model.access.csv`.

## 10) Useful Commands
- List model names/inheritance:
  - `rg -n "_name\s*=|_inherit\s*=" custom_addons/electronic_invoice_tn/models`
- List ORM calls to other models:
  - `Select-String -Path custom_addons/electronic_invoice_tn/models/*.py -Pattern "self.env[" -SimpleMatch`
- List frontend action registrations:
  - `Select-String -Path custom_addons/electronic_invoice_tn/static/src/js/*.js -Pattern 'registry.category("actions")' -SimpleMatch`
- List frontend backend calls:
  - `Select-String -Path custom_addons/electronic_invoice_tn/static/src/js/*.js -Pattern 'orm.call(' -SimpleMatch`
- List XML actions/menus:
  - `rg -n "ir.actions|<menuitem|<field name=\"tag\"" custom_addons/electronic_invoice_tn/views`
