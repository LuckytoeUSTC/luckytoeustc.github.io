"""Atomic JSON persistence and a short exclusive mutation lock."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile

from .safety import ValidationError


def load_json(path):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Could not read JSON at {path}: {exc}") from exc


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
            name = handle.name
            json.dump(value, handle, ensure_ascii=True, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


class StateLock:
    def __init__(self, root):
        self.path = Path(root) / "data" / ".state.lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise ValidationError("Another mutation holds data/.state.lock; retry after it completes") from exc
        with os.fdopen(descriptor, "w") as handle:
            handle.write(str(os.getpid()))
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.path.unlink(missing_ok=True)

