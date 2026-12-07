# Architecture and decisions

## Runtime boundaries

```mermaid
flowchart LR
  Browser[React browser shell] --> Web[Vite dev proxy / nginx]
  Web --> API[Flask versioned API]
  API --> DB[(MySQL)]
  API --> Queue[(Redis)]
  Queue --> Worker[Celery maintenance worker]
  Worker -. stage 8 .-> Gateway[Judge gateway]
  Gateway -. separate trust boundary .-> Judge[Isolated execution host]
  Worker -. stage 9 .-> AI[Local Ollama provider]
  DB -. evidence .-> Learning[Stage 10 learning engine]
```

The Stage 1 worker handles only a maintenance ping. Submission endpoints, AI chat endpoints, generated practice, catalog publication, and account issuance are not exposed. The judge gateway fails closed. The browser receives no database credentials, model credentials, hidden tests, Docker privileges, or direct provider access.

## Repository responsibilities

| Location | Responsibility |
|---|---|
| `frontend/src` | Honest application shell, health contract, 15-stage view |
| `backend/smartprep` | Factory, API blueprints, persistence, session guard, queue wiring |
| `backend/smartprep/integrations` | Local AI protocol/adapter and disabled judge protocol |
| `backend/migrations` | Explicit versioned schema history; never import mutable ORM tables into old migrations |
| `scripts` | Operator-triggered checks, trusted feasibility probes, queue / AI smoke checks |
| `docs` | Scope, architecture, security, contracts, provenance and verification evidence |

Later stages add separate `curriculum`, `catalog`, `submissions`, `mentor`, `learning`, `practice`, `roadmaps`, `analytics`, `interviews`, `admin`, and `notifications` modules under the API/service layer. Domain logic must not accumulate in route handlers or the Celery task entry points.

## Foundation relationships

```mermaid
erDiagram
  users ||--o{ auth_sessions : owns
  users ||--o| learning_consents : chooses
  users ||--o{ skill_estimates : has
  users ||--o{ learning_events : generates
  users ||--o{ submissions : submits
  content_sources ||--o{ problems : attributes
  problems ||--o{ problem_versions : versions
  problem_versions ||--o{ submissions : fixes_context
  submissions o|--o{ learning_events : supplies_evidence
```

Nine initial tables are implemented, plus Alembic's revision table. IDs use UUID strings; time columns store UTC. Migrations are the schema authority. Source content type and rights status are separate. Problem mode (`verified` / `ai_practice`) and hosting (`internal` / `external`) are separate. Submissions bind an immutable problem version, user-scoped idempotency key, language, lifecycle state and optional verdict. Learning events have a deduplication key and explicit judge/student/AI provenance; consent defaults false.

Schema constraints cover roles, source types/rights, modes, hosting, version/approval states, language, submission lifecycle/verdict enums, deduplication, and bounded skill scores. No business API for these records exists yet. Publication permission checks, version immutability enforcement, external-progress evidence, state transitions, generated candidates, lesson prerequisites, outbox dispatch, audit history, account deletion workflow and skill evidence references belong to their owning feature stages. A table alone is not a completed feature.

## Decisions

1. **Modular Flask factory:** test instances receive explicit settings; extensions are initialized per application. No database creation or network calls occur on import.
2. **MySQL + Alembic:** MySQL is the target runtime. SQLite tests provide fast contract checks but do not establish MySQL behavior. CI contains a real MySQL job. MySQL DDL is not transactionally rolled back; apply migrations once, inspect failures, and restore a disposable test database when testing destructive rollbacks.
3. **Cookie sessions:** opaque server-stored sessions support revocation and privacy controls. No browser localStorage bearer tokens. See the auth decision in SECURITY.md.
4. **Async work:** Redis is a bounded queue/cache, not the system of record. MySQL owns durable submissions/events. Stage 8 uses a transactional outbox and idempotent consumers so a broker retry never becomes another student attempt.
5. **Local inference only:** explicit Ollama origin allowlist, bounded request/output, transport timeout, no redirects/proxy inheritance/cloud fallback. Model choice is a measured hardware decision, not a hard dependency.
6. **Separate judge trust boundary:** API and ordinary workers cannot execute student code. A future authenticated private gateway provisions per-run sandboxes on an isolated execution host; it never gives the web app a Docker socket.
7. **Same-origin HTTP:** Vite/nginx proxy `/api`, avoiding permissive CORS. Internet-facing hosting is outside Stage 1. API readiness requires both a current migration and Redis; liveness does not.
8. **₹0 local-first:** no mandatory SaaS, paid inference, subscription, cloud deployment or mandatory GPU. Downloads, disk, RAM, electricity and existing network access still consume local resources. Offline operation is possible after tools, dependencies, images and a chosen model are downloaded.

## API conventions

Use `/api/v1`, JSON, snake_case fields, UTC timestamps, UUID identifiers, bounded input, and structured errors `{error:{code,message,request_id}}`. Preserve standard HTTP headers/status semantics. Do not return raw exceptions. Later lists use capped cursor pagination; mutations require authentication, CSRF and idempotency where retries are possible. Per-user limits and audit logs are required before resource-intensive endpoints open. Current API contract is in `openapi.yaml`.

## Local runtime topology

The non-internal frontend network permits Docker to publish loopback web/API ports. A separate internal data network connects API, MySQL, Redis, migration and maintenance workers. The web container has no direct database-network membership. Ollama joins the data and model-download networks, exposes no host port, disables cloud features, allows one loaded model/request at a time and uses CPU inference under a 2 GiB memory cap. The current small model is a feasibility baseline; Stage 9 still owns model evaluation and mentoring behavior.

The backend image has a separate checks target with test tools and a runtime target without pip's unused installer libraries. Migration rollback drops dependent tables in reverse order; dropping their indexes separately is invalid for MySQL FK-required indexes. Runtime acceptance creates randomized disposable schemas and removes only those schemas after testing, preserving the application database.
