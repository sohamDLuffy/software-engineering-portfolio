<div align="center">

# Software Engineering Portfolio

### Soham Dhuri — full-stack projects from my resume, rebuilt as clean-room recreations

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/soham-dhuri-79920936b)
[![Football Data Analysis](https://img.shields.io/badge/Also-Football%20Data%20Analysis-1a7f37?style=flat-square)](https://github.com/sohamDLuffy/football-data-analysis)

</div>

> **Honesty note:** the original company code for these projects is not available to me, and none of it is reproduced here. Each project is a **clean-room recreation built from its resume description**, with fictional demo/seed data only — no proprietary code, data, or company references. Where a figure comes from my resume (e.g. CRM manual data entry −50%), it is attributed as a resume claim, not re-measured.

| Project | Stack | What it does | Highlights |
|---|---|---|---|
| [E-Training Module](e-training-module/) | **PHP · Laravel · MySQL** | Internal eLearning platform for new-recruit onboarding | Role dashboards (Admin/Trainer/Recruit), sequential module locking, randomised quizzes with tab-switch prevention + server lockout, certification workflow, admin CMS media upload, user archiving; 14 models, 15 migrations, feature/unit tests, standalone demo dashboard |
| [CRM Sales Automation](crm-sales-automation/) | **Python · FastAPI · SQL** (SQLAlchemy; SQLite demo, PostgreSQL/SQL Server-ready schema) | Sales CRM automating lead tracking, follow-ups and sales pipelines | Validated pipeline stages, overdue follow-up escalation, inventory + orders with stock reservation, KPI/conversion dashboards via explicit SQL, CSV import/export, audit log; `database/schema.sql` + `queries.sql` (10 reporting queries), **24 pytest tests passing**, SQL verified against SQLite |

*CRM note: the original resume project (May 2025) was C# / SQL Server; this recreation is implemented in Python + SQL at my request, keeping the same feature set and SQL-first design.*

## What recruiters should look at

- **E-Training:** `app/Services/` — `ProgressService` (sequential locking), `QuizService` (per-attempt randomisation, scoring, tab-switch lockout), `CertificationService` (eligibility + idempotent certificate issue); policies enforce locking even on direct URL access. Open [`e-training-module/demo/dashboard.html`](e-training-module/demo/dashboard.html) for a no-setup preview.
- **CRM:** `database/queries.sql` — one-round-trip KPIs, funnel conversion, weighted forecast, overdue escalation, low-stock and monthly sales in commented SQL; `app/services/` for pipeline/inventory business rules. Open [`crm-sales-automation/demo/dashboard.html`](crm-sales-automation/demo/dashboard.html) for a preview.

## Run them

```bash
# E-Training (PHP 8.2+, Composer, MySQL or SQLite)
cd e-training-module && composer install && cp .env.example .env
php artisan key:generate && php artisan migrate --seed && php artisan serve

# CRM (Python 3.11+)
cd crm-sales-automation && pip install -r requirements.txt
python -m app.seed && uvicorn app.main:app --reload   # docs at /docs
pytest
```

## Also in my portfolio

⚽ [Football Data Analysis](https://github.com/sohamDLuffy/football-data-analysis) — xG shot model (StatsBomb), player scouting engine, FPL optimiser, match predictor, player value analysis. I love football and FPL; these are my parallel data-science projects on real public data.

## Contact

- LinkedIn: [linkedin.com/in/soham-dhuri-79920936b](https://www.linkedin.com/in/soham-dhuri-79920936b)
- Open to work: Software Developer / Data Analyst roles, Mumbai · Thane · Navi Mumbai · remote (India), immediate joiner
