# Stage 8 · Local code execution and judging

Students can run public samples or submit for full judging from the coding workspace. Both original exercises support Python, C++ and Java. The workspace shows private run history, aggregate case counts, failure reasons and cancellation controls. A sample run cannot earn an accepted full submission. The verified DSA catalog continues to link to its sources.

MySQL stores the source snapshot, immutable exercise version, private bundle digest and outcome. User-scoped idempotency keeps repeated requests from creating duplicate jobs. Workers claim jobs using expiring leases, and failed infrastructure attempts retry once. Cancelling a job invalidates its lease. Account export and deletion include judge records.

## Isolation boundary

An offline Ubuntu KVM guest runs gVisor, launches a fresh container per case and checks integer answers outside the container. Each container uses a digest-pinned image, a non-root user, a read-only root, bounded resources and independent compile and run deadlines. Cases receive only their own input on stdin. The browser receives aggregate verdicts without hidden inputs, expected outputs or raw process output. The bundled `runc` probe accepts only the fixed maintainer programs.

The app host broker uses an authenticated loopback API and one private virtio channel. The guest boots without a network interface, host directories or app credentials. The app requires a fresh runner heartbeat and keeps existing history visible during an outage. [Provisioning and operations](../infra/judge/README.md)

## Verification · 8 December 2026

- The backend suite passed 82 tests at 95.19% statement coverage. The three infrastructure tests skipped in that run all passed against MySQL and Redis through Compose.
- The production frontend built successfully. Six frontend unit tests and four Linux judge unit tests passed. The repository, OpenAPI and DSA release checks passed. Both dependency audits reported zero known findings.
- All seven Compose check groups passed, including migration roundtrip, Celery, restart persistence, backup/restore and database privileges. Fresh MySQL initialization, account recovery and Redis rate limiting also passed.
- The offline KVM/gVisor judge accepted all six full exercise and language combinations. These covered 30 cases through the real submission API. A further sample run passed both public cases. The same check confirmed wrong answer, compilation failure, runtime failure, time limit and output limit verdicts, plus idempotency, history, export and blocked broker routes at the web proxy.
- All 14 Playwright tests passed against the production containers with the offline judge enabled, including a real student sample run, accepted submission and cancellation.

The local acceptance target is a single-user development machine. Hosted multi-tenant operation, external isolation assessment and independent load testing are outside this delivery.
