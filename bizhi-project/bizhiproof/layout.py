"""Shared source inventory and safe generated-output placement."""

from pathlib import Path

from .safety import ValidationError


ROOT_FILES = (".gitignore", "AGENTS.md", "README.md")
SOURCE_DIRS = (
    "bizhiproof", "browser-adapters", "config", "data", "docs", "schemas",
    "scripts", "tests", "tools", "web",
)


def output_directory(root, output):
    root = Path(root).resolve()
    destination = root / output
    try:
        parts = destination.relative_to(root).parts
    except ValueError as exc:
        raise ValidationError("Build output must be a separate directory inside the project") from exc
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ValidationError("Symlinks are prohibited in build output paths")
    destination = destination.resolve()
    if (not destination.is_relative_to(root) or destination == root
            or destination.relative_to(root).parts[0] in {*SOURCE_DIRS, *ROOT_FILES, ".git"}
            or (destination.exists() and not destination.is_dir())):
        raise ValidationError("Build output must be a separate directory inside the project")
    return destination
