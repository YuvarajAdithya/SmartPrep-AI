# SmartPrep AI · Stage 4 review

[Open student onboarding](http://127.0.0.1:8082/#onboarding). Sign in as a student, choose Python, C++ or Java, and set a learning goal. The baseline includes six questions with code to trace or complete. After submission, you can review the result and see a next practice suggestion.

On Windows, start the review stack from this project directory:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

The wrapper uses Docker with Linux containers or the dedicated SmartPrep WSL distribution. On Linux, generate the environment file and run `docker compose up --build -d --wait`. This Stage 4 stack uses web port 8082 and API port 5002, with separate MySQL and Redis volumes. A fresh student account is needed for this separate review stack. Keep the generated `.env` private.

- [Stage 4 review and verification](docs/STAGE4.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Verified DSA and adaptive learning design](docs/LEARNING_AND_CONTENT.md)
- [Stage 3 account review](docs/STAGE3.md)
