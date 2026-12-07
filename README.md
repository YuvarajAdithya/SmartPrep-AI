# SmartPrep AI · Stage 3 review

[Open the local account workspace](http://127.0.0.1:8081/#account). Stage 3 adds student registration, password sign-in, administrator roles, account recovery, and profile and privacy settings. The login uses local MySQL and Redis. GitHub sign-in is optional.

## Start locally

From this project directory in Windows PowerShell:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

The wrapper uses Docker with Linux containers or the dedicated SmartPrep WSL distribution. Linux users can run `docker compose up --build -d --wait`. Open the web app on port 8081. The health API also binds to loopback port 5001. The Stage 3 Compose project has its own MySQL and Redis volumes and can coexist with the Stage 1 stack. The generated `.env` is private and excluded from the review bundle.

## Verify and review

- [Account flows, operator commands and verification](docs/STAGE3.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Verified DSA and learning design](docs/LEARNING_AND_CONTENT.md)
- [Stage 2 frontend review](docs/STAGE2.md)
- [Stage 1 history and evidence](docs/VERIFICATION.md)
