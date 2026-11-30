---
name: init-project-agent-instructions
description: "Use when initializing project-level agent instruction files, especially when a repository needs AGENTS.md as the shared source and CLAUDE.md linked to it for Claude Code compatibility."
---

# Init Project Agent Instructions

## Purpose

Initialize project-level agent instructions so Codex, Cursor, and Claude Code can share one repository-local instruction file.

The target state is:

- `<project>/AGENTS.md`
- `<project>/CLAUDE.md -> AGENTS.md`

The Claude Code path uses a relative symlink so the project can move without breaking the link.



## Required Input

Each run needs a project directory.

Choose the project directory in this order:

- If the user provides a directory when invoking the skill, use it.
- Otherwise, use the current working directory.



## Workflow

Before creating `AGENTS.md`, the script checks whether the project appears to be Chinese:

- If `<project>/README.md` exists and is mostly Chinese, treat the project as Chinese.
- If `README.md` does not exist but `<project>/README.zh.md` exists, treat the project as Chinese.
- Otherwise, treat the project as non-Chinese.

Run the bundled script from this skill directory. When the current working directory is the project directory, the project argument may be omitted:

```bash
python3 scripts/init_project_agent_instructions.py
```

When the project directory is explicit:

```bash
python3 scripts/init_project_agent_instructions.py "/absolute/path/to/project"
```

To preview changes without modifying files:

```bash
python3 scripts/init_project_agent_instructions.py --dry-run "/absolute/path/to/project"
```



## Defaults

- Missing `AGENTS.md`: create it as a regular file.
- New `AGENTS.md` content: copy directly from `references/AGENTS.template.zh.md` for Chinese projects, otherwise from `references/AGENTS.template.en.md`.
- Existing regular `AGENTS.md`: keep it unchanged.
- Existing correct `CLAUDE.md` symlink: keep it unchanged.
- Existing `CLAUDE.md` symlink pointing elsewhere: update it and report the previous target.
- Existing `CLAUDE.md` regular file, directory, or special file: refuse to overwrite and stop.

Never delete existing project instructions.



## Conflict Handling

The script runs preflight checks before creating or updating anything. If a conflict is found, it reports all known conflicts and exits without partial changes.

It refuses to proceed when:

- The project path does not exist.
- The project path is not a directory.
- `AGENTS.md` exists as a symlink.
- `AGENTS.md` exists but is not a regular file.
- `CLAUDE.md` exists and is not a symlink.

If `CLAUDE.md` already exists as a regular file, ask the user to manually merge any useful instructions into `AGENTS.md`, remove the old file, and re-run the script. This avoids accidental data loss.



## Reporting

Summarize with:

- project directory
- source instructions file
- whether the project was detected as Chinese
- template file used when `AGENTS.md` was created or would be created
- source result: `created_file`, `unchanged`, or dry-run equivalent
- target path
- target result: `created_symlink`, `updated_symlink`, `unchanged`, or dry-run equivalent
- previous symlink target when the target was updated
