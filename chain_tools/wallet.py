"""Keystore handling. Keys are decrypted client-side and never sent to a node."""

import os
from getpass import getpass
from pathlib import Path
from typing import List, Optional

from eth_account import Account

from .config import SETTINGS


def list_keystore_files(keystore_dir: Optional[str] = None) -> List[Path]:
    directory = Path(keystore_dir or SETTINGS.keystore_dir)
    if not directory.exists():
        raise FileNotFoundError(f"Keystore directory not found: {directory}")
    return sorted(p for p in directory.iterdir() if p.is_file())


def select_keystore_file(index: int, keystore_dir: Optional[str] = None) -> Path:
    files = list_keystore_files(keystore_dir)
    # Reject negatives explicitly: Python would silently wrap to the last key.
    if not 0 <= index < len(files):
        raise IndexError(f"Keystore index {index} out of range (found {len(files)})")
    return files[index]


def read_password(prompt: str = "Keystore password: ") -> str:
    return os.environ.get(SETTINGS.password_env_var) or getpass(prompt)


def decrypt_keystore(keystore_path: Path, password: str) -> bytes:
    return bytes(Account.decrypt(Path(keystore_path).read_text(encoding="utf-8"), password))


def load_account(index: int, keystore_dir: Optional[str] = None):
    path = select_keystore_file(index, keystore_dir)
    password = read_password(f"Password for {path.name}: ")
    return Account.from_key(decrypt_keystore(path, password))


def write_secret_file(path: Path, content: str) -> None:
    """Create an owner-only file; never overwrite or follow an existing one."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
