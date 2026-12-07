# SmartPrep AI — Stage 2 frontend review

Open the [student learning desk](http://127.0.0.1:5174/#student) or the [admin overview](http://127.0.0.1:5174/#admin) on the review machine. Use the theme selector to follow the system setting or save a light or dark preference in this browser. Both views show the real API, database and queue status. The admin layout exposes public health information only. Account and role enforcement belong to Stage 3.

To restart the Stage 2 preview, keep the existing local API running on port 5000. From the Stage 2 frontend directory run `npm ci`, `npm run build` and `npm run preview -- --port 5174 --strictPort`. Vite proxies same-origin API requests to the local service. The reviewed Stage 1 stack continues to own port 8080 and its data volumes. The Compose files below describe that foundation and use its project name.

The [Stage 2 review](docs/STAGE2.md) covers routes, components and verification. Historical Stage 1 results below describe the baseline.

## Stage 1 foundation

A ₹0 paid-service, local-first foundation for an adaptive coding tutor, verified DSA practice, and interview preparation. **Stage 1 implementation and local technical acceptance are complete; user approval is pending.** See the dated verification report for exact results and the disclosed vendor-unfixed Medium/Low advisories. No Git commit, push, merge, deployment, or GitHub workflow run is authorized or performed.

The previous ZIP could not be retrieved. This is a newly constructed replacement based on the recovered conversation, not a verified patch to that archive. See [provenance](docs/PROVENANCE.md) and the exact [verification report](docs/VERIFICATION.md).

## Included

- React / TypeScript / Vite shell with real Flask service status, mobile layout, keyboard access, and the agreed 15-stage roadmap.
- Modular Flask application factory, versioned API, safe error envelopes, dependency readiness, and fail-closed session / role / CSRF middleware. Account creation is Stage 3.
- SQLAlchemy models and an immutable Alembic migration for nine foundation tables. MySQL is the application database; SQLite is used only in isolated unit tests.
- Redis / Celery maintenance worker, explicit task time limits and JSON serialization.
- Local-only Ollama provider adapter; disabled judge interface; trusted three-language container feasibility probe. No student code execution is enabled.
- Compose, dependency locks, tests, CI definitions, API contract, architecture, security, and scope documents.

## Run the shell without Docker

Use Python 3.13 and Node 24 (tested locally). From this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
.\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:5000 --call smartprep:create_app
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The API can run without the database; its readiness and the UI will honestly show unavailable dependencies. There is no fake login or substitute production database. Do not point this stage at an existing valuable database.

On Linux/macOS, use `.venv/bin/python` and `.venv/bin/waitress-serve` instead of Windows paths. `DATABASE_URL` and `REDIS_URL` must be explicitly configured to use locally installed services. Native commands do not auto-load `.env`; Compose reads the root `.env` for interpolation.

## Full local stack

Requires a working Linux-container Docker engine and Compose v2, sufficient disk for images, and available host ports 8080 / 5000. Windows needs a working virtualization/WSL2 setup. Do not buy hosting, model APIs, or subscriptions for this project.

On this Windows machine, Docker Engine runs in the dedicated `SmartPrep` WSL distribution. From the project folder:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
.\scripts\stack.ps1 -Action status
```

The environment generator refuses to overwrite an existing `.env`. It creates different random database passwords; keep that file private. The wrapper uses native Docker when available, otherwise the dedicated WSL engine. On another Linux Docker host, use `docker compose up --build -d --wait` after generating `.env`.

Open http://127.0.0.1:8080. MySQL and Redis have no published host ports. Migration completion gates API / worker startup; healthy API gates web startup. `docker compose down` preserves named volumes. **Do not use `down -v` unless intentionally deleting all local database and queue data.**

The Redis instance is unauthenticated on an internal, unpublished development network. All attached containers are trusted; this is not a shared-host or production security configuration. MySQL schema migration uses the application account in Stage 1; split migration and restricted application privileges in Stage 3.

## Optional local AI and judge feasibility

The tested small CPU model is `qwen2.5-coder:0.5b`; it establishes local inference feasibility, not mentor teaching quality. The environment generator selects it. Model files are not bundled in this source ZIP. To start the AI service on this machine:

```powershell
.\scripts\stack.ps1 -Action start -AI
```

With Docker available in your terminal, download the model once using `docker compose exec ollama ollama pull qwen2.5-coder:0.5b`. See [runtime setup](docs/RUNTIME.md) for WSL commands and the actual benchmark. Cloud features are explicitly disabled; there is no paid-provider fallback. The model unloads after idle time to release RAM.

`python scripts/judge_feasibility.py --pull` runs only three bundled trusted examples. `python scripts/sandbox_preflight.py` checks seven isolation controls. Run these in the Linux Docker environment. Student submissions remain disabled; these checks do not establish a secure public judge.

## Checks

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest --cov=smartprep --cov-report=term-missing
..\.venv\Scripts\ruff.exe check .
..\.venv\Scripts\ruff.exe format --check .
cd ..\frontend
npm ci
npm test
npm run build
npx playwright install chromium
# Start the API on 127.0.0.1:5000 in another terminal first.
npm run test:e2e
```

Run `python scripts/check_repository.py` from the repository root for static configuration and security-boundary checks. Real MySQL/Redis integration requires `RUN_INTEGRATION=1`, `DATABASE_URL` pointing to a disposable MySQL database, and `REDIS_URL`. A passing SQLite test is never reported as a passing MySQL runtime test.

Dependencies are locked in `frontend/package-lock.json`, `backend/requirements.lock` (runtime), and `backend/requirements-dev.lock` (checks). Container images are pinned to registry-verified manifest digests, including trusted judge probes. Core images were pulled, built, run and scanned; dated scan findings are disclosed in the verification report. See `docs/evidence/image-manifests.json`.

## Review map

- [15-stage scope and acceptance gates](docs/ROADMAP.md)
- [Architecture and data relationships](docs/ARCHITECTURE.md)
- [Authentication and execution security](docs/SECURITY.md)
- [Verified catalog and adaptive learning](docs/LEARNING_AND_CONTENT.md)
- [API contract](docs/openapi.yaml)
- [Runtime setup and checks](docs/RUNTIME.md)
- [Actual verification results](docs/VERIFICATION.md)

Implementation references: [Flask application factories](https://flask.palletsprojects.com/en/stable/patterns/appfactories/), [Vite setup](https://vite.dev/guide/), [Compose startup conditions](https://docs.docker.com/compose/how-tos/startup-order/), [Ollama API](https://docs.ollama.com/api). Source links are references, not paid dependencies.
