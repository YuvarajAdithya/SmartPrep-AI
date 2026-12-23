# SmartPrep AI · Stage 10 learning intelligence

[Open learning insights](http://127.0.0.1:8086/#insights) to opt in to evidence-based skill estimates, review practice patterns and choose a mentor teaching style.

Start the local stack from this project directory on Windows.

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

Use Docker with Linux containers or the dedicated SmartPrep WSL distribution. On Linux, run the environment generator and `docker compose up --build -d --wait`. The web and API ports are 8086 and 5006. Stage 10 has separate local volumes. Stop any previous stack using these ports first.

The optional Ollama profile provides generated mentor feedback. [Mentor setup](docs/STAGE9.md) explains model installation. [Judge setup](infra/judge/README.md) describes the separate execution environment.

- [Stage 10 implementation and verification](docs/STAGE10.md)
- [Stage history](CHANGELOG.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
