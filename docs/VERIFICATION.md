# Stage 1 verification — 3 December 2026

**Stage 1 implementation and local technical acceptance are complete. User review/approval is pending.** The app is available at http://127.0.0.1:8080. No unresolved Docker/runtime blocker remains on this machine. No commit, push, merge, deployment or GitHub workflow run was performed. The original starter ZIP was unavailable; this is a reconstructed replacement based on the recovered conversation, not an inspected revision of that archive.

Final functional and security checks were refreshed on 3 December, Asia/Calcutta (some raw logs show 2 December UTC). Windows idle availability was checked on 2 December and retains its original date. Historical failures are retained separately, not counted as current failures.

## Source and browser checks

| Check | Final result |
|---|---|
| Backend unit/contract suite in the Alpine checks image | **52 passed, 3 skipped, 0 failed**; **99.67%** coverage |
| Separate real MySQL/Redis integration suite | **3 passed**, 52 deselected, 0 failed |
| Frontend unit suite | **5 passed**, 0 failed |
| TypeScript/Vite production build | **PASS** |
| Production Chromium browser suite | **2 passed**, 0 failed, desktop/mobile against nginx → Flask → real MySQL/Redis |
| Ruff lint/format | **PASS**, 29 Python files formatted |
| Repository boundaries, Compose config, CI YAML/action pins and OpenAPI validation | **PASS** |
| Runtime and development Python dependency audits | **0 known vulnerabilities** in each locked set |
| Frontend npm dependency audit | **0 known vulnerabilities** |
| Archive integrity, credential exclusion, empty Git history/remotes | **PASS** |

The three skipped backend cases require infrastructure and passed separately with real MySQL/Redis. Coverage is not security completeness. Browser checks cover readiness, navigation, mobile overflow and keyboard access, not full WCAG compliance. See [logs](evidence/README.md) and [machine-readable results](evidence/README.md).

## Docker and infrastructure checks

**6/6 acceptance groups passed:** three real integration tests; migration downgrade/upgrade/schema drift; Celery broker → worker → result; MySQL/Redis restart persistence; MySQL dump/restore into a disposable schema; and readiness after restart. Only generated test schemas/keys were removed. Application database/model volumes were preserved.

Hardened MySQL also initialized an empty disposable volume as UID 999, returned the expected SQL result and confirmed removal of unused tools: **PASS**. Docker Engine 29.10.0 / Compose v5.8.0 run in the dedicated SmartPrep WSL2 environment. Migration completion gates startup. Running image layers, including worker/migration sharing API layers, were checked against the complete scan reports.

Live endpoint checks: liveness **200**, readiness **200**, capabilities **200**, unauthenticated identity **401**. Expected 401 is a passing negative-auth check. The Windows helper preserved readiness for over 100 seconds without foreground WSL commands; it exits when this project's containers stop. No user apps were forcibly closed.

Evidence: [six acceptance groups](evidence/README.md), [empty-volume initialization](evidence/README.md), [HTTP](evidence/README.md), [running image verification](evidence/README.md), [runtime state](evidence/README.md), [Windows availability](evidence/README.md).

## Local AI check

Real generation through the application adapter passed with `qwen2.5-coder:0.5b` and CPU-only patched Ollama `0.40.18-smartprep1`. The [benchmark](evidence/README.md) records exact cold/warm timing, responses, loaded memory, context and GPU allocation. Warm output was 42; GPU allocation was zero, and the model was unloaded afterward. Loaded memory is not whole-system peak memory. Two prompts establish inference feasibility, not mentor teaching quality.

## Judge boundary checks

**3/3 trusted language probes passed:** Python, C++ and Java returned 42. **7/7 controlled isolation prerequisites passed:** non-root/no-new-privileges/seccomp, filesystem/socket boundary, network denial, memory OOM, host wall timeout, process cap and bounded 32 KiB output. Student execution remains disabled. These are not proof of sandbox escape resistance. See [languages](evidence/README.md) and [isolation](evidence/README.md).

## Runtime image security checks

Trivy 0.76.2 completed all five final image scans with a refreshed advisory database. No findings were suppressed. Counts are package/advisory records and may repeat a CVE across packages.

| Image | Critical | High | Medium | Low | Unknown | Available-fix records |
|---|---:|---:|---:|---:|---:|---:|
| API / identical worker and migration layers | 0 | 0 | 0 | 0 | 0 | 0 |
| Web | 0 | 0 | 0 | 0 | 0 | 0 |
| MySQL | 0 | 0 | 0 | 0 | 0 | 0 |
| Redis | 0 | 0 | 0 | 0 | 0 | 0 |
| Ollama | 0 | 0 | 35 | 5 | 0 | 0 |

**Security gate PASS:** zero Critical/High and zero available-fix records. The 40 vendor-unfixed Medium/Low Ubuntu records remain visible maintenance risks; this is not a zero-vulnerability claim. See [security review](SECURITY_REVIEW.md), [scan summary](evidence/README.md), [residual advisories](evidence/README.md) and the raw reports beside them. Residual records do not become approval for public deployment.

## Corrected failures

Real checks exposed and fixed Compose tmpfs parsing, loopback network publication, MySQL rollback index ordering, CHECK exception classification, executable C++ temporary storage and bounded-output cleanup. Windows startup quoting/idle shutdown were fixed. One earlier isolation probe timed out under simultaneous builds; the final probe passed without competing work. Final scans run sequentially to avoid shared-cache contention.

Earlier image findings were remediated with patched/minimized images. The former incomplete Ollama scan now completes against the CPU-only image. Fresh advisories caught stale web OS packages, which were updated and rescanned. Final image verification found older running containers; services were recreated from scanned images, their layers matched, and integration/browser checks were repeated. Historical reports retain their dates and do not supersede current evidence.

## Not run / limitations

| Check | Status and reason |
|---|---|
| Original ZIP byte inspection/diff | **NOT RUN:** archive unavailable; see PROVENANCE.md |
| GitHub Actions | **NOT RUN:** no approval; definitions and equivalent local checks are present |
| Git commit/push/merge/deploy | **NOT RUN:** explicitly withheld; zero commits and no remote |
| Complete compiler/build-only image scans | **NOT RUN:** final runtime images scanned; public judge disabled |
| Hostile-code escape/adversarial concurrency/AppArmor/SELinux certification | **NOT RUN:** Stage 8, beyond controlled prerequisite checks |
| Mentor evaluation, cancellation/concurrency, GPU benchmarking | **NOT RUN:** Stage 9; this image supports Linux amd64 CPU only |
| Full accessibility/load/penetration tests | **NOT RUN:** later application/release acceptance |

All 15 stages, verified/link-only DSA catalog boundaries and evidence-based adaptive learning architecture remain preserved. Registration/session issuance is Stage 3, public judging Stage 8, mentoring Stage 9 and learning intelligence Stage 10. Later stages remain planned. The ZIP excludes secrets, dependencies, generated builds, database/model volumes and Git metadata. Approval is required before any GitHub action.
