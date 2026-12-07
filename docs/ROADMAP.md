# Agreed 15-stage scope

This preserves the recovered roadmap. Stage 1 establishes boundaries; it does not silently implement or mark later product features complete. Each stage follows **build → test → fix → review → explicit user approval → authorized GitHub action**. There is no approval yet.

| Stage | Scope | Acceptance outcome |
|---|---|---|
| 1 | Architecture, requirements and repository setup | Reproducible foundation, documented boundaries, initial services and verified prerequisites |
| 2 | Frontend foundation and design system | React, TypeScript, Vite, Tailwind, reusable components, student/admin layouts, themes, accessibility and error handling |
| 3 | Backend foundation, database and authentication | Real registration/login, secure sessions, GitHub OAuth, roles, profile, recovery and privacy controls |
| 4 | Student onboarding and assessment | Language and goal selection, diagnostics, baseline coding assessment, initial skill profile and recommendations |
| 5 | Programming fundamentals and curriculum | Python/Java/C++ modules, examples, exercises, quizzes, prerequisites and progress |
| 6 | DSA curriculum, patterns and verified content | Curated sources/sheets, authorized content, attribution, immutable versions and approval workflows |
| 7 | Coding workspace | Monaco, starter code, syntax/autocomplete/formatting, autosave, recovery, shortcuts and test-case panels |
| 8 | Secure code execution and judging | Real Python/C++/Java runtimes, queues, limits, compilation, samples/hidden tests, custom checkers, cancellation/retries/history |
| 9 | Local AI coding mentor | Ollama, contextual explanation, debugging, progressive hints, dry runs, static analysis, comparisons, complexity and evaluation |
| 10 | Student Learning Intelligence Engine | Events, error patterns, evidence-based skills, hint dependency, profiles, teaching preferences and adaptive recommendations |
| 11 | AI Practice Mode | Targeted original exercises, reference solutions/tests, validation/rejection and verified fallbacks |
| 12 | Learning roadmaps, revision and engagement | Duolingo-style progression, prerequisites, mastery, revision, daily challenges, streaks, heatmaps, achievements and notifications |
| 13 | Analytics and interview preparation | Performance/topic analytics, solution comparison, timed interviews, curated tracks and reports |
| 14 | Complete administration and content operations | Users, lessons/problems, references, source review, generated question review, schedules, audits, flags and monitoring |
| 15 | System integration, testing and deployment | Integration/security/load/accessibility checks, backup/restore, API docs, monitoring, Compose/CI and a reproducible local release |

Checkpoints: A = Stages 1–6, working learning platform; B = 7–8, working coding platform; C = 9–12, intelligent learning platform; D = 13–15, complete local application.

## Stage 1 review gate

- [x] Requirements and module ownership documented.
- [x] Real React shell and Flask API; honest readiness failure without infrastructure.
- [x] MySQL-targeted models and initial Alembic migration; SQLite roundtrip and MySQL SQL compilation checks.
- [x] Session / role / CSRF boundary and auth design; no session issuance yet.
- [x] Queue, AI-provider and judge scaffolding; no unrestricted execution.
- [x] Dependency locks, local automated checks, CI definitions, and reviewable source archive.
- Original starter ZIP unavailable; reconcile if supplied later (provenance limitation).
- [x] Real Compose config/build/start/health and restart/persistence checks.
- [x] Real MySQL migration/rollback/upgrade and Redis/Celery queue roundtrip.
- [x] Trusted Python/C++/Java execution probe and isolation prerequisites on the actual host.
- [x] Real Ollama model performance and memory measurement.
- [x] Fresh-volume MySQL initialization and complete runtime image security gate.
- [ ] User review and explicit approval of the completed stage.

Stage 1 implementation and local technical acceptance are complete. All five runtime image scans completed with zero Critical/High or available-fix records. Vendor-unfixed Medium/Low records remain disclosed in SECURITY_REVIEW.md. **Final acceptance remains pending user review**. Later features remain planned; no automatic progression or push follows this deliverable.
