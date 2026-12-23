# SmartPrep AI · Stage 11 AI Practice Mode

[Open AI practice](http://127.0.0.1:8086/#practice) to generate a validated original scenario, edit a solution and submit it to the local judge.

Start the local stack from this project directory on Windows.

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

Use Docker with Linux containers or the dedicated SmartPrep WSL distribution. On Linux, run the environment generator and `docker compose up --build -d --wait`. The web and API ports are 8086 and 5006. Stop any previous stack using those ports first.

The optional Ollama profile provides generated drafts. Verified original fallbacks remain available when the model is unavailable or a draft fails validation. [Mentor setup](docs/STAGE9.md) explains model installation. [Judge setup](infra/judge/README.md) describes the separate execution environment required for submissions.

- [Stage 11 implementation and verification](docs/STAGE11.md)
- [Stage history](CHANGELOG.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
