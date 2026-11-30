#!/usr/bin/env python3
"""Sync global skills directory: link ~/.claude/skills to ~/.agents/skills."""

from __future__ import annotations

import os
import sys
from pathlib import Path


SOURCE = Path("~/.agents/skills").expanduser()
TARGET = Path("~/.claude/skills").expanduser()


def resolve_link(path: Path) -> Path:
    raw = Path(os.readlink(path)).expanduser()
    if raw.is_absolute():
        return raw.resolve()
    return (path.parent / raw).resolve()


def sync_skills() -> int:
    if not SOURCE.exists():
        print(f"Source skills directory does not exist: {SOURCE}", file=sys.stderr)
        return 1

    source = SOURCE.resolve()

    TARGET.parent.mkdir(parents=True, exist_ok=True)

    if TARGET.is_symlink():
        current = resolve_link(TARGET)
        if current == source:
            print(f"Source skills directory: {source}")
            print(f"Target: {TARGET}")
            print("Result: unchanged")
            return 0

        old_link = current
        TARGET.unlink()
        TARGET.symlink_to(source)
        print(f"Source skills directory: {source}")
        print(f"Target: {TARGET}")
        print(f"Result: updated_symlink")
        print(f"Previous symlink target: {old_link}")
        return 0

    if TARGET.exists():
        print(
            f"Refusing to overwrite existing non-symlink target: {TARGET}",
            file=sys.stderr,
        )
        return 1

    TARGET.symlink_to(source)
    print(f"Source skills directory: {source}")
    print(f"Target: {TARGET}")
    print("Result: created_symlink")
    return 0


if __name__ == "__main__":
    raise SystemExit(sync_skills())
