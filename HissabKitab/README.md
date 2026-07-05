# HissabKitab CRM — Flask + BigQuery edition

This is a port of the original Google Apps Script + Google Sheets CRM to
**Python Flask + Google BigQuery**, with:

- **Top-bar grouped navigation** instead of the sidebar — click a group
  ("Sales & Operations", "Data Imports", "Masters", "Admin") to reveal a
  dropdown panel of its pages, styled as a proper enterprise mega-menu rather
  than a flat horizontal strip.
- **Role-based auth** (`admin` / `user`) via Flask-Login, with an Admin →
  "Users & Roles" screen to create accounts, change roles, and disable users.
- **New feature**: an "Allocate to Trip" button on every existing payload row
  in the Enquiry screen. Clicking it jumps to `/trip?payload=<key>` and the
  Trip screen auto-opens a new allocation form with that payload pre-added.

## What maps to what (old → new)

| Old (Apps Script) | New (Flask) |
|---|---|
| `Code.gs` generic sheet engine (`readSheet_`, `queryData`, `addRecord`, ...) | `bigquery_client.py` |
| Sheet tab names (`SHEET_NAMES`) | `config.py` → `TABLES` (BigQuery table names) |
| `Enquiry.gs` | `blueprints/enquiry.py` |
| `trip_*` functions | `blueprints/trip.py` |
| `customer_*`/`contact_*` functions | `blueprints/customer.py` |
| `vehicle_*` functions | `blueprints/vehicle.py` + generic table API |
| `payment_*`/`hissab_*` functions | `blueprints/payment.py`, `blueprints/hissab.py` |
| Geotracker/FastTag/HPCL upload modules | `blueprints/imports.py` |
| `Index.html` + sidebar | `templates/base.html` (grouped top nav) |
| `Shared_ui.html`'s `DataTableModule` | `static/js/datatable.js` (same API, now calls `fetch` instead of `google.script.run`) |
| Sheet row number (`_row`) | Generated UUID column `_id` on every BigQuery table |
| (none) | `auth.py`, `blueprints/auth_routes.py`, `templates/login.html`, `templates/users_admin.html` |

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 1. Create the BigQuery dataset + tables
bq query --use_legacy_sql=false < schema/bigquery_schema.sql
# (or paste schema/bigquery_schema.sql into the BigQuery console)

# 2. Populate 12_Master_Dropdown equivalent (master_dropdown table) with your
#    City/State/Market Group/Employee Name/Employee Email lists — the same
#    data you had in the old Google Sheet tab.

# 3. Configure environment
export GCP_PROJECT_ID=your-gcp-project
export BQ_DATASET=hissabkitab
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
export SECRET_KEY=$(python -c "import secrets;print(secrets.token_hex(32))")

# 4. Create your first admin account (users table starts empty)
python scripts/create_admin.py you@company.com "StrongPassword123" "Your Name"

# 5. Run
flask --app app run --debug
# or in production:
gunicorn -w 4 -b 0.0.0.0:8080 "app:create_app()"
```

The service account needs BigQuery Data Editor + Job User roles on the
dataset/project.

## Roles

- **admin** — full access, including deleting records and the Users & Roles
  screen (`/admin/users`).
- **user** — can view everything and create/edit records in the operational
  tables (Enquiry, Trip, Hissab ledger, Customers) but cannot delete records
  or manage other users. Adjust `USER_WRITABLE` in
  `blueprints/table_api.py` to change which tables a plain user can write to.

## Extending to a new module

Every module follows the same pattern used by Vehicle/Payment/Hissab here:

1. Add the table to `config.TABLES` and to `schema/bigquery_schema.sql`.
2. Add a nav entry in `config.NAV_GROUPS`.
3. Add a tiny blueprint with just an `index()` route rendering a template
   (see `blueprints/vehicle.py`).
4. In the template, instantiate `new DataTableModule({ tableKey: '...', ... })`
   — listing, search, filters, sort, pagination, CSV/PDF export, and basic
   CRUD all come for free through `/api/table/<key>/...`. Only add a custom
   blueprint route (like `enquiry.py` or `trip.py` do) when you need
   business logic beyond plain CRUD — dependent dropdowns, computed fields,
   multi-table writes, etc.

## Known trade-offs worth knowing about

- **Auth latency**: the `users` table lives in BigQuery for consistency with
  the rest of the schema, but BigQuery's per-query latency (hundreds of ms)
  makes every login/permission check slower than a normal auth store. If
  login feels sluggish, move just the `users` table to Cloud SQL, Firestore,
  or even SQLite and keep everything else on BigQuery — `auth.py` is the only
  file that would need to change.
- **BigQuery UPDATE/DELETE DML** has stricter quotas than a transactional
  database. Fine for normal CRM usage; if you expect very high edit
  frequency on one table, consider a streaming buffer/staging pattern instead
  of the direct `UPDATE ... WHERE _id = ...` used here.
- The free Nominatim geocoder in `geo.py` is rate-limited and meant for light
  use — same caveat the original Apps Script version had.
