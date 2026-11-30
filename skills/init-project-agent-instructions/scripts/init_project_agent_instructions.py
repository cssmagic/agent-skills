#!/usr/bin/env python3
"""Initialize project-level agent instruction file and Claude Code symlink."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple, Optional


REFERENCES_DIR = Path(__file__).resolve().parents[1] / "references"
CHINESE_TEMPLATE = REFERENCES_DIR / "AGENTS.template.zh.md"
ENGLISH_TEMPLATE = REFERENCES_DIR / "AGENTS.template.en.md"


class InitResult(NamedTuple):
	project: Path
	source: Path
	target: Path
	project_is_chinese: bool
	template: Path | None
	source_status: str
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


def is_chinese_text(text: str) -> bool:
	chinese_chars = len(re.findall(r"[\u3400-\u9fff]", text))
	latin_letters = len(re.findall(r"[A-Za-z]", text))
	return chinese_chars > 0 and chinese_chars >= latin_letters


def is_chinese_project(project: Path) -> bool:
	readme = project / "README.md"
	if readme.is_file():
		return is_chinese_text(readme.read_text(encoding="utf-8", errors="ignore"))

	return (project / "README.zh.md").is_file()


def select_template(project_is_chinese: bool) -> Path:
	return CHINESE_TEMPLATE if project_is_chinese else ENGLISH_TEMPLATE


def preflight(project: Path) -> None:
	if not project.exists():
		raise ValueError(f"Project directory does not exist: {project}")

	if not project.is_dir():
		raise ValueError(f"Project path is not a directory: {project}")

	source = project / "AGENTS.md"
	target = project / "CLAUDE.md"
	conflicts: list[str] = []

	if source.is_symlink():
		conflicts.append(f"Refusing to use symlink source path: {source}")
	elif source.exists() and not source.is_file():
		conflicts.append(f"Refusing to overwrite non-regular source path: {source}")

	if not target.is_symlink() and target.exists():
		conflicts.append(f"Refusing to overwrite existing non-symlink target: {target}")

	if conflicts:
		lines = "\n".join(f"- {conflict}" for conflict in conflicts)
		raise ValueError(
			f"Project agent instructions initialization conflicts:\n{lines}"
		)


def init_project_agent_instructions(
	project_dir: str | Path = ".",
	*,
	dry_run: bool = False,
) -> InitResult:
	project = expand_project(project_dir)
	preflight(project)

	source = project / "AGENTS.md"
	target = project / "CLAUDE.md"
	project_is_chinese = is_chinese_project(project)
	template = select_template(project_is_chinese) if not source.exists() else None
	template_content = ""
	if template is not None:
		template_content = template.read_text(encoding="utf-8")

	source_status = "unchanged" if source.exists() else "created_file"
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
		if source_status == "created_file":
			source_status = "would_create_file"
		if target_status == "created_symlink":
			target_status = "would_create_symlink"
		elif target_status == "updated_symlink":
			target_status = "would_update_symlink"
		return InitResult(
			project,
			source,
			target,
			project_is_chinese,
			template,
			source_status,
			target_status,
			previous_target,
			dry_run,
		)

	if not source.exists():
		source.write_text(template_content, encoding="utf-8")

	if target_status == "updated_symlink":
		target.unlink()
		target.symlink_to(relative_link_target(source, target))
	elif target_status == "created_symlink":
		target.symlink_to(relative_link_target(source, target))

	return InitResult(
		project,
		source,
		target,
		project_is_chinese,
		template,
		source_status,
		target_status,
		previous_target,
		dry_run,
	)


def print_report(result: InitResult) -> None:
	print(f"Project: {result.project}")
	print(f"Dry run: {str(result.dry_run).lower()}")
	print(f"Source instructions file: {result.source}")
	print(f"Project is Chinese: {str(result.project_is_chinese).lower()}")
	if result.template:
		print(f"Template: {result.template}")
	print(f"Source result: {result.source_status}")
	print(f"Target: {result.target}")
	print(f"Target result: {result.target_status}")
	if result.previous_target:
		print(f"Previous symlink target: {result.previous_target}")


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description=(
			"Initialize project-level agent instructions and link "
			"<project>/CLAUDE.md to <project>/AGENTS.md."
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
		result = init_project_agent_instructions(args.project_dir, dry_run=args.dry_run)
	except (OSError, ValueError) as error:
		print(error, file=sys.stderr)
		return 1

	print_report(result)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
