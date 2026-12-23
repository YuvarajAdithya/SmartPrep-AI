# SmartPrep AI stage history

## Stage 11 · AI Practice Mode

- Added locally generated, validated original practice scenarios for adjacent comparisons and repeated values.
- Added structured Ollama drafts, independent oracle checks, common-mistake checks and verified fallbacks.
- Connected practice submissions to the existing judge contracts and linked results to consented learning evidence.
- Added the practice editor, history, reference reveal, account export and reset support.
- Updated the production browser check to verify the generation response and allow for local model latency.

[Stage 11 details and verification](docs/STAGE11.md)

## Stage 10 · Student Learning Intelligence Engine

- Added opt-in learning profiles that reconcile baseline, lesson, external practice and full judge evidence.
- Added versioned skill estimates, recurring error observations, hint-use summaries and evidence-based next steps.
- Added student-selected teaching styles for the local mentor and a learning insights page.
- Added a database migration, API contracts and tests for consent, reconciliation and student isolation.

[Stage 10 details and verification](docs/STAGE10.md)

## Stage 9 · Local AI coding mentor

- Added workspace actions for explanations, likely issues, comparisons, complexity and three levels of hints using local Ollama.
- Added deterministic public sample traces, source inspection and a complexity estimate for a common Python pattern.
- Added a bounded inference request, busy and unavailable states, and a local benchmark with an opt-in live API test.
- Evaluated the small Qwen coder model on eight prompts. Some generated explanations and hints were inaccurate, so students can use the deterministic checks and judge results alongside suggestions.

[Stage 9 details and verification](docs/STAGE9.md)

## Stage 8 · Local code execution and judging

- Connected the coding workspace to sample runs, full judging, cancellation and private submission history for Python, C++ and Java.
- Added a durable MySQL queue with idempotent submissions, expiring worker leases, bounded retries and account export support.
- Added an offline KVM guest with gVisor, digest-pinned language images, versioned private cases, scoped credentials and a single private link to the app host.
- Verified 30 cases across six full exercise and language combinations. The local suite also tested sample runs, verdict classification, time and output limits, account controls and database recovery.

[Stage 8 details and verification](docs/STAGE8.md)

## Stage 7 · Coding workspace

- Added Monaco editing for Python, C++ and Java, with language highlighting, keyword suggestions, indent and outdent, and keyboard shortcuts.
- Added two original exercises with language-specific starters, read-only sample cases, expected outputs and explanations.
- Added private MySQL drafts with autosave, revision conflicts, a plain text editor, and same-tab recovery after a failed save.
- Included saved drafts in account export and removal, and kept execution and judging in Stage 8.
- Verified the production build, 78 backend tests, six frontend tests, 13 browser tests and seven Docker infrastructure check groups. The frontend dependency audit reported zero known findings.

[Stage 7 details and verification](docs/STAGE7.md)

## Earlier stages

- [Stage 6](docs/STAGE6.md) added the verified DSA catalog and external practice records.
- [Stage 5](docs/STAGE5.md) added the Python, C++ and Java fundamentals tracks.
- [Stage 4](docs/STAGE4.md) added onboarding and the baseline assessment.
- [Stage 3](docs/STAGE3.md) added accounts, sessions, recovery and privacy settings.
- [Stage 2](docs/STAGE2.md) added the frontend design system and workspaces.
- [Stage 1](docs/VERIFICATION.md) established the local architecture and infrastructure.
