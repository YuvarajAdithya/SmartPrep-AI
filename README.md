# SmartPrep AI · Stage 5 review

[Open programming fundamentals](http://127.0.0.1:8083/#fundamentals). Sign in as a student and choose the Python, C++ or Java track. Each track has six lessons with a worked example, a practice exercise with a hint and solution, and a two-question quiz. Completing a quiz unlocks the next lesson.

On Windows, start the Stage 5 review stack from the project directory:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

Use Docker with Linux containers or the SmartPrep WSL distribution. On Linux, generate the environment file and run `docker compose up --build -d --wait`. Stage 5 uses web port 8083 and API port 5003, with separate MySQL and Redis volumes. Create a student account in the Stage 5 stack when starting with fresh volumes. Keep the generated `.env` private.

- [Stage 5 review and verification](docs/STAGE5.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Verified DSA and adaptive learning design](docs/LEARNING_AND_CONTENT.md)
- [Stage 4 onboarding review](docs/STAGE4.md)
