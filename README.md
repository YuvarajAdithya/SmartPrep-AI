# SmartPrep AI · Stage 7 coding workspace

[Open the local coding workspace](http://127.0.0.1:8085/#workspace). Sign in as a student and choose Python, C++ or Java. Write in Monaco or the plain text editor and compare your reasoning with the supplied sample cases. Drafts save automatically to the student account.

Start the Stage 7 stack from this project directory on Windows:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

Use Docker with Linux containers or the dedicated SmartPrep WSL distribution. On Linux, run the environment generator and `docker compose up --build -d --wait`. This stage uses web port 8085, API port 5005 and separate local volumes. The workspace stores source text. Code execution and judging belong to Stage 8.

- [Stage 7 workspace review](docs/STAGE7.md)
- [What changed in each stage](CHANGELOG.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Stage 6 verified DSA](docs/STAGE6.md)
