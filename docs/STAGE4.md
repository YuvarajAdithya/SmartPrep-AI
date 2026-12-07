# Stage 4 onboarding and baseline assessment

Open the learning setup from the student workspace or at http://127.0.0.1:8082/#onboarding. A student account can save a language, learning goal and experience level. The server sends six original code-reading and code-completion questions in the selected language without the answer key. A student submits the selected choices for server scoring, reviews the rationale for each question, and can start a new attempt. No submitted code is executed. Independent program writing and automated judging belong to later stages.

The result reports correct answers and counts for values, control flow and sequence indexing. Each count represents two questions from the current baseline. Experience is self reported and does not affect scoring. The recommendation can use the lowest scoring skill only while personalization is enabled in Account. Otherwise, it comes from the selected goal. Recommendations explain the input they used and offer a short practice action. They do not declare mastery or generate judged submissions.

MySQL stores the current setup, attempt ID, question version and scored result per student. Saving a different goal keeps the result. Changing language or explicitly starting a new attempt clears the previous result. Duplicate submissions with the same answers return the same result. Stale attempt IDs and attempts to replace submitted answers return a conflict. Unsubmitted answers stay in the open form until submission or navigation. Export includes setup and the saved result. Reset clears both and turns off personalization. Account deletion removes this data through the ownership foreign key.

New endpoints reuse the Stage 3 session, origin and CSRF checks. Admin sessions cannot use student onboarding endpoints. Stages 3 and 4 use different cookie names, local ports and databases so both can run on one machine. The migration adds the onboarding table and preserves existing accounts in an upgraded database. The review stack starts with a separate empty database.

## Local verification · 4 December 2026

| Check | Result |
| --- | --- |
| Python tests | 65 passed, 3 infrastructure cases skipped here and passed with real MySQL and Redis. 94.37% statement coverage. |
| Frontend | Production build passed. All 6 unit tests passed. |
| Browser | 10 passed through nginx, Flask, MySQL and Redis. The mobile C++ baseline flow covered sign-in, consent, setup, scoring, persistence, export, reset, account deletion and an automated axe check. |
| Infrastructure | All 7 groups passed. Real database and Redis tests, migrations and schema drift, Celery, restart persistence, backup restore, readiness and restricted MySQL privileges were checked. |
| Account regression | Real operator recovery, admin access, revocation, deletion and rate limiting passed. |
| Static and UI checks | Ruff, OpenAPI, Compose and catalog assertions passed. Chromium and automated accessibility checks ran locally. |

Native tests exercised all three language variants and migration of an existing Stage 3 account. GitHub Actions, live GitHub authorization and manual screen-reader tests were outside this local run. The review bundle excludes local credentials, generated dependencies and data volumes.

[Backend tests](evidence/README.md) · [Browser tests](evidence/README.md) · [Infrastructure](evidence/README.md) · [Account checks](evidence/README.md)
