"""Centralized, environment-overridable settings for chain_tools."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _load_dotenv(path: Path = PROJECT_ROOT / ".env") -> None:
    """Populate os.environ from a simple KEY=VALUE .env file, if present.

    Anchored at the project root so a stray .env in the working directory
    cannot redirect signing to another node.
    """
    if not path.exists():
        return
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def _env(name: str, default: str):
    return field(default_factory=lambda: os.environ.get(name, default))


def _env_path(name: str, default: str):
    # Relative paths are resolved against the project root; absolute ones win.
    return field(default_factory=lambda: PROJECT_ROOT / os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    rpc_url: str = _env("CHAIN_RPC_URL", "http://127.0.0.1:8545")
    chain_id: int = field(default_factory=lambda: int(os.environ.get("CHAIN_ID", "10")))
    allow_remote_rpc: bool = field(
        default_factory=lambda: os.environ.get("CHAIN_ALLOW_REMOTE") == "1")
    keystore_dir: Path = _env_path("KEYSTORE_DIR", "data/keystore")
    contracts_dir: Path = _env_path("CONTRACTS_DIR", "contracts")
    password_env_var: str = "CHAIN_PASSWORD"


def check_rpc_url(url: str, allow_remote: bool = False) -> str:
    """Return url if it is an HTTP(S) endpoint we are willing to talk to."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"Not an HTTP(S) RPC URL: {url}")
    if not allow_remote and parts.hostname not in LOOPBACK_HOSTS:
        raise ValueError(
            f"Refusing non-loopback RPC endpoint {url} (set CHAIN_ALLOW_REMOTE=1 to override)")
    return url


SETTINGS = Settings()
