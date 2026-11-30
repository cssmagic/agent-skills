#!/usr/bin/env python3
"""Sync a workspace AGENTS.md into global agent instruction files."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class GlobalTarget:
	name: str
	path: Path


@dataclass(frozen=True)
class TargetResult:
	name: str
	target: Path
	status: str
	backup: Path | None = None
	old_link: Path | None = None


def expand_path(raw_path: str) -> Path:
	return Path(raw_path).expanduser().resolve()


def expand_target_path(raw_path: str) -> Path:
	path = Path(raw_path).expanduser()
	if path.is_absolute():
		return path
	return (Path.cwd() / path).resolve()


def find_agents_file(start_dir: Path) -> Path:
	if not start_dir.exists():
		raise ValueError(f"Start directory does not exist: {start_dir}")

	if not start_dir.is_dir():
		raise ValueError(f"Start path is not a directory: {start_dir}")

	for root, dir_names, file_names in os.walk(start_dir):
		dir_names.sort(key=str.lower)
		file_names.sort(key=str.lower)

		if "AGENTS.md" in file_names:
			return (Path(root) / "AGENTS.md").resolve()

	raise ValueError(f"Could not find an AGENTS.md file under: {start_dir}")


def resolve_existing_link(target: Path) -> Path:
	raw_link = Path(os.readlink(target)).expanduser()
	if raw_link.is_absolute():
		return raw_link.resolve()
	return (target.parent / raw_link).resolve()


def backup_path_for(target: Path, timestamp: str) -> Path:
	base = target.with_name(f"{target.name}.backup-{timestamp}")
	if not base.exists():
		return base

	for index in range(1, 1000):
		candidate = target.with_name(f"{target.name}.backup-{timestamp}-{index}")
		if not candidate.exists():
			return candidate

	raise RuntimeError(f"Could not choose a unique backup path for: {target}")


def replace_with_symlink(source: Path, target: GlobalTarget, timestamp: str) -> TargetResult:
	target_path = target.path
	target_path.parent.mkdir(parents=True, exist_ok=True)

	if target_path.is_symlink():
		old_link = resolve_existing_link(target_path)
		if old_link == source:
			return TargetResult(target.name, target_path, "unchanged")

		target_path.unlink()
		target_path.symlink_to(source)
		return TargetResult(target.name, target_path, "updated_symlink", old_link=old_link)

	if target_path.exists():
		if not target_path.is_file():
			raise ValueError(f"Refusing to overwrite non-regular target: {target_path}")

		backup = backup_path_for(target_path, timestamp)
		shutil.copy2(target_path, backup)
		target_path.unlink()
		target_path.symlink_to(source)
		return TargetResult(target.name, target_path, "replaced_file", backup=backup)

	target_path.symlink_to(source)
	return TargetResult(target.name, target_path, "created_symlink")


def preflight_targets(targets: list[GlobalTarget]) -> None:
	conflicts: list[str] = []

	for target in targets:
		target_path = target.path
		parent = target_path.parent

		if parent.exists() and not parent.is_dir():
			conflicts.append(f"{target.name} parent is not a directory: {parent}")
			continue

		if target_path.is_symlink() or not target_path.exists():
			continue

		if not target_path.is_file():
			conflicts.append(f"{target.name} target is not a regular file: {target_path}")

	if conflicts:
		lines = "\n".join(f"- {conflict}" for conflict in conflicts)
		raise ValueError(f"Refusing to overwrite unsupported target paths:\n{lines}")


def default_targets() -> list[GlobalTarget]:
	codex_home = os.environ.get("CODEX_HOME", "~/.codex")
	return [
		GlobalTarget("Codex", expand_target_path(f"{codex_home}/AGENTS.md")),
		GlobalTarget("Claude Code", expand_target_path("~/.claude/CLAUDE.md")),
	]


def rollback(backup: Path, target: Path) -> int:
	if not backup.exists() or not backup.is_file():
		print(f"Backup file does not exist or is not a regular file: {backup}", file=sys.stderr)
		return 2

	if target.exists() and not target.is_symlink():
		print(f"Refusing rollback because target is not a symlink: {target}", file=sys.stderr)
		return 1

	target.parent.mkdir(parents=True, exist_ok=True)

	if target.is_symlink() or target.exists():
		target.unlink()

	shutil.copy2(backup, target)

	print(f"Restored backup: {backup}")
	print(f"Target restored: {target}")
	return 0


def print_report(source: Path, results: list[TargetResult]) -> None:
	print(f"Source AGENTS.md: {source}")

	for result in results:
		print(f"{result.name} target: {result.target}")
		print(f"{result.name} result: {result.status}")

		if result.old_link:
			print(f"{result.name} previous symlink target: {result.old_link}")

		if result.backup:
			print(f"{result.name} backup: {result.backup}")
			print(
				"Rollback command: "
				f"python3 scripts/sync_agent_instruction_files.py --rollback "
				f"\"{result.backup}\" \"{result.target}\""
			)


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Sync a workspace AGENTS.md into global Codex and Claude Code instruction files.",
	)
	parser.add_argument(
		"start_dir",
		nargs="?",
		help="Directory to search from. The first AGENTS.md found under it is linked.",
	)
	parser.add_argument(
		"--rollback",
		nargs=2,
		metavar=("BACKUP", "TARGET"),
		help="Restore BACKUP to TARGET after removing TARGET if it is a symlink.",
	)
	return parser


def main(argv: Optional[list[str]] = None) -> int:
	args = build_parser().parse_args(argv)

	if args.rollback:
		backup = expand_path(args.rollback[0])
		target = expand_target_path(args.rollback[1])
		return rollback(backup, target)

	try:
		start_dir = expand_path(args.start_dir) if args.start_dir else Path.cwd().resolve()
		source = find_agents_file(start_dir)
		timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
		targets = default_targets()
		preflight_targets(targets)
		results = [
			replace_with_symlink(source, target, timestamp)
			for target in targets
		]
	except (OSError, RuntimeError, ValueError) as error:
		print(error, file=sys.stderr)
		return 1

	print_report(source, results)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
