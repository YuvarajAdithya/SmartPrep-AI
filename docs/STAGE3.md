# Stage 3 account review

Use the [account workspace](http://127.0.0.1:8081/#account) to create a student account, sign in, edit a display name, opt into learning personalization, export account data, reset learning data or delete the account. Sign-out can revoke either the current session or all sessions. Account deletion cascades to owned sessions, submissions, consent, learning events and skill estimates. The reset keeps submission history and removes learning events and estimates, and it turns off personalization. The account uses an email as its local sign-in identifier. Local signup does not establish email ownership.

The migration adds nullable profile, provider, recovery and session expiry fields to the existing tables. The Stage 3 review stack uses separate ports and fresh data volumes. MySQL starts with a migration identity and a separate application identity limited to SELECT, INSERT, UPDATE and DELETE on the application schema. Earlier evidence describes the Stage 1 and Stage 2 packages.

## Administrator and recovery

Run these commands in the Linux Docker terminal from the project directory. On this machine, use the SmartPrep WSL distribution.

```sh
docker compose exec api flask --app smartprep promote-admin owner@example.test
docker compose exec api flask --app smartprep issue-recovery owner@example.test
docker compose exec api flask --app smartprep prune-sessions
```

Promotion applies to an existing account and revokes its sessions. The operator sees an audit entry with the account ID. Recovery generates a private one-use code that expires after 15 minutes. Give it to the verified account owner privately. Their password reset revokes their existing sessions. The account page accepts the code under **Use a recovery code**. This is an operator-assisted workflow and requires no email service. The maintenance worker prunes up to 1,000 stale sessions hourly.

Passwords use salted scrypt. Cookies are HttpOnly and SameSite=Lax, and carry random opaque tokens with a 30-minute inactivity window and 12-hour absolute limit. Only token hashes are stored. Account writes require an exact allowed Origin and authenticated writes also require CSRF proof. Redis limits sign-in attempts by client and email and account entry fails closed when the limiter is unavailable. The built-in HTTP exception is explicitly enabled for the loopback review URL only. Use unique test passwords for local accounts.

## Optional GitHub sign-in

Configure an OAuth App with callback `http://127.0.0.1:8081/api/v1/auth/github/callback`, put its ID and secret in the ignored `.env` as `SMARTPREP_GITHUB_ID` and `SMARTPREP_GITHUB_SECRET`, and restart the stack. The app uses the fixed callback, S256 PKCE, browser-bound one-use state, and a verified primary email for new accounts. Existing GitHub sign-in uses the stored provider ID. An existing password account with the same email must use its original sign-in. Provider access tokens are used only for identity verification and are not retained. The local workflow requires no GitHub account or paid service.

Provider responses were simulated in local tests. A live GitHub authorization requires an OAuth App registration and credentials. See [GitHub's OAuth documentation](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps).

## Local verification · 4 December 2026

| Check | Result |
| --- | --- |
| Backend tests and coverage | 58 passed, 3 integration cases skipped here and passed separately, 93.55% coverage |
| Frontend | Production build and all 6 unit tests passed |
| Browser through nginx, Flask, MySQL and Redis | 9 passed, including the complete account flow and automated axe checks |
| Infrastructure | 7 check groups passed, including 3 real database/Redis tests, migration rollback and drift check, Celery, persistence, restore, readiness and the restricted MySQL account |
| Fresh MySQL | Empty volume initialized successfully as UID 999 |
| Operator and security behavior | Real registration, admin promotion, recovery, revocation, deletion and Redis rate limiting passed |
| Session maintenance | The pruning task completed through Redis and Celery |
| Static validation and dependency inventory | Ruff, Compose, OpenAPI, workflow and catalog checks passed. npm reported zero known findings |

Live GitHub authorization, GitHub Actions and public hosting were outside the local verification run. The app runs locally on port 8081. This stage was prepared for review without creating commits or publishing.

[Backend](evidence/README.md) · [Browser](evidence/README.md) · [Account checks](evidence/README.md) · [Infrastructure](evidence/README.md)
