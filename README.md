# SmartPrep AI · Stage 9 local AI mentor

[Open the local coding workspace](http://127.0.0.1:8086/#workspace). Stage 9 adds local explanations, hints, dry runs, comparisons and source inspection alongside the Stage 8 judge.

Start the Stage 9 development stack from this project directory on Windows:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

Use Docker with Linux containers or the dedicated SmartPrep WSL distribution. On Linux, run the environment generator and `docker compose up --build -d --wait`. This stack uses web port 8086, API port 5006 and separate local volumes.

Enable the optional AI profile and select an installed Ollama model to use generated feedback. [Mentor setup and evaluation](docs/STAGE9.md)

Enable execution by provisioning the separate offline judge VM and starting the loopback broker. [Judge setup](infra/judge/README.md)

- [Stage 8 implementation and verification](docs/STAGE8.md)
- [Published Stage 7 workspace](docs/STAGE7.md)
- [What changed in each stage](CHANGELOG.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Stage 6 verified DSA](docs/STAGE6.md)
