# Stage 5 programming fundamentals

Open the curriculum from the student workspace, a completed baseline, or http://127.0.0.1:8083/#fundamentals. The saved onboarding language is the initial selection. Students can switch among Python, C++ and Java at any point. Each track follows the same six concepts with runnable code specific to its language.

1. Values, variables and output
2. Conditions and branches
3. Loops and running totals
4. Functions and return values
5. Lists, vectors and arrays
6. Strings and character counts

Each lesson contains an explanation, a runnable example with expected output, and a practice prompt with a hint and worked solution. Students work through practice independently. Submitting the two quiz answers runs server-side scoring and returns explanations. Both answers must be correct to unlock the next lesson. A later quiz attempt can improve the saved best score and cannot revoke an earlier completion.

Progress is scoped to the authenticated student, language, lesson and course version. MySQL stores best score and the first completion timestamp. There is no global student ranking. Account export includes course progress, and learning reset and account deletion remove it. The course uses original material and requires neither the DSA catalog nor a model download.

The API keeps quiz keys on the server until scoring. Students may revisit completed lessons and retry quizzes for practice. The runnable examples were checked as maintainer-authored fixtures. Student code submission and judging arrive in Stages 7 and 8.

The Stage 5 review stack uses separate local volumes and session cookies. Its additive migration adds one progress table. Earlier stage review reports retain their original results and ports.

## Local verification · 4 December 2026

| Check | Result |
| --- | --- |
| Backend | 70 passed, 3 infrastructure cases skipped in the unit run and passed separately. 95.12% statement coverage. |
| Frontend | TypeScript and Vite production build passed. All 6 unit tests passed. |
| Chromium | 11 passed against nginx, Flask, MySQL and Redis. The mobile lesson walkthrough checked hint and solution reveal, a failing quiz, a passing retry, unlock, persistence, separate language progress, reset and automated accessibility. |
| Authored programs | 36/36 expected outputs matched. Python, C++ and Java each passed six examples and six worked solutions. |
| Infrastructure | All 7 check groups passed, including real MySQL and Redis tests, migration roundtrip, Celery, persistence, backup restore, readiness and application privileges. |
| Static validation | Ruff lint and formatting, OpenAPI, Compose, CI definitions and catalog checks passed. |

The example verifier can be rerun with `python3 scripts/check_curriculum_examples.py` using Docker and the three pinned runtime images listed by the trusted fixture tool. The earlier web rebuild hit a WSL connection timeout. Retrying succeeded, and browser verification ran against the final image. GitHub Actions and manual screen-reader testing were outside this local run.

[Backend tests](evidence/README.md) · [Browser tests](evidence/README.md) · [Example runs](evidence/README.md) · [Infrastructure](evidence/README.md)
