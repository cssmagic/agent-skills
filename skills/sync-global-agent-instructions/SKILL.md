---
name: sync-global-agent-instructions
description: "Use when syncing a workspace AGENTS.md into supported global agent instruction files, especially for Codex, Claude Code, shared instructions, symlinks, backups, or rollback."
---

# Sync Global Agent Instructions

## Purpose

Sync one workspace `AGENTS.md` into supported global agent instruction locations on this machine.

The target state is:

- `${CODEX_HOME:-~/.codex}/AGENTS.md -> <workspace>/AGENTS.md`
- `~/.claude/CLAUDE.md -> <workspace>/AGENTS.md`



## Required Input

Each run needs a start directory.

Choose the start directory in this order:

- If the user provides a directory when invoking the skill, use it.
- Otherwise, use the current working directory.

From the start directory, search downward for the first `AGENTS.md` file using deterministic sorted depth-first search. If no `AGENTS.md` file is found, ask the user for a different start directory.



## Workflow

Run the bundled script from this skill directory. When the current working directory is the desired start directory, the start argument may be omitted:

```bash
python3 scripts/sync_agent_instruction_files.py
```

When the start directory is explicit:

```bash
python3 scripts/sync_agent_instruction_files.py "/absolute/path/to/start"
```

To restore a backed-up regular file:

```bash
python3 scripts/sync_agent_instruction_files.py --rollback "/absolute/path/to/backup" "/absolute/path/to/target"
```

The script backs up regular files before replacing them. Rollback removes the current target symlink and restores the provided backup file to the target path. If the rollback target is not a symlink, stop and ask the user how to proceed.



## Defaults

- Missing target parent directories: create them.
- Existing symlink targets: update them to point at the selected `AGENTS.md`.
- Existing regular-file targets: back them up, replace them with symlinks, and report the backup paths.
- Existing directory or special-file targets: refuse to overwrite and stop.

Never delete the source `AGENTS.md`.



## Reporting

Summarize with:

- selected source `AGENTS.md`
- each target result
- backup paths for replaced regular files
- old destinations for replaced symlinks
- rollback command for each backup
