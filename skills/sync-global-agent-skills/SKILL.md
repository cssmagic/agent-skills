---
name: sync-global-agent-skills
description: "Use when syncing global agent skill directories, especially linking Claude Code's ~/.claude/skills to shared ~/.agents/skills so Codex, Cursor, and Claude Code use one global skills directory."
---

# Sync Global Agent Skills

## Purpose

Sync global agent skill directories so Claude Code shares the same global skills directory as Codex and Cursor.

The target state is:

- source: `~/.agents/skills`
- target: `~/.claude/skills -> ~/.agents/skills`



## Required Input

No input is required. This skill always links the global Claude Code skills path to the global agent skills path.



## Workflow

Run the bundled script from this skill directory:

```bash
python3 scripts/sync_global_skills.py
```

The operation is idempotent and safe to re-run at any time.



## Defaults

- Missing target parent directory: create it.
- Existing correct `~/.claude/skills` symlink: keep it unchanged.
- Existing `~/.claude/skills` symlink pointing elsewhere: update it and report the previous target.
- Missing source `~/.agents/skills`: stop and report the missing source directory.
- Existing non-symlink `~/.claude/skills`: refuse to overwrite and stop.

Never copy, merge, or delete existing skills automatically.



## Conflict Handling

If the script exits with an error saying the target is a non-symlink directory, it means `~/.claude/skills` already exists as a regular directory. To resolve:

1. Manually copy any skills from `~/.claude/skills/` into `~/.agents/skills/` to consolidate them.
2. Remove the original `~/.claude/skills/` directory.
3. Re-run the script.

This step must be done by the user manually to avoid accidental data loss.



## Reporting

Summarize with:

- source skills directory (`~/.agents/skills`)
- target path (`~/.claude/skills`)
- result: `created_symlink`, `updated_symlink`, or `unchanged`
- previous symlink target if the link was updated
