"""Create local random development credentials without overwriting an existing .env."""

import secrets
from pathlib import Path

path = Path(__file__).resolve().parents[1] / ".env"
try:
    with path.open("x", encoding="utf-8") as output:
        output.write(
            "MYSQL_DATABASE=smartprep\nMYSQL_USER=smartprep\n"
            f"MYSQL_PASSWORD={secrets.token_urlsafe(32)}\n"
            f"MYSQL_ROOT_PASSWORD={secrets.token_urlsafe(32)}\n"
            f"MYSQL_APP_PASSWORD={secrets.token_urlsafe(32)}\n"
            "OLLAMA_MODEL=qwen2.5-coder:0.5b\n"
        )
    print("Created .env with random local credentials. Keep this file private.")
except FileExistsError:
    print("Preserved existing .env; no credentials changed.")
