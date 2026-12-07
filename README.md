# SmartPrep AI · Stage 6 review

[Open verified DSA practice](http://127.0.0.1:8084/#dsa). Sign in as a student to browse 12 original pattern guides and 12 reviewed external problem links, then save your own practice status. Use the publisher's site for statements and submissions.

On Windows, start this local review stack from the project directory:

```powershell
python scripts/init_local_env.py
.\scripts\stack.ps1 -Action start
```

The wrapper uses Docker with Linux containers or the SmartPrep WSL distribution. On Linux, generate the environment file and run `docker compose up --build -d --wait`. Stage 6 uses web port 8084 and API port 5004, with its own MySQL and Redis volumes. A fresh stack needs a student account. Keep the generated `.env` private.

- [Stage 6 source review and verification](docs/STAGE6.md)
- [API contract](docs/openapi.yaml)
- [15-stage roadmap](docs/ROADMAP.md)
- [Learning and content design](docs/LEARNING_AND_CONTENT.md)
- [Stage 5 fundamentals review](docs/STAGE5.md)
