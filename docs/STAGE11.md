# Stage 11 · AI Practice Mode

## Student experience

Open **AI practice** from the student desk. Choose adjacent comparisons, repeated values or a suggested focus. Suggested focus uses Stage 10 skill estimates only when personalized analysis is enabled. Students can choose either focus directly.

The page shows the scenario, constraints, public examples, a language-specific starter and the submission history. Python, C++ and Java use the shared editor. A Python reference becomes available after an accepted full submission. The editor retains unsaved changes in the current tab while switching exercises or languages.

## Generation and validation

Ollama drafts a structured object for one of two original exercise families. The scenario comes from a small set of first-party contexts. Statements and function contracts are rendered from reviewed templates. The reference must match the reviewed Python implementation by syntax tree. Candidate test inputs and expected outputs are checked against both that implementation and an independent oracle. Validation requires empty and singleton cases and checks that the tests detect three common incorrect implementations.

Invalid drafts, an unavailable model or a busy inference slot select a validated original fallback. The interface identifies fallback exercises and gives the reason. No model-written code is executed by the API. The stored content includes a validation version and fingerprint.

These scenarios reuse the existing Stage 8 judge contracts for `warming-steps` and `first-repeat`. Full submissions use the existing versioned judge suite. The generated candidate tests are validated and used for public examples; they do not replace or extend the private judge suite. Free-form problems and new judge families require additional reviewed contracts.

## Data and interfaces

Practice records belong to the student. Judge submissions link back to the practice instance and remain separate from the original workspace history. Stage 10 attributes completed results to the practice instance and deduplicates skill evidence by family and language. Account export includes practice records and links. Resetting learning removes the student's practice records and their linked submissions.

The API provides `GET/POST /api/v1/practice`, `GET /api/v1/practice/{id}`, `POST /api/v1/practice/{id}/submit` and `GET /api/v1/practice/{id}/reference`. Migration `0010_ai_practice` adds the practice tables.

## Verification

- The selected backend regression suite passed 47 tests. The final practice, learning and migration rerun passed 15 tests.
- Frontend unit tests passed 11 tests and the production build completed.
- Chromium passed 7 selected tests against Compose. A final practice and shell rerun passed 3 tests.
- The final Compose build and startup passed. Practice and learning acceptance flows passed against the live stack. The MySQL schema matched the models, and 2 MySQL practice cleanup tests passed.
- The installed `qwen2.5-coder:0.5b` model produced validated drafts for both families. The opt-in end-to-end model test passed.
- Python lint and formatting, OpenAPI validation and route inventory passed.
- Initial free-form model responses failed JSON parsing. Structured output resolved this for the tested model. The export and OpenAPI checks also caught errors that were corrected.
- The separate isolated judge was not running during local verification. Queue linking and accepted-result handling were tested with simulated verdicts. The live judge path requires the Stage 8 environment.
- The first GitHub runtime run timed out on the practice page assertion. The browser test now checks the generation response and allows for model latency. The full local production browser suite passed 17 tests with 1 judge-dependent test skipped.
