#!/usr/bin/env python3
"""Discover local skills recursively and symlink them into a global skills directory."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
from typing import Optional


def expand_path(raw_path: str) -> Path:
	return Path(raw_path).expanduser().resolve()


def raise_walk_error(error: OSError) -> None:
	raise error


def find_skill_dirs(start_dir: Path) -> list[Path]:
	if not start_dir.exists():
		raise ValueError(f"Start directory does not exist: {start_dir}")

	if not start_dir.is_dir():
		raise ValueError(f"Start path is not a directory: {start_dir}")

	skill_dirs: list[Path] = []
	for root, dir_names, file_names in os.walk(start_dir, onerror=raise_walk_error):
		directory = Path(root)
		if "SKILL.md" in file_names and (directory / "SKILL.md").is_file():
			skill_dirs.append(directory)
			dir_names.clear()  # Every candidate below this skill has a skill ancestor.

	if not skill_dirs:
		raise ValueError(f"Could not find a SKILL.md file at or under: {start_dir}")

	return sorted(skill_dirs, key=lambda path: (path.name.casefold(), path))


def check_skill_names(source_dirs: list[Path]) -> None:
	by_name: dict[str, list[Path]] = {}
	for source in source_dirs:
		by_name.setdefault(source.name.casefold(), []).append(source)

	collisions = [paths for paths in by_name.values() if len(paths) > 1]
	if collisions:
		lines = ["Conflicting skill directory names (case-insensitive):"]
		for sources in collisions:
			lines.extend(f"- {source}" for source in sources)
		raise ValueError("\n".join(lines))


def preflight(source_dirs: list[Path], target_dir: Path) -> list[Path]:
	conflicts: list[Path] = []

	if target_dir.exists() and not target_dir.is_dir():
		conflicts.append(target_dir)

	for source in source_dirs:
		target = target_dir / source.name
		if target.exists() and not target.is_symlink():
			conflicts.append(target)

	return conflicts


def link_skills(source_dirs: list[Path], target_dir: Path) -> dict[str, list[str]]:
	results: dict[str, list[str]] = {"Created": [], "Updated": [], "Unchanged": []}

	target_dir.mkdir(parents=True, exist_ok=True)

	for source in source_dirs:
		target = target_dir / source.name
		existing_link = None

		if target.is_symlink():
			existing_link = Path(os.readlink(target)).expanduser()
			if not existing_link.is_absolute():
				existing_link = (target.parent / existing_link).resolve()
			else:
				existing_link = existing_link.resolve()

		if existing_link == source:
			results["Unchanged"].append(source.name)
			continue

		if target.is_symlink():
			target.unlink()
			status = "Updated"
		else:
			status = "Created"

		target.symlink_to(source, target_is_directory=True)
		results[status].append(source.name)

	return results


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description=__doc__,
	)
	parser.add_argument(
		"start_dir",
		nargs="?",
		help="Directory to search recursively for skills. Defaults to the current directory.",
	)
	parser.add_argument(
		"--target-dir",
		default="~/.agents/skills",
		help="Global skills directory to link into. Defaults to ~/.agents/skills.",
	)
	return parser


def main(argv: Optional[list[str]] = None) -> int:
	args = build_parser().parse_args(argv)

	try:
		start_dir = expand_path(args.start_dir) if args.start_dir else Path.cwd().resolve()
		source_dirs = find_skill_dirs(start_dir)
		check_skill_names(source_dirs)
	except (OSError, ValueError) as error:
		print(error, file=sys.stderr)
		return 2

	target_dir = expand_path(args.target_dir)

	conflicts = preflight(source_dirs, target_dir)
	if conflicts:
		print("Refusing to overwrite existing non-symlink target paths:", file=sys.stderr)
		for conflict in conflicts:
			print(f"- {conflict}", file=sys.stderr)
		return 1

	results = link_skills(source_dirs, target_dir)

	print(f"Start directory: {start_dir}")
	print(f"Target global skills directory: {target_dir}")
	print(f"Linked skill count: {len(source_dirs)}")
	for status, names in results.items():
		print(f"{status} symlinks: {len(names)}")
		for name in names:
			print(f"- {name}")

	return 0


if __name__ == "__main__":
	raise SystemExit(main())
