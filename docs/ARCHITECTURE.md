# Architecture and decisions

## Runtime boundaries

```mermaid
flowchart LR
  Browser[React browser shell] --> Web[Vite dev proxy / nginx]
  Web --> API[Flask versioned API]
  API --> DB[(MySQL)]
  API --> Queue[(Redis)]
  Queue --> Worker[Celery maintenance worker]
  Broker[Host judge broker] -->|Authenticated loopback| API
  Broker -->|Private virtio channel| Judge[Offline KVM guest with gVisor]
  API --> AI[Local Ollama provider]
  DB -. evidence .-> Learning[Stage 10 learning engine]
```

Students reach the judge through authenticated workspace routes. The host broker claims jobs over a separate loopback interface. The API requires a recent runner heartbeat and returns aggregate verdicts. Browser access ends at the Flask API, and private cases stay in the offline judge guest.

## Repository responsibilities

| Location | Responsibility |
|---|---|
| `frontend/src` | Honest application shell, health contract, 15-stage view |
| `backend/smartprep` | Factory, API blueprints, persistence, session guard, queue wiring |
| `backend/smartprep/integrations` | Local model protocol and adapter |
| `backend/smartprep/mentor.py` | Public teaching context, sample traces and source observations |
| `backend/migrations` | Explicit versioned schema history; never import mutable ORM tables into old migrations |
| `scripts` | Operator-triggered checks, trusted feasibility probes, queue / AI smoke checks |
| `infra/judge`, `scripts/judge_runner` | Offline judge provisioning, host bridge and sandbox worker |
| `docs` | Scope, architecture, security, contracts, provenance and verification evidence |

Later stages add separate `curriculum`, `catalog`, `submissions`, `mentor`, `learning`, `practice`, `roadmaps`, `analytics`, `interviews`, `admin`, and `notifications` modules under the API/service layer. Domain logic must not accumulate in route handlers or the Celery task entry points.

## Initial schema and adaptive learning relationships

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

Schema constraints cover roles, source rights, modes, hosting, approval, submission states and verdicts, deduplication and bounded skill scores. Stage 8 adds durable judge job state linked to the existing submission record. Stage 10 owns evidence-based updates to the skill profile and consent-controlled adaptive recommendations.

Stage 10 reconciles student-owned evidence from existing records on refresh. Full judge results have a separate provenance from self-reported external progress and mentor hints. Versioned estimates and deterministic recommendations are stored or derived from this evidence. See [Stage 10](STAGE10.md) for the weighting and reset behavior.

Stage 11 adds student-owned, immutable practice scenarios. Structured local drafts are validated against reviewed references and independent oracles. Practice attempts reuse the existing versioned judge contracts and link to the originating scenario. See [Stage 11](STAGE11.md) for the supported families and validation limits.

## Decisions

1. **Modular Flask factory:** test instances receive explicit settings; extensions are initialized per application. No database creation or network calls occur on import.
2. **MySQL + Alembic:** MySQL is the target runtime. SQLite tests provide fast contract checks but do not establish MySQL behavior. CI contains a real MySQL job. MySQL DDL is not transactionally rolled back; apply migrations once, inspect failures, and restore a disposable test database when testing destructive rollbacks.
3. **Cookie sessions:** opaque server-stored sessions support revocation and privacy controls. No browser localStorage bearer tokens. See the auth decision in SECURITY.md.
4. **Async work:** MySQL owns durable submissions and judge jobs. Row locks protect claims, and expiring lease tokens protect results. Redis records worker presence and transports Celery maintenance tasks.
5. **Local inference only:** explicit Ollama origin allowlist, bounded request/output, transport timeout, no redirects/proxy inheritance/cloud fallback. Model choice is a measured hardware decision, not a hard dependency.
6. **Separate judge trust boundary:** The guest launches and removes a fresh gVisor container per case. A single virtio serial channel carries jobs and verdicts. The web and API containers have no Docker socket or guest control socket.
7. **Same-origin HTTP:** Vite/nginx proxy `/api`, avoiding permissive CORS. Internet-facing hosting is outside Stage 1. API readiness requires both a current migration and Redis; liveness does not.
8. **₹0 local-first:** no mandatory SaaS, paid inference, subscription, cloud deployment or mandatory GPU. Downloads, disk, RAM, electricity and existing network access still consume local resources. Offline operation is possible after tools, dependencies, images and a chosen model are downloaded.

## API conventions

Use `/api/v1`, JSON, snake_case fields, UTC timestamps, UUID identifiers, bounded input, and structured errors `{error:{code,message,request_id}}`. Preserve standard HTTP headers/status semantics. Do not return raw exceptions. Later lists use capped cursor pagination; mutations require authentication, CSRF and idempotency where retries are possible. Per-user limits and audit logs are required before resource-intensive endpoints open. Current API contract is in `openapi.yaml`.

## Local runtime topology

The non-internal frontend network permits Docker to publish loopback web/API ports. A separate internal data network connects API, MySQL, Redis, migration and maintenance workers. The web container has no direct database-network membership. Ollama joins the data and model-download networks, exposes no host port, disables cloud features, allows one loaded model/request at a time and uses CPU inference under a 2 GiB memory cap. The current small model is a feasibility baseline; Stage 9 still owns model evaluation and mentoring behavior.

The backend image has a separate checks target with test tools and a runtime target without pip's unused installer libraries. Migration rollback drops dependent tables in reverse order; dropping their indexes separately is invalid for MySQL FK-required indexes. Runtime acceptance creates randomized disposable schemas and removes only those schemas after testing, preserving the application database.
