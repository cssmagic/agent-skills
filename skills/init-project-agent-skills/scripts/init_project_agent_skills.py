#!/usr/bin/env python3
"""Initialize project-level agent skills directories and Claude Code symlink."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import NamedTuple, Optional


class InitResult(NamedTuple):
	project: Path
	source: Path
	target: Path
	source_status: str
	gitkeep_status: str
	target_status: str
	previous_target: Path | None
	dry_run: bool


def expand_project(raw_project: str | Path) -> Path:
	return Path(raw_project).expanduser().resolve()


def resolve_link(path: Path) -> Path:
	raw_link = Path(os.readlink(path)).expanduser()
	if raw_link.is_absolute():
		return raw_link.resolve()
	return (path.parent / raw_link).resolve()


def relative_link_target(source: Path, target: Path) -> Path:
	return Path(os.path.relpath(source, start=target.parent))


def gitkeep_status_for(source: Path, gitkeep: Path) -> str:
	if gitkeep.exists():
		return "unchanged"

	if source.exists() and any(source.iterdir()):
		return "skipped_non_empty_directory"

	return "created_file"


def preflight(project: Path) -> None:
	if not project.exists():
		raise ValueError(f"Project directory does not exist: {project}")

	if not project.is_dir():
		raise ValueError(f"Project path is not a directory: {project}")

	agents_dir = project / ".agents"
	claude_dir = project / ".claude"
	source = agents_dir / "skills"
	gitkeep = source / ".gitkeep"
	target = claude_dir / "skills"
	conflicts: list[str] = []

	for name, parent in ((".agents", agents_dir), (".claude", claude_dir)):
		if parent.is_symlink():
			conflicts.append(f"Refusing to use symlink parent path {name}: {parent}")
		elif parent.exists() and not parent.is_dir():
			conflicts.append(f"Parent path is not a directory {name}: {parent}")

	if source.is_symlink():
		conflicts.append(f"Refusing to use symlink source path: {source}")
	elif source.exists() and not source.is_dir():
		conflicts.append(f"Refusing to overwrite non-directory source path: {source}")

	if source.is_dir():
		if gitkeep.is_symlink():
			conflicts.append(f"Refusing to overwrite symlink gitkeep path: {gitkeep}")
		elif gitkeep.exists() and not gitkeep.is_file():
			conflicts.append(f"Refusing to overwrite non-regular gitkeep path: {gitkeep}")

	if not target.is_symlink() and target.exists():
		conflicts.append(f"Refusing to overwrite existing non-symlink target: {target}")

	if conflicts:
		lines = "\n".join(f"- {conflict}" for conflict in conflicts)
		raise ValueError(f"Project agent skills initialization conflicts:\n{lines}")


def init_project_agent_skills(
	project_dir: str | Path = ".",
	*,
	dry_run: bool = False,
) -> InitResult:
	project = expand_project(project_dir)
	preflight(project)

	source = project / ".agents" / "skills"
	gitkeep = source / ".gitkeep"
	target = project / ".claude" / "skills"
	source_status = "unchanged" if source.exists() else "created_directory"
	gitkeep_status = gitkeep_status_for(source, gitkeep)
	previous_target: Path | None = None

	if target.is_symlink():
		current_target = resolve_link(target)
		if current_target == source.resolve():
			target_status = "unchanged"
		else:
			previous_target = current_target
			target_status = "updated_symlink"
	else:
		target_status = "created_symlink"

	if dry_run:
		if source_status == "created_directory":
			source_status = "would_create_directory"
		if gitkeep_status == "created_file":
			gitkeep_status = "would_create_file"
		if target_status == "created_symlink":
			target_status = "would_create_symlink"
		elif target_status == "updated_symlink":
			target_status = "would_update_symlink"
		return InitResult(
			project,
			source,
			target,
			source_status,
			gitkeep_status,
			target_status,
			previous_target,
			dry_run,
		)

	source.mkdir(parents=True, exist_ok=True)
	if gitkeep_status == "created_file":
		gitkeep.write_text("", encoding="utf-8")

	target.parent.mkdir(parents=True, exist_ok=True)
	if target_status == "updated_symlink":
		target.unlink()
		target.symlink_to(relative_link_target(source, target))
	elif target_status == "created_symlink":
		target.symlink_to(relative_link_target(source, target))

	return InitResult(
		project,
		source,
		target,
		source_status,
		gitkeep_status,
		target_status,
		previous_target,
		dry_run,
	)


def print_report(result: InitResult) -> None:
	print(f"Project: {result.project}")
	print(f"Dry run: {str(result.dry_run).lower()}")
	print(f"Source skills directory: {result.source}")
	print(f"Source result: {result.source_status}")
	print(f"Gitkeep: {result.source / '.gitkeep'}")
	print(f"Gitkeep result: {result.gitkeep_status}")
	print(f"Target: {result.target}")
	print(f"Target result: {result.target_status}")
	if result.previous_target:
		print(f"Previous symlink target: {result.previous_target}")


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description=(
			"Initialize project-level agent skills directories and link "
			"<project>/.claude/skills to <project>/.agents/skills."
		),
	)
	parser.add_argument(
		"project_dir",
		nargs="?",
		default=".",
		help="Project directory to initialize. Defaults to the current directory.",
	)
	parser.add_argument(
		"--dry-run",
		action="store_true",
		help="Report planned changes without modifying the project.",
	)
	return parser


def main(argv: Optional[list[str]] = None) -> int:
	args = build_parser().parse_args(argv)

	try:
		result = init_project_agent_skills(args.project_dir, dry_run=args.dry_run)
	except (OSError, ValueError) as error:
		print(error, file=sys.stderr)
		return 1

	print_report(result)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
