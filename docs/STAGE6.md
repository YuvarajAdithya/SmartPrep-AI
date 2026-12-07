# Stage 6 verified DSA curriculum

Open http://127.0.0.1:8084/#dsa from a student account. Filter by title, topic and pattern, difficulty or completion. The 12 original guides cover hash lookup, prefix sums, two pointers, fixed sliding windows, binary search, stacks, linked lists, interval merging, trees, graph components, heaps and dynamic programming. Each has a cue for when to use it, an invariant, a worked trace, typical complexity and a common mistake.

## What the sources were checked for

On 4 December 2026, the official problem pages showed the title, platform ID, difficulty and problem content without account sign-in. The review confirmed 12 LeetCode pages, with nine Easy and three Medium. The app includes only attribution, titles, difficulty and outbound links. It uses its own topic mapping and order. These links are a curated subset and carry no claim of membership or position in either publisher's plan.

The source references have different purposes. [Striver’s A2Z DSA Sheet](https://takeuforward.org/prep-hub/strivers-a2z-dsa-sheet) provides a publicly readable topic outline and also advertises optional paid features. [LeetCode 75](https://leetcode.com/studyplan/leetcode-75/) is a study plan. [CodeWithHarry’s DSA introduction](https://archive.codewithharry.com/videos/data-structures-and-algorithms-in-hindi-1/) and [Apna College’s linked-list lesson](https://www.youtube.com/watch?v=oAja8-Ulz6o) are tutorial references.

The separate LeetCode problem-list endpoint returned HTTP 403. Free access was assessed from the individual publicly readable pages. Authenticated submissions, editorial access and paid feature availability were outside this check. The local app can show the cached catalog and original guides offline. External problem pages require internet access.

## Review and versioning

The release file is [dsa-v1.json](../backend/smartprep/dsa_assets/dsa-v1.json). It includes source identity, review date, publisher, rights status, access evidence, difficulty and SmartPrep position. The app keeps this release as link-only metadata. There are no imported problem statements, examples, editorials, tests or solutions.

To prepare future content, put proposed records in a new candidate snapshot. Run `python scripts/review_dsa_catalog.py path/to/candidate.json` after installing the backend. This validates fields, allowed source URLs, unique IDs, pattern coverage references and entry ordering, then prints the candidate digest. A maintainer reviews the publisher pages and link rights before pinning a release digest and adding a migration. `python scripts/review_dsa_catalog.py` checks the pinned approved release. Draft or validated candidates have no publication path through the browser.

The DB seed stores approved immutable version IDs and row hashes. The API includes only rows whose approved version and linked metadata match the release. The v1 migration explicitly loads v1. Changes need a new release and new problem versions, so an update cannot silently redefine the items a student previously practiced. The full content operations UI belongs to Stage 14.

## External practice

Students can record Not started, Attempted or Self-reported complete. The database row belongs to the student and approved problem version. Repeating the same update is safe. The app keeps these records outside submissions and verdicts and checks session, origin and CSRF on writes. Account export includes the student's records. Reset and account deletion remove them.

## Local verification · 4 December 2026

| Check | Result |
| --- | --- |
| Source references and problems | Four publisher references and 12 public problem pages reviewed. The separate listing endpoint returned HTTP 403. |
| Release admission | Version dsa-v1 passed the candidate schema and pinned digest checks. Draft, changed and non-link-only rows were excluded by tests. |
| Backend | 76 passed. Three infrastructure cases skipped in the unit run and passed separately with MySQL and Redis. 94.76% statement coverage. |
| Frontend | Production build passed. All 6 unit tests passed. |
| Chromium | 12 passed against the local nginx and Flask stack. The DSA walkthrough covered filtering, pattern explanations, canonical links, saved status, export, reset, account deletion and an automated accessibility check. |
| Infrastructure | All 7 groups passed, including real integrations, migration and drift checks, Celery, persistence, backup restore, readiness and restricted DB privileges. |
| Static validation | Ruff, Compose, workflow, OpenAPI and catalog checks passed. |

The first backend run rejected an invalid fixture as intended, but a test expected different error wording. Its assertion was corrected and the full suite passed. The scope of the source review is public access to the selected pages. GitHub Actions, authenticated publisher submissions and manual screen-reader tests were outside the local verification run.

[Source evidence](evidence/README.md) · [Release receipt](evidence/README.md) · [Backend](evidence/README.md) · [Browser](evidence/README.md) · [Infrastructure](evidence/README.md)
