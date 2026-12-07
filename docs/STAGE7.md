# Stage 7 coding workspace

Stage 7 builds on the published Stage 6 commit. Open the workspace from the student desk or at http://127.0.0.1:8085/#workspace. Fresh review databases need a student account.

Choose an original exercise and Python, C++ or Java. Each exercise has starter code, two sample cases, expected output and an explanation. The sample panel supports tracing by hand. The API stores source text and never invokes a compiler or interpreter. Execution and judging are Stage 8 work.

The [Monaco editor](https://github.com/microsoft/monaco-editor) is bundled locally and lazy-loaded when the workspace opens. It provides language highlighting, keyword suggestions, undo, and indentation controls. Ctrl+Space requests suggestions. Ctrl+S or Cmd+S saves the draft, and Monaco's Ctrl+M shortcut changes how Tab navigation works. A plain text mode supports browsers or input devices where Monaco is unsuitable. Indent and outdent act on a selection. Syntax-aware whole-file formatting and a language server are outside this implementation.

Drafts save after a short pause in typing. The app limits each draft to 8 KiB and uses revision checks so a stale tab cannot overwrite a newer draft silently. If there is a conflict, students can inspect the newer code and choose which version to keep. Unsaved text can recover from same-tab session storage after reload. If browser storage is blocked, recovery depends on the last successful save. Saving twice with the same text does not increment the revision.

MySQL keys drafts by student, exercise and language. Account export includes saved drafts. Learning reset and account deletion remove them. Sign-out, reset and deletion clear this tab's recovery copies. Stage 7 has its own cookie name and development database. There is no third-party editor network dependency.

The production browser policy allows inline styling for Monaco. Scripts, workers and API requests stay on the application origin. Monaco 0.58.0 uses an explicit DOMPurify 3.5.1 override to stay above the affected dependency range. [Publisher advisory](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j).

## Local checks · 8 December 2026

- The production build and npm audit passed. The build reports a size warning for the lazy Monaco chunk. The initial student page does not load the editor chunk.
- The backend suite passed 78 tests with 95.06% statement coverage. Three infrastructure-only cases were skipped in that run.
- All seven Docker infrastructure check groups passed. The three skipped tests passed against MySQL and Redis. Migration rollback and upgrade, schema drift, Celery, persistence, database backup and restore, readiness, and restricted database privileges were verified.
- The frontend suite passed six unit tests. All 13 Chromium tests passed against the Docker stack. The workspace test exercised Monaco typing, indentation, autosave, a failed save and reload, version conflict recovery, starter isolation by language, and the sample picker. The first browser run failed on the sample picker locator. The corrected test passed in isolation and in the full suite.
- Repository checks passed for Ruff, OpenAPI, Compose, CI definitions and the DSA release digest.

The previous baseline is [Stage 6](https://github.com/YuvarajAdithya/SmartPrep-AI/tree/stage-6). The completion summary is in [CHANGELOG.md](../CHANGELOG.md).
