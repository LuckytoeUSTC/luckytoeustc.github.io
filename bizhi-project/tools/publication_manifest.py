"""Prepare text-only Git tree entries for the existing Pages repository."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT_FILES = (".gitignore", "AGENTS.md", "README.md")
SOURCE_DIRS = (
    "bizhiproof", "browser-adapters", "config", "data", "docs", "schemas",
    "scripts", "tests", "tools", "web",
)
SOURCE_SUFFIXES = {".py", ".js", ".css", ".html", ".json", ".md"}
PUBLIC_SUFFIXES = {".js", ".css", ".html", ".json"}
PROJECT_PREFIX = "bizhi-project/"
PUBLIC_PREFIX = "bizhi/"


def prepare(root, receipt_only=False):
    entries = []

    def add(path, target, allowed):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular file: {path}")
        if allowed is not None and path.suffix not in allowed:
            raise ValueError(f"Unexpected publication file: {path}")
        content = path.read_text(encoding="ascii")
        entries.append({"path": target, "mode": "100644", "type": "blob", "content": content})

    if receipt_only:
        add(root / "data/state.json", PROJECT_PREFIX + "data/state.json", SOURCE_SUFFIXES)
    else:
        for name in ROOT_FILES:
            add(root / name, PROJECT_PREFIX + name, None)
        for name in SOURCE_DIRS:
            for path in sorted((root / name).rglob("*")):
                if "__pycache__" in path.parts or path.is_dir():
                    continue
                relative = path.relative_to(root).as_posix()
                add(path, PROJECT_PREFIX + relative, SOURCE_SUFFIXES)
        if not (root / "dist/index.html").is_file():
            raise ValueError("Build dist/ before preparing a publication")
        for path in sorted((root / "dist").rglob("*")):
            if path.is_dir():
                continue
            relative = path.relative_to(root / "dist").as_posix()
            add(path, PUBLIC_PREFIX + relative, PUBLIC_SUFFIXES)

    targets = [entry["path"] for entry in entries]
    if len(targets) != len(set(targets)):
        raise ValueError("Duplicate publication paths")
    if any(not target.startswith((PROJECT_PREFIX, PUBLIC_PREFIX)) for target in targets):
        raise ValueError("Publication path escaped project prefixes")
    feed_path = root / "dist/data/feed.json"
    summary = {
        "files": len(entries),
        "bytes": sum(len(entry["content"].encode("ascii")) for entry in entries),
        "receipt_only": receipt_only,
        "feed_sha256": hashlib.sha256(feed_path.read_bytes()).hexdigest() if feed_path.exists() else None,
        "paths": targets,
    }
    return {"summary": summary, "tree_elements": entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--receipt-only", action="store_true")
    args = parser.parse_args()
    try:
        result = prepare(args.root.resolve(), args.receipt_only)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Publication manifest rejected: {error}\n")
    json.dump(result, sys.stdout, ensure_ascii=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
