<div align="center">

**SOHAM DHURI · SOFTWARE ENGINEERING PORTFOLIO**

# E-Training Module

### Internal eLearning for new-recruit onboarding — locking, quizzes, certification

![PHP](https://img.shields.io/badge/PHP-0B1220?style=flat-square&logo=php&logoColor=white) ![Laravel](https://img.shields.io/badge/Laravel-0B1220?style=flat-square&logo=laravel&logoColor=white) ![MySQL](https://img.shields.io/badge/MySQL-0B1220?style=flat-square&logo=mysql&logoColor=white) ![tests: 28](https://img.shields.io/badge/tests-41-0E9F6E?style=flat-square&labelColor=1E293B)

[← Portfolio](../) · [Demo dashboard](demo/dashboard.html) · [LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b)

</div>

---

**Full-stack internal eLearning platform for new-recruit onboarding** — PHP · Laravel 12 · MySQL
*(resume project, May 2026)*

> **Clean-room recreation.** The original project was built inside a company
> environment and its source, data and branding are not available or
> shareable. This repository is an independent re-implementation written
> from the resume description alone. It contains **no proprietary company
> code or data**; every user, course, question and number in the seed data
> and demo is fictional.

**No PHP handy?** Open [`demo/dashboard.html`](demo/dashboard.html) in a
browser for a standalone visual preview of the three dashboards and the
quiz tab-switch guard.

---

## Features (mapped to the resume description)

| Resume claim | Where it lives in this codebase |
|---|---|
| Full-stack internal eLearning platform for new-recruit onboarding | Courses → Modules → Lessons curriculum, enrolments, progress tracking (`app/Models`, `database/migrations`) |
| Role-based dashboards (Admin / Trainer / Recruit) | `Admin\DashboardController`, `Trainer\DashboardController`, `Recruit\DashboardController`; `EnsureRole` middleware (`role:admin` etc.) + `UserRole` enum |
| Certification workflows | `CertificationService` — eligibility = all lessons complete **and** every course quiz passed; idempotent issue, `ET-YYYY-XXXXXXXX` certificate numbers, public verification page, revocation flag |
| Quiz randomisation | `QuizService::startAttempt()` Fisher–Yates shuffles question order per attempt and persists it, so refresh can't re-roll; resume returns the same attempt |
| Sequential module locking | `ProgressService` — first lesson `available`, rest `locked`; completing a lesson unlocks exactly the next one; `LessonPolicy` blocks direct URL access to locked lessons |
| Tab-switch prevention | `resources/js/tab-switch-guard.js` (`visibilitychange` + `window blur`, `sendBeacon` reporting, warning banner, lockout overlay) **plus server-side enforcement**: `QuizService::recordTabSwitch()` counts events and locks the attempt past the limit |
| Admin CMS video/photo upload | `Admin\MediaController` + `StoreMediaRequest` (MIME/size validation), `media_assets` table, lessons attach uploaded media |
| Learning analytics | `AnalyticsService` — completion-risk scoring (pace vs target, inactivity, failed quizzes) with reasons, at-risk learner list for trainers, quiz insights (pass rate, average score, hardest questions with small-sample flags), and sequential-unlock next-lesson recommendations; JSON API + trainer/recruit dashboard panels |
| User archiving | `Admin\UserController@archive/restore` — records retained for audit, login disabled (`EnsureNotArchived`), `audit_logs` entry for every archive/restore |

Extras that make it a coherent product rather than a feature pile: audit
log, Sanctum JSON API (`/api/courses`, progress, tab-switch reporting),
form-request validation, policies for every resource, factories + fictional
seed data, and a PHPUnit suite covering the four core rules.

## Architecture

```
Browser (Blade + tab-switch guard JS)
   │  routes/web.php (session auth, role middleware)   routes/api.php (Sanctum)
   ▼
Controllers ── FormRequests (validation) ── Policies (authorisation)
   │
   ▼
Services ── ProgressService (sequential locking)
         ├─ QuizService (randomisation, scoring, tab-switch lockout)
         ├─ CertificationService (eligibility, issue, numbering)
         └─ AnalyticsService (completion risk, quiz insights, next lesson)
   │
   ▼
Eloquent models ── MySQL (SQLite for tests/demo)
```

Business rules live in the services, not controllers, so the web UI,
API and tests all exercise identical logic. Controllers stay thin:
authorise → call service → render/redirect. Analytics rules are pure
functions over plain arrays (unit-tested without a database); thin
Eloquent adapters gather the rows. Every risk score and recommendation
carries its reasons, pass rate is `null` rather than a fake 0% before
anything is graded, and a locked lesson is never recommended.

### Analytics API (Sanctum)

| Method | Path | Who | Returns |
|---|---|---|---|
| GET | `/api/courses/{course}/analytics` | Admin, or the course's trainer | Learner count, average progress, at-risk learners with risk reasons, per-quiz insights |
| GET | `/api/quizzes/{quiz}/insights` | Admin, or the course's trainer | Pass rate, average score, hardest questions (correct rate, sample size, low-sample flag) |
| GET | `/api/courses/{course}/next-lesson` | Enrolled learner | Next unlocked lesson (or quiz/certificate step), progress, what it unlocks |

### Data model

```mermaid
erDiagram
    USERS ||--o{ ENROLLMENTS : enrols
    USERS ||--o{ MEDIA_ASSETS : uploads
    USERS ||--o{ CERTIFICATES : earns
    COURSES ||--|{ MODULES : contains
    MODULES ||--|{ LESSONS : contains
    MEDIA_ASSETS |o--o{ LESSONS : illustrates
    COURSES ||--o{ ENROLLMENTS : has
    ENROLLMENTS ||--|{ LESSON_PROGRESS : tracks
    LESSONS ||--o{ LESSON_PROGRESS : tracked_by
    COURSES ||--o{ QUIZZES : assessed_by
    QUIZZES ||--|{ QUESTIONS : contains
    QUIZZES ||--o{ QUIZ_ATTEMPTS : attempted_in
    USERS ||--o{ QUIZ_ATTEMPTS : makes
    QUIZ_ATTEMPTS ||--|{ QUIZ_ANSWERS : contains
    QUESTIONS ||--o{ QUIZ_ANSWERS : answered_by
    QUIZ_ATTEMPTS ||--o{ TAB_SWITCH_EVENTS : flagged_by
    ENROLLMENTS |o--o| CERTIFICATES : awards
    USERS ||--o{ AUDIT_LOGS : acts
```

### Request flow (quiz attempt)

1. Recruit opens `GET /quizzes/{quiz}` → `QuizPolicy` checks enrolment →
   `QuizService` creates (or resumes) an attempt with a shuffled,
   persisted `question_order`.
2. The Blade player renders questions in that order and arms the
   tab-switch guard with the attempt id and limit.
3. Each tab switch/blur POSTs to `/tab-switch-events`; the server logs a
   `tab_switch_events` row, increments the counter, and locks the attempt
   (`status = locked`) once the limit is exceeded — regardless of what the
   client does.
4. Submit → `QuizService::submitAttempt()` grades against
   `correct_option_index` (never sent to the browser), stores per-question
   answers, sets `passed`/`failed` against the pass mark.
5. If that pass completes the certification requirements,
   `CertificationService` issues the certificate immediately.

## Security notes

- Role checks are enforced twice: `EnsureRole` middleware on route groups
  **and** per-resource policies (e.g. a recruit guessing a locked lesson's
  URL gets 403 from `LessonPolicy`).
- Correct answers are `$hidden` on `Question` and never rendered.
- Tab-switch enforcement is server-side; the JS is a detector/warning UX,
  not the security boundary. (No web app can truly *prevent* tab switching
  — this design detects, warns, logs and locks, which is the honest
  version of the feature.)
- Media uploads validate MIME type and size; files land on the `public`
  disk under generated names, original names kept only as metadata.
- Archived users are logged out and blocked by middleware; their learning
  records remain for audit. Admins cannot archive themselves or other
  admins (`UserPolicy`).
- CSRF on all web forms, hashed passwords, session regeneration on login.

## Setup

Requirements: PHP 8.2+, Composer, MySQL 8 (or SQLite for a quick demo).

```bash
composer install
cp .env.example .env          # set DB_* for MySQL, or switch to SQLite (see comments)
php artisan key:generate
php artisan migrate --seed    # fictional demo data
php artisan storage:link      # for uploaded media
php artisan serve             # http://localhost:8000
```

### Demo accounts (fictional, seeded)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@demo.test` | `password` |
| Trainer | `trainer@demo.test` | `password` |
| Recruit | `recruit@demo.test` | `password` |
| Archived recruit (login should fail) | `archived@demo.test` | `password` |

The recruit is pre-enrolled in *New Recruit Onboarding* (3 modules,
6 lessons, 1 randomised quiz) so sequential locking, the quiz guard and
certification can be tried end to end.

## Design & UX

The [standalone demo dashboard](demo/dashboard.html) previews all three role
dashboards and the quiz tab-switch guard with no PHP setup. Its palette pairs
a dark shell (`#111827`) with a light content surface (`#F3F5F9`), indigo
(`#4F46E5`) as the brand accent, emerald (`#0E9F6E`) for completion/success
and amber (`#D97706`) for warnings such as tab-switch alerts. Typography is
Inter with system fallbacks. Interactivity mirrors the real rules: sequential
module locking state, randomised quiz flow, warning banner and lockout
overlay — so a reviewer can feel the product logic before running the app.
The real dashboards add a trainer "learners who need attention" panel
(risk level + reasons + quiz pass rates) and a recruit "next step" card
with an accessible progress bar and Continue link to the unlocked lesson;
the layout has a skip link, labelled navigation, alert/status roles and
horizontally scrolling tables on small screens.

## Testing

```bash
php artisan test        # or: vendor/bin/phpunit
```

Tests run on in-memory SQLite (`phpunit.xml`) and cover the rules that
matter:

- `SequentialLockingTest` — only lesson 1 open on enrolment; completing a
  lesson unlocks exactly the next; out-of-order completion is rejected.
- `QuizRandomisationTest` — shuffle is a permutation; attempt order is
  persisted and resume doesn't re-roll; fixed-order quizzes stay fixed.
- `QuizScoringTest` — pass mark, unanswered = incorrect, tab-switch lockout.
- `CertificationTest` — eligibility needs lessons **and** quiz; certificate
  number format; issuing is idempotent.
- `RoleAccessTest` / `UserArchivingTest` — dashboard isolation, archive /
  restore, archived login blocked, audit entries written.
- `AnalyticsServiceTest` (unit, no DB) — completion-risk levels and
  reasons, at-risk ordering, quiz pass rate / hardest questions /
  low-sample flags, next-lesson sequential-unlock rules including the
  blocked state. `AnalyticsApiTest` — trainer/admin-only analytics,
  recruit next-lesson flow, dashboard panels render.

> Verified 2026-12-29: `composer install && vendor/bin/phpunit` →
> **41 tests, 122 assertions, all passing** (PHP 8.3, in-memory SQLite),
> including the analytics API authorisation and dashboard rendering.

## Project layout

```
app/Enums/            UserRole, EnrollmentStatus, LessonType, ProgressStatus, AttemptStatus
app/Models/           User, Course, Module, Lesson, Enrollment, LessonProgress,
                      Quiz, Question, QuizAttempt, QuizAnswer, Certificate,
                      MediaAsset, TabSwitchEvent, AuditLog
app/Services/         ProgressService, QuizService, CertificationService, AnalyticsService
app/Http/Controllers/ Admin/ Trainer/ Recruit/ dashboards + Course, Lesson,
                      Quiz, Certificate, Media, User archive, TabSwitch, Api/
app/Http/Requests/    StoreCourse, StoreMedia, StoreQuiz, SubmitQuiz, ArchiveUser
app/Http/Middleware/  EnsureRole, EnsureNotArchived
app/Policies/         Course, Lesson, Quiz, Certificate, User
database/             15 migrations (FKs + indexes), DemoSeeder, factories
resources/views/      Blade: layouts, 3 dashboards, course/lesson, quiz player, certificate
resources/js/         tab-switch-guard.js
demo/dashboard.html   standalone visual demo (no PHP needed)
tests/                Feature + Unit PHPUnit suites
```

## Limitations & roadmap

- **Authoring UI** for modules/lessons/questions is intentionally minimal
  (course + quiz creation endpoints exist; curriculum editing is via
  seeders/tinker). A drag-and-drop curriculum builder is the natural next step.
- **Quiz timer** is stored (`time_limit_minutes`) but not yet enforced
  server-side; auto-submit on expiry is planned.
- **Media processing**: uploads are stored as-is — no transcoding,
  thumbnails or virus scanning. Production would queue FFmpeg jobs and
  serve via signed URLs/CDN.
- **Notifications** (enrolment, certificate issued, attempt locked) and
  trainer analytics exports are roadmap items.
- Certificate PDFs are browser print-to-PDF; a queued Dompdf render +
  email delivery would be the production path.
- This recreation omits framework boilerplate that `composer create-project`
  generates (full `config/*`, Vite setup); `composer install` plus the
  stock Laravel 12 skeleton conventions in `bootstrap/app.php` cover it.
  If `artisan` complains about missing config files in your environment,
  copy the defaults from a fresh Laravel 12 app — no application code
  depends on customised config beyond `config/etraining.php`.

## License

MIT. Fictional demo data only; no proprietary material.

---

<div align="center">

Part of the **Soham Dhuri** portfolio · [Software Engineering Portfolio](../) · [LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b)

</div>
