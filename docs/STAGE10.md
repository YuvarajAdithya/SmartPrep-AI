# Stage 10 · Student Learning Intelligence Engine

## Student experience

Open **Learning insights** from the student desk. Analysis starts off. Students can enable it, select a concise, guided or detailed mentor style, and turn analysis off at any time. The profile shows skill estimates, observations, full-judge error patterns, hint requests and suggested next steps. The mentor applies the selected teaching style to generated responses.

## Evidence and recommendations

The profile reconciles on opening the insights page or requesting a refresh. It uses the current baseline assessment, best lesson quiz scores, approved external practice statuses and completed full judge results. Sample runs and infrastructure failures are excluded. External progress is self-reported and never raises a skill score. Mentor hints are counted after successful responses while analysis is enabled. Source code and prompts are excluded from learning events.

The `evidence-v1` estimate combines baseline and lesson fractions at weight 1. The latest accepted or wrong-answer result per exercise and language carries weight 2. Compilation and runtime errors contribute to pattern counts without changing mastery. Scores range from 0 to 100 and are estimates based on available observations. Repeating the same exercise in one language does not increase the observation count.

Recommendations prioritize lower scores and link to the relevant fundamentals lesson. A locked lesson requires its earlier prerequisites. Repeated full-judge errors and multiple hint requests also suggest a review or an independent example. Hint counts alongside full attempts provide context for possible reliance on hints. They do not establish a diagnosis.

## Data controls

Disabling analysis removes derived events and estimates. Re-enabling can reconstruct evidence from retained learning records. Account export includes preferences, events and estimates. Resetting learning also records a cutoff so older judge submissions remain in submission history without returning to future skill estimates. Reset removes baseline, curriculum, external progress and drafts as before.

## Interfaces

The student API provides `GET /api/v1/learning`, `POST /api/v1/learning/refresh` and `PUT /api/v1/learning/preferences`. The profile response includes the CSRF token used for mutations. Migration `0009_learning_intelligence` adds the teaching preference and reset cutoff.

## Verification

- Backend functional suite passed 42 tests. The final learning and migration rerun passed 8 tests.
- Frontend unit tests passed 10 tests and the production build completed.
- Chromium passed 6 selected browser tests against the running Compose stack, including the real student insights flow.
- Compose built and started MySQL, Redis, migration, API, worker and web services successfully. The learning acceptance script passed against the live stack.
- OpenAPI validation and route inventory passed. Python formatting and lint checks passed for the changed files.
- The first browser run could not reach the stack after the Linux runtime stopped. The rerun held the runtime open and passed all 6 tests.
- The full CI suite, optional Ollama inference and the separate judge environment are outside the local Stage 10 verification. CI runs the repository-wide checks.
