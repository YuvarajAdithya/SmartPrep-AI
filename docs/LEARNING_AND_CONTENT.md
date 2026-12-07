# Verified content and adaptive learning

## Source catalog

Preserve the distinction between a question sheet, a platform study plan, and educational tutorials. `catalog/sources.json` records the four recovered source identities and official references. These are research metadata, not an imported problem bank or database seed. Source identity was checked against official pages on 23 November 2026; individual problem licensing, free accessibility, exact ordering, counts and correctness were not verified.

Some source sites include paid offerings. No such offering is required or purchased. Stage 6 must filter for appropriate free resources and use external links unless explicit reuse permission or original ownership is documented. Never scrape/copy third-party statements, editorials, tests or solutions based only on popularity.

Every approved problem records source URL, author/attribution, topic, difficulty, sheet position, rights evidence, immutable version and review status. An authorized internally hosted problem gets a real harness and tests. An external link retains its original host; self-reported completion or permitted external evidence must be distinct from a locally judged accepted submission. The future `external_progress` records must not create `submissions` with invented verdicts.

Publication gate: draft → provenance/rights review → statement/reference/test verification → approved immutable version. AI-generated practice always retains its `ai_practice` identity and validation provenance. It must never appear as an established industry question.

## Programming fundamentals (Stage 5)

The Python, C++ and Java tracks use original, versioned lessons in the application. Course quiz progress is stored separately from baseline evidence and from later judge verdicts. The first-party curriculum has no dependency on the external DSA source catalog.

## Learning Intelligence Engine (Stage 10)

Flow: consent → attributable event → deduplicated evidence → skill estimate with uncertainty → explainable recommendation → new independent assessment → revised estimate.

Capture demonstrated concepts, observed errors, topic performance, hint level/dependency, independent versus assisted attempts, user-selected explanation preferences, goals and progress on new tasks. Voluntary student explanations may inform a hypothesis; no internal reasoning or psychological traits are assumed from source code. Preserve a fact/hypothesis boundary: `origin=judge`, `student`, or `ai` and separate algorithm/model versions.

Events must reference the immutable problem/submission context where relevant. Infrastructure retries reuse the same event identity; they do not count as additional learning failures. Skill changes require attributable evidence and confidence; forgetting/revision scheduling uses explicit rules with versioned parameters. Recommendations must expose why an activity was suggested, respect prerequisites and allow the student to choose a different path.

Stage 4 stores a student-owned, versioned baseline separately from learning events and inferred skill estimates. It shows counts from two original questions per skill. Students who opt in can get a practice suggestion for their lowest-scoring skill. Other suggestions come from the chosen goal. The adaptive event and evidence engine arrives in Stage 10.

## AI Practice Mode (Stage 11)

1. Select a learning objective using consented evidence and prerequisite readiness.
2. Ask the local model to draft an original statement, constraints, examples, reference solution and candidate tests.
3. Validate schema, constraints, example correctness, reference compilation/execution, edge/boundary cases, determinism, resource limits and checker behavior. Prefer independent reference/oracle checks and mutation testing to catch weak generated tests.
4. Reject or revise invalid candidates with bounded retries. Never equate model confidence with correctness.
5. Use an already approved original/authorized fallback if generation fails or validation cannot run. If no such fallback exists, report unavailability rather than fabricate success.
6. Present an explicit AI-generated label, target concept and reason for selection.
7. Judge student submissions deterministically and update evidence separately from mentoring commentary.

The judge must work before generated practice can be accepted. Source catalogs, student-facing AI practice and local AI mentoring remain separate product modes with a shared coding workspace.
