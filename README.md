**ERISA Claims Analytics (Django + DRF)**

- Ingests pipe-delimited claim CSVs and normalizes into models.
- REST API with filtering, ordering, search, and metrics.
- Simple dashboard with key stats and Chart.js visualizations.

**Quick Start**

- Create virtualenv and install deps:
  - `python -m venv .venv && .venv/Scripts/activate` (Windows)
  - `pip install -r requirements.txt`
- Configure env: copy `.env.example` to `.env` if needed.
- Initialize DB and import data:
  - `python manage.py migrate`
  - `python manage.py ingest_claims claim_list_data.csv claim_detail_data.csv --truncate`
- Run server: `python manage.py runserver`
- Visit UI: `http://127.0.0.1:8000/` and API: `http://127.0.0.1:8000/api/`.

**API Highlights**

- `GET /api/claims/` with filters: `status`, `insurer`, `min_billed`, `max_billed`, `min_paid`, `max_paid`, `start_date`, `end_date`.
- `GET /api/claims/{id}/` detailed view with denial reason and CPT codes.
- `GET /api/claims/metrics/` aggregate metrics: totals, top denial reasons, top CPT codes, by insurer.

**CSV Format**

- claim_list_data.csv (pipe `|` delimited): `id|patient_name|billed_amount|paid_amount|status|insurer_name|discharge_date`
- claim_detail_data.csv (pipe `|` delimited): `id|claim_id|denial_reason|cpt_codes` where `cpt_codes` is a comma-separated list.

**Release Packaging (excludes requirements/data)**

- Run: `python scripts/package_release.py`
- Produces `release.zip` excluding: `req.pdf`, `requirements_extracted.txt`, `*.csv`, and the `scripts/` folder by default.

**Notes**

- Uses SQLite by default; can switch to Postgres via `.env`.
- Admin available at `/admin/`.
- Extend metrics/visualizations as needed.

