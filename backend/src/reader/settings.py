"""Everything that can be configured, read once from the environment."""

import os
from dataclasses import dataclass
from pathlib import Path

from reader.adapters.online import Keys


@dataclass(frozen=True)
class Settings:
    database_url: str
    library: Path
    migrations: Path
    site: Path | None  # the built interface, absent during development
    allowed_hosts: tuple[str, ...]
    largest_upload: int = 300 * 1024 * 1024
    keys: Keys = Keys()  # without them, no online writer can be chosen
    engine_url: str | None = None  # without it, no natural voice and no translation

    @classmethod
    def from_environment(cls) -> "Settings":
        site = os.environ.get("READER_SITE")
        return cls(
            database_url=os.environ["READER_DATABASE_URL"],
            library=Path(os.environ.get("READER_LIBRARY", "/data/library")),
            migrations=Path(os.environ.get("READER_MIGRATIONS", "/app/migrations")),
            site=Path(site) if site else None,
            allowed_hosts=tuple(os.environ.get("READER_HOSTS", "localhost,127.0.0.1").split(",")),
            keys=Keys(_secret("ANTHROPIC_API_KEY"), _secret("OPENAI_API_KEY")),
            engine_url=os.environ.get("READER_ENGINE_URL") or None,
        )


def _secret(name: str) -> str | None:
    """From the environment, or from the file named by the same variable with `_FILE`."""
    if file := os.environ.get(f"{name}_FILE"):
        return Path(file).read_text(encoding="utf-8").strip() or None
    return os.environ.get(name, "").strip() or None
