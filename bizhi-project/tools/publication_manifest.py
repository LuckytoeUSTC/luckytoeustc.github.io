"""Index, compare, and read text-only assets for the existing Pages repository."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.layout import ROOT_FILES, SOURCE_DIRS, output_directory


SOURCE_SUFFIXES = {".py", ".js", ".css", ".html", ".json", ".md"}
PUBLIC_SUFFIXES = {".js", ".css", ".html", ".json"}
PROJECT_PREFIX = "bizhi-project/"
PUBLIC_PREFIX = "bizhi/"
SHA_PATTERN = re.compile(r"[0-9a-fA-F]{40}\Z")
TREE_MODES = {"blob": {"100644", "100755", "120000"}, "tree": {"040000"}, "commit": {"160000"}}


def git_blob_sha(content):
    return hashlib.sha1(b"blob " + str(len(content)).encode("ascii") + b"\0" + content).hexdigest()


def _sha(value):
    if not isinstance(value, str) or not SHA_PATTERN.fullmatch(value):
        raise ValueError("Expected a 40-character Git object SHA")
    return value.lower()


def _repo_path(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("Expected a repository-relative POSIX path")
    if any(part in ("", ".", "..") for part in value.split("/")) or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"Unsafe repository path: {value!r}")
    return value


def _owned(value):
    return value.startswith((PROJECT_PREFIX, PUBLIC_PREFIX))


def _without_symlinks(root, path):
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlinks are prohibited in publication paths: {current}")


def _read_file(root, path, allowed):
    _without_symlinks(root, path)
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    if allowed is not None and path.suffix not in allowed:
        raise ValueError(f"Unexpected publication file: {path}")
    content = path.read_bytes()
    content.decode("ascii")
    return content


def _paths(root, receipt_only, destination):
    if receipt_only:
        yield root / "data/state.json", PROJECT_PREFIX + "data/state.json", SOURCE_SUFFIXES
        return
    for name in ROOT_FILES:
        yield root / name, PROJECT_PREFIX + name, None
    for name in SOURCE_DIRS:
        directory = root / name
        _without_symlinks(root, directory)
        for path in sorted(directory.rglob("*")):
            if "__pycache__" in path.relative_to(root).parts:
                continue
            _without_symlinks(root, path)
            if path.is_dir():
                continue
            yield path, PROJECT_PREFIX + path.relative_to(root).as_posix(), SOURCE_SUFFIXES
    if not (destination / "index.html").is_file():
        raise ValueError("Build the selected --output directory before preparing a publication")
    for path in sorted(destination.rglob("*")):
        _without_symlinks(root, path)
        if path.is_dir():
            continue
        yield path, PUBLIC_PREFIX + path.relative_to(destination).as_posix(), PUBLIC_SUFFIXES


def _collect(root, receipt_only=False, output="dist", inline=False):
    root = Path(root).resolve()
    destination = output_directory(root, output)
    entries = []
    feed_sha256 = None
    for path, target, allowed in _paths(root, receipt_only, destination):
        _repo_path(target)
        content = _read_file(root, path, allowed)
        entry = {"path": target, "mode": "100644", "type": "blob", "sha": git_blob_sha(content), "bytes": len(content)}
        if inline:
            entry["content"] = content.decode("ascii")
        if target == PUBLIC_PREFIX + "data/feed.json":
            feed_sha256 = hashlib.sha256(content).hexdigest()
        entries.append(entry)

    targets = [entry["path"] for entry in entries]
    if len(targets) != len(set(targets)):
        raise ValueError("Duplicate publication paths")
    if any(not _owned(target) for target in targets):
        raise ValueError("Publication path escaped project prefixes")
    feed_path = destination / "data/feed.json"
    if receipt_only and feed_path.exists():
        feed_sha256 = hashlib.sha256(_read_file(root, feed_path, PUBLIC_SUFFIXES)).hexdigest()
    summary = {
        "files": len(entries),
        "bytes": sum(entry["bytes"] for entry in entries),
        "receipt_only": receipt_only,
        "feed_sha256": feed_sha256,
    }
    return entries, summary


def prepare(root, receipt_only=False, output="dist"):
    """Retain the original full-inline API for existing callers."""
    files, summary = _collect(root, receipt_only, output, inline=True)
    summary["paths"] = [entry["path"] for entry in files]
    entries = [{key: entry[key] for key in ("path", "mode", "type", "content")} for entry in files]
    return {"summary": summary, "tree_elements": entries}


def prepare_index(root, receipt_only=False, output="dist"):
    entries, summary = _collect(root, receipt_only, output)
    return {"mode": "index", "summary": summary, "files": entries}


def _base_tree(document):
    if not isinstance(document, dict) or document.get("truncated") is not False or document.get("recursive") is not True:
        raise ValueError("Base tree must record a complete recursive read: truncated=false, recursive=true")
    tree_sha = _sha(document.get("sha"))
    rows = document.get("tree")
    if not isinstance(rows, list):
        raise ValueError("Base tree requires a tree array")
    entries = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid base-tree entry")
        path = _repo_path(row.get("path"))
        kind, mode = row.get("type"), row.get("mode")
        if not isinstance(kind, str) or not isinstance(mode, str) or kind not in TREE_MODES or mode not in TREE_MODES[kind]:
            raise ValueError(f"Unsupported base-tree type or mode: {path}")
        if path in entries:
            raise ValueError(f"Duplicate base-tree path: {path}")
        entries[path] = {"path": path, "mode": mode, "type": kind, "sha": _sha(row.get("sha"))}
    return tree_sha, entries


def prepare_plan(root, base_tree, receipt_only=False, output="dist", delete_paths=()):
    tree_sha, remote = _base_tree(base_tree)
    if receipt_only and delete_paths:
        raise ValueError("Receipt-only plans cannot delete files")
    files, summary = _collect(root, receipt_only, output)
    wanted = {entry["path"]: entry for entry in files}
    deletions = []
    for target in sorted(set(delete_paths)):
        _repo_path(target)
        if not _owned(target):
            raise ValueError(f"Deletion escaped project prefixes: {target}")
        if target in wanted:
            raise ValueError(f"Cannot delete a current publication file: {target}")
        prior = remote.get(target)
        if not prior or prior["type"] != "blob":
            raise ValueError(f"Deletion requires an existing blob: {target}")
        deletions.append({**prior, "sha": None})

    changed = []
    new_files = 0
    for entry in files:
        prior = remote.get(entry["path"])
        if prior and prior["type"] != "blob":
            raise ValueError(f"Cannot replace a remote directory or submodule: {entry['path']}")
        parts = entry["path"].split("/")
        for length in range(1, len(parts)):
            parent = remote.get("/".join(parts[:length]))
            if parent and parent["type"] != "tree":
                raise ValueError(f"Cannot replace a remote blob or submodule parent: {entry['path']}")
        if prior is None:
            new_files += 1
        if prior is None or any(entry[key] != prior[key] for key in ("sha", "mode", "type")):
            changed.append(entry)
    elements = [{key: entry[key] for key in ("path", "mode", "type", "sha")} for entry in changed] + deletions
    elements.sort(key=lambda entry: entry["path"])

    existing_shas = {entry["sha"] for entry in remote.values() if entry["type"] == "blob"}
    uploads = {}
    for entry in sorted(changed, key=lambda item: item["path"]):
        if entry["sha"] not in existing_shas:
            blob = uploads.setdefault(entry["sha"], {"sha": entry["sha"], "bytes": entry["bytes"], "paths": []})
            blob["paths"].append(entry["path"])
    blobs = sorted(uploads.values(), key=lambda entry: entry["paths"][0])
    removed = {entry["path"] for entry in deletions}
    obsolete = [] if receipt_only else [entry for path, entry in sorted(remote.items()) if _owned(path) and entry["type"] == "blob" and path not in wanted and path not in removed]
    summary.update({
        "changed_files": len(changed), "new_files": new_files,
        "unchanged_files": len(files) - len(changed),
        "changed_bytes": sum(entry["bytes"] for entry in changed),
        "upload_blobs": len(blobs), "upload_bytes": sum(entry["bytes"] for entry in blobs),
        "deleted_files": len(deletions), "obsolete_candidates": len(obsolete),
        "noop": not elements,
    })
    return {"mode": "plan", "base_tree_sha": tree_sha, "summary": summary, "tree_elements": elements, "blobs": blobs, "obsolete_candidates": obsolete}


def read_content(root, target, expect_sha, receipt_only=False, output="dist", offset=0, limit=None):
    root = Path(root).resolve()
    destination = output_directory(root, output)
    _repo_path(target)
    if receipt_only and target != PROJECT_PREFIX + "data/state.json":
        raise ValueError("Receipt-only content is limited to data/state.json")
    if target.startswith(PROJECT_PREFIX):
        relative = target[len(PROJECT_PREFIX):]
        parts = relative.split("/")
        if relative in ROOT_FILES:
            allowed = None
        elif parts[0] in SOURCE_DIRS and len(parts) > 1 and "__pycache__" not in parts:
            allowed = SOURCE_SUFFIXES
        else:
            raise ValueError(f"Path is outside the source publication allowlist: {target}")
        path = root / relative
    elif target.startswith(PUBLIC_PREFIX):
        path = destination / target[len(PUBLIC_PREFIX):]
        allowed = PUBLIC_SUFFIXES
    else:
        raise ValueError(f"Content path escaped project prefixes: {target}")
    content = _read_file(root, path, allowed)
    digest = git_blob_sha(content)
    if digest != _sha(expect_sha):
        raise ValueError(f"Content changed after planning: {target}")
    if not isinstance(offset, int) or isinstance(offset, bool) or not 0 <= offset <= len(content):
        raise ValueError("Offset must be within the file's ASCII byte range")
    if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
        raise ValueError("Limit must be a positive ASCII byte count")
    chunk = content[offset:] if limit is None else content[offset:offset + limit]
    next_offset = offset + len(chunk)
    return {"mode": "content", "path": target, "sha": digest, "bytes": len(content), "offset": offset,
            "returned_bytes": len(chunk), "next_offset": next_offset, "eof": next_offset == len(content), "content": chunk.decode("ascii")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", default="dist", help="The same output directory used by build")
    parser.add_argument("--mode", choices=("full", "index", "plan", "content"), default="full")
    parser.add_argument("--receipt-only", action="store_true")
    parser.add_argument("--base-tree", type=Path, help="Complete recursive Git tree snapshot, including recursive=true")
    parser.add_argument("--delete-path", action="append", default=[], help="Explicit repository-relative blob to delete in plan mode")
    parser.add_argument("--path", help="Repository-relative publication path to read in content mode")
    parser.add_argument("--expect-sha", help="Expected Git blob SHA from index or plan")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        if args.mode != "plan" and (args.base_tree or args.delete_path):
            raise ValueError("--base-tree and --delete-path require plan mode")
        if args.mode != "content" and (args.path is not None or args.expect_sha is not None or args.offset != 0 or args.limit is not None):
            raise ValueError("--path, --expect-sha, --offset, and --limit require content mode")
        if args.mode == "plan":
            if not args.base_tree:
                raise ValueError("Plan mode requires --base-tree")
            document = json.loads(args.base_tree.read_text(encoding="utf-8"))
            result = prepare_plan(args.root, document, args.receipt_only, args.output, args.delete_path)
        elif args.mode == "content":
            if args.path is None or args.expect_sha is None:
                raise ValueError("Content mode requires --path and --expect-sha")
            result = read_content(args.root, args.path, args.expect_sha, args.receipt_only, args.output, args.offset, args.limit)
        elif args.mode == "index":
            result = prepare_index(args.root, args.receipt_only, args.output)
        else:
            result = prepare(args.root, args.receipt_only, args.output)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Publication manifest rejected: {error}\n")
    json.dump(result, sys.stdout, ensure_ascii=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
