import os
from dataclasses import dataclass
from urllib.parse import urlparse


def local_service_url(value: str, service: str) -> str:
    """Only explicitly known local service endpoints; no arbitrary provider URLs."""
    url = urlparse(value)
    allowed = {"localhost", "127.0.0.1", "::1", service}
    if (
        url.scheme != "http"
        or url.hostname not in allowed
        or url.username
        or url.password
        or url.path not in ("", "/")
        or url.query
        or url.fragment
        or (url.port is not None and url.port == 0)
    ):
        raise ValueError(f"{service} must use a local HTTP service origin")
    return value.rstrip("/")


@dataclass(frozen=True)
class Settings:
    database_url: str
    redis_url: str
    ollama_url: str
    ollama_model: str

    @classmethod
    def from_env(cls):
        return cls(
            database_url=os.getenv("DATABASE_URL", ""),
            redis_url=os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
            ollama_url=local_service_url(
                os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"), "ollama"
            ),
            ollama_model=os.getenv("OLLAMA_MODEL", ""),
        )
