<div align="center">

**SOHAM DHURI · PORTFOLIO**

# Software Engineering Portfolio

### Full-stack projects from my resume, rebuilt as clean-room recreations

![PHP](https://img.shields.io/badge/PHP-0B1220?style=flat-square&logo=php&logoColor=white) ![Laravel](https://img.shields.io/badge/Laravel-0B1220?style=flat-square&logo=laravel&logoColor=white) ![Python](https://img.shields.io/badge/Python-0B1220?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0B1220?style=flat-square&logo=fastapi&logoColor=white) ![SQL](https://img.shields.io/badge/SQL-0B1220?style=flat-square) ![tests: 74](https://img.shields.io/badge/tests-96-0E9F6E?style=flat-square&labelColor=1E293B)

[LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b) · [GitHub profile](https://github.com/sohamDLuffy) · [Football Data Analysis](https://github.com/sohamDLuffy/football-data-analysis)

[Projects](#projects) · [Architecture](#architecture) · [Design & UX](#design--ux) · [Testing](#testing) · [Run them](#run-them)

</div>

> **Honesty note:** the original company code for these projects is not available to me, and none of it is reproduced here. Each project is a **clean-room recreation built from its resume description**, with fictional demo/seed data only — no proprietary code, data, or company references. Where a figure comes from my resume (e.g. CRM manual data entry −50%), it is attributed as a resume claim, not re-measured.

## Projects

| Project | Stack | What it does | Highlights |
|---|---|---|---|
| [E-Training Module](e-training-module/) | **PHP · Laravel · MySQL** | Internal eLearning platform for new-recruit onboarding | Role dashboards (Admin/Trainer/Recruit), sequential module locking, randomised quizzes with tab-switch prevention + server lockout, certification workflow, admin CMS media upload, user archiving, **learning analytics** (completion-risk/at-risk learners, quiz pass-rate + hardest questions, next-lesson recommendations); 14 models, 15 migrations, **41 PHPUnit tests**, standalone demo dashboard |
| [CRM Sales Automation](crm-sales-automation/) | **Python · FastAPI · SQL** (SQLAlchemy; SQLite demo, PostgreSQL/SQL Server-ready schema) | Sales CRM automating lead tracking, follow-ups and sales pipelines | Validated pipeline stages, overdue follow-up escalation, inventory + orders with stock reservation, KPI/conversion dashboards via explicit SQL, **pipeline intelligence** (explainable lead scoring, priority queue + next-best-action, reminder buckets, weighted revenue forecast, stale/at-risk leads), CSV import/export, audit log; `database/schema.sql` + `queries.sql` (10 reporting queries), **55 pytest tests**, SQL verified against SQLite |

*CRM note: the original resume project (May 2025) was C# / SQL Server; this recreation is implemented in Python + SQL at my request, keeping the same feature set and SQL-first design.*

## Architecture

Both projects keep business rules in a service layer, so the web UI, API and
tests all exercise identical logic:

```mermaid
flowchart LR
    A[Browser UI / demo dashboard] --> B[Routes + auth / role middleware]
    B --> C[Controllers / API routers]
    C --> D[Service layer — business rules]
    D --> E[(MySQL / SQL Server / SQLite)]
    D -.-> F[Tests: 55 CRM + 41 E-Training]
```

## Design & UX

A shared dark, premium presentation language runs through the demos and this
portfolio, while each product keeps its own accent:

| Element | Choice |
|---|---|
| Colour | Deep-navy surfaces (`#0F172A`) with slate cards (`#1E293B`) and off-white text in the CRM demo; the E-Training demo pairs a dark `#111827` shell with indigo `#4F46E5`, emerald `#0E9F6E` (success) and amber `#D97706` (warnings) on a light content surface |
| Typography | System font stack (`system-ui, "Segoe UI", Roboto`) in the CRM; Inter with system fallbacks in E-Training — fast, native-feeling, no layout shift |
| Layout | KPI cards and status-first dashboards: pipeline kanban and overdue follow-ups in the CRM; role dashboards (Admin / Trainer / Recruit) with progress and locking state in E-Training |
| Interactivity | Standalone demo dashboards open with no setup — [CRM demo](crm-sales-automation/demo/dashboard.html), [E-Training demo](e-training-module/demo/dashboard.html) (clone/download to view rendered; GitHub shows HTML as source). The full apps add live search/filter/pagination, kanban stage transitions, quiz randomisation and the tab-switch guard |

## Testing

| Project | Tests | What they cover |
|---|---|---|
| [CRM Sales Automation](crm-sales-automation/) | **55** pytest | Pipeline transition matrix, overdue/escalation logic, dashboard KPI SQL vs Python recomputation, lead scoring/reminders/forecast/next-best-action, CSV round-trip, inventory/order lifecycle, auth roles, SQL schema/seed/queries execution |
| [E-Training Module](e-training-module/) | **41** PHPUnit | Sequential locking, quiz randomisation/scoring and tab-switch lockout, certification eligibility and idempotent issue, role access and user archiving, completion-risk/quiz-insight/next-lesson analytics |
| **Total (this repo)** | **96** | **218** across this repo and [Football Data Analysis](https://github.com/sohamDLuffy/football-data-analysis) (122) |

## What recruiters should look at

- **E-Training:** `app/Services/` — `ProgressService` (sequential locking), `QuizService` (per-attempt randomisation, scoring, tab-switch lockout), `CertificationService` (eligibility + idempotent certificate issue), `AnalyticsService` (completion risk, quiz insights, next-lesson); policies enforce locking even on direct URL access. Open [`e-training-module/demo/dashboard.html`](e-training-module/demo/dashboard.html) for a no-setup preview.
- **CRM:** `database/queries.sql` — one-round-trip KPIs, funnel conversion, weighted forecast, overdue escalation, low-stock and monthly sales in commented SQL; `app/services/` for pipeline/inventory rules and `intelligence.py` (lead scoring, forecast, next-best-action). Open [`crm-sales-automation/demo/dashboard.html`](crm-sales-automation/demo/dashboard.html) for a preview.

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

[Football Data Analysis](https://github.com/sohamDLuffy/football-data-analysis) — xG shot model (StatsBomb), player scouting engine, FPL optimiser, match predictor, player value analysis. I love football and FPL; these are my parallel data-science projects on real public data.

## Contact

- LinkedIn: [linkedin.com/in/soham-dhuri-79920936b](https://www.linkedin.com/in/soham-dhuri-79920936b)
- Open to work: Software Developer / Data Analyst roles, Mumbai · Thane · Navi Mumbai · remote (India), immediate joiner

---

<div align="center">

Part of the **Soham Dhuri** portfolio · [Football Data Analysis](https://github.com/sohamDLuffy/football-data-analysis) · [LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b)

</div>
