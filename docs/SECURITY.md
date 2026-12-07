# Security and auth architecture

## Stage 1 security posture

Local development only. API and web host ports bind to loopback. Database and Redis ports are not published. App containers run without capabilities or privilege escalation; API/worker filesystems are read-only with temporary storage. No application container mounts the Docker daemon. Secrets come from ignored local environment files. Error responses and logs do not serialize credentials, SQL statements, tokens or submitted code.

## Historical Stage 1 authentication decision

See [Stage 3 account security and operator workflows](STAGE3.md) for the implementation and current verification.

Use a 256-bit random opaque session token in an HttpOnly, SameSite=Lax, host-only cookie with path `/`. Store only a SHA-256 digest in MySQL, with user ID, CSRF digest, expiry and revocation. Use Secure cookies over HTTPS. If a development-only HTTP exception is introduced, it must be explicit, loopback-only and fail outside development; Stage 1 issues no cookies and has no insecure bypass.

The implemented guard rejects malformed, unknown, expired or revoked tokens and inactive users. It fetches the role from trusted storage rather than user input. Unsafe methods require a separate 256-bit CSRF token compared in constant time. Stage 3 must add token issuance/rotation, finite idle/absolute TTL, logout-all, periodic expiry cleanup, session fixation protection, Origin/Referer validation, and route-level ownership checks. An admin role does not waive CSRF.

Passwords use a reviewed adaptive hash (Argon2id preferred), per-password salts, bounded input and no plaintext storage. Rate-limit auth and expensive operations using Redis; throttle by account and network with safe failure behavior. Normalize emails before applying uniqueness. Public signup cannot set an admin role. Bootstrap the first admin only through an explicit local operator command with audit evidence.

GitHub OAuth requires a registered app, exact redirect allowlist, single-use expiring state, PKCE where supported, and verified provider identity. Never merge accounts solely on an unverified email. OAuth tokens stay server-side and minimal scopes are requested. OAuth is optional and requires internet; local email/password must remain usable without a paid service.

Recovery tokens are single-use, hashed, short-lived and revoke old sessions. Recovery responses avoid account enumeration. For local development, a free local mail sink or explicit local operator recovery can be designed in Stage 3; do not pretend mail was delivered or require a paid email provider. Profile/privacy controls include consent, export, correction, reset and deletion of learning information.

## Judge boundary

`DisabledJudge` always refuses work. No submission route or execution worker is enabled. `scripts/judge_feasibility.py` executes only fixed trusted examples, never student-provided code. It uses no network, a read-only root filesystem, an unprivileged UID, dropped capabilities, no-new-privileges, CPU/memory/process/file limits and temporary storage; a host-side wall timeout removes the container. It deliberately needs executable temporary storage for compiled C++.

Before enabling untrusted submissions in Stage 8:

- Verify Linux namespaces/cgroups, syscall filtering, AppArmor/SELinux or equivalent host controls, a patched kernel, and defense-in-depth sandbox technology appropriate to the threat model.
- Isolate the execution machine from application storage, private networks, cloud metadata and host secrets. No user-selected image, command, volume, network, compiler flags or runtime path.
- Pin runtime image digests and compiler versions; authenticate the gateway and accept a strict schema with immutable problem version and server-owned limits.
- Limit compile and run phases separately: wall/CPU time, RSS, processes, descriptors, writable disk, output bytes and input size. Drain output through a bounded sink so memory cannot grow with stdout.
- Test infinite loops, memory/process/output exhaustion, filesystem writes/reads, network attempts, symlink escapes, cancellation, stale results, concurrent cleanup and worker death. A successful hello-world probe proves none of these controls alone.
- Keep hidden tests and reference solutions out of browser/mentor context, protect custom checkers, and return deterministic verdicts. AI advice cannot overwrite a judged outcome.
- Use a durable outbox, bounded infrastructure-only retries and idempotent result ingestion. Failed infrastructure is not a student's wrong answer or extra attempt.

Containers alone are not asserted to make hostile code safe. Public or multi-user deployment is out of scope for this stage.

## AI safety and privacy boundary

Only the fixed local Ollama service names are accepted. No arbitrary student-supplied URL or redirect is followed. Prompt and generated-output limits are enforced and responses are treated as untrusted text. Stage 9 must restrict context to content the current user is entitled to see, redact secrets, exclude hidden tests, delimit prompt-injection content, sanitize rendered markdown, and forbid arbitrary tool/command execution.

Learning personalization is opt-in. Derived beliefs are revisable hypotheses with provenance, confidence, timestamp and model/algorithm version. Test verdicts are facts about a specific run, not intelligence measurements. No IQ, personality, mental-health or hidden surveillance inferences. Deletion/export must cover raw events, derived profiles, retained mentor context and queued jobs. Consent revocation must stop future analysis and offer profile reset.

## Supply chain and operational limits

Review lockfile changes and audit both runtime and development dependencies. Container digests are pinned to verified registry manifests; core runtime images have been pulled, run and vulnerability-scanned. See VERIFICATION.md, SECURITY_REVIEW.md and the raw audit evidence for residual findings; a completed scan is not a clean security result. CI uses read-only repository permissions and no deployment step. Do not add telemetry, third-party fonts, paid API keys, or remote code execution services as defaults. Backups, restore tests, retention policy and secret rotation are expanded in Stage 15 before a real release.

## Observed local isolation prerequisites

Docker Engine runs inside the dedicated SmartPrep WSL2 distribution with cgroup v2 and built-in seccomp. The controlled preflight verified non-root execution, no-new-privileges, read-only root storage, no daemon socket, network denial, memory OOM enforcement, host wall-time termination, process limits and bounded output. These tests do not prove escape resistance. AppArmor/SELinux enforcement and a complete hostile-code threat assessment are not claimed.

The web container joins only the frontend network; API joins frontend and internal data networks. MySQL, Redis, migration and maintenance workers use the internal data network without published ports. The optional Ollama container also has a download network, with `OLLAMA_NO_CLOUD=1`; network access for model downloads is not a network-level egress denial. Only loopback API/web ports are published.
