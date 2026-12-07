# Stage 1 security review — 3 December 2026

All five final runtime image scans completed with Trivy 0.76.2 and the advisory database refreshed on 3 December in Asia/Calcutta (2 December UTC). No findings are suppressed. The local Stage 1 gate requires zero Critical/High records and zero records with available fixes at any severity; it passed. This is a dated vulnerability inventory, not a penetration-test certification.

API, web, MySQL and Redis have zero reported vulnerability records. The optional Ollama image has **35 Medium and 5 Low records**, all in Ubuntu base packages with no vendor fix listed. These remain open maintenance risks; absence of a fix is not absence of exposure. See [every residual record](evidence/README.md), including installed versions and vendor/advisory links, and the complete raw image reports.

## Remediation and maintenance

- API/worker/migration use patched Python 3.13 Alpine, non-root execution, a read-only root, dropped capabilities and no runtime pip installer. Test dependencies live in a separate build target.
- MySQL removes unused mysql-shell and gosu, patches SQLite libraries, and starts directly as UID 999 with all capabilities dropped. Initialization from an empty disposable volume and the real migration/recovery flow were checked.
- Redis patches Alpine packages and runs as UID 999 with all capabilities dropped. Persistence and queue roundtrips were checked.
- Web removes unused nginx modules, installs nginx >=1.30.8-r0 and updates Alpine packages. The minimum permits newer security releases after old package versions leave the repository.
- Ollama is a project-maintained CPU-only Linux amd64 build, version `0.40.18-smartprep1`. Official v0.40.18 source and Go 1.26.11 downloads are SHA-256 verified; x/net v0.62.0 and x/crypto v0.59.0 security fixes are backported. CPU libraries and notices come from the pinned upstream image; GPU payloads are excluded. The module manifest/checksums and licenses remain in the final image. See [patch notice](../infra/ollama/PATCH-NOTICE) and [build recipe](../infra/ollama/Dockerfile). This is not an unmodified upstream release.

All runtime base manifests are pinned. OS security packages use vendor repositories rather than a frozen package snapshot; builds can change as security updates arrive. Raw scans inventory installed packages. Refresh packages and the advisory database, then repeat runtime checks and `python3 scripts/audit_images.py --trivy /path/to/trivy` after rebuilding. A complete scan with a blocking finding exits 2; scan/tool errors fail the command. Do not treat cached reports as a new scan.

## Open risk ownership and exposure

Project maintenance owns all 40 residual Ubuntu records. Recheck on every image update and before Stage 9 mentor exposure or Stage 15 release; adopt vendor fixes when available. No claim is made that these records are false positives or unreachable. Ollama has no published host port, uses a read-only root and bounded writable storage, drops capabilities, disables cloud features and has CPU/memory/process limits. It still runs as container root and its download network allows outbound access; these are limits of this local development configuration, not complete isolation.

The app exposes only loopback ports. Student code execution remains disabled, and public hosting is outside Stage 1. Shared-host Redis authentication, separated database migration privileges, full authentication issuance, hostile-code sandbox evaluation and public deployment hardening remain in their documented later stages. Compiler/build-only images have not received full vulnerability scans. No paid service or public deployment is required to use this foundation.
