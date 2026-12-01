---
name: link-as-global-skills
description: Use when developing AI agent skills in a local repository and needing to symlink that repository's skill directories into the global `~/.agents/skills` directory so local agents can discover and use them.
license: MIT
metadata:
  author: cssmagic
---

# Link as Global Skills

## Purpose

Link locally developed skills into `~/.agents/skills`, using each discovered skill directory's name as its global link name.

This skill is for skill developers. Ordinary skill users should normally install skills with the skills CLI instead of using this workflow.



## Required Inputs

Each run needs a start directory.

Choose the start directory in this order:

- If the user provides a directory when invoking the skill, use it as the start directory.
- Otherwise, use the current working directory as the start directory.

Search the start directory and its descendants for files named `SKILL.md`. Each containing directory is a candidate. When one candidate contains another, keep only the outermost candidate. If the start directory itself contains `SKILL.md`, it is the only skill in scope. Directory symlinks encountered during traversal are skipped.

If the current conversation has no corresponding workspace and the user did not provide a start directory, ask the user for the start directory before running the script.

If no `SKILL.md` file is found under the start directory, ask the user for a different start directory before running the script again.



## Defaults

- Target directory: `~/.agents/skills`
- Existing symlink targets: update them to point at the current source directories
- Existing non-symlink targets: refuse to overwrite and stop
- Missing target directory: create it

Never delete source directories or target entries.



## Workflow

Run the bundled script by its path from the desired start directory. For example, when this skill lives in `~/.agents/skills`, running the following command searches the current working directory.

```bash
python3 ~/.agents/skills/link-as-global-skills/scripts/link_as_global_skills.py
```

To specify a start directory, pass it as the first argument.

```bash
python3 ~/.agents/skills/link-as-global-skills/scripts/link_as_global_skills.py "/absolute/path/to/start"
```

To select another target directory, use `--target-dir`.

```bash
python3 ~/.agents/skills/link-as-global-skills/scripts/link_as_global_skills.py "/absolute/path/to/start" --target-dir "/absolute/path/to/target/skills"
```

The script performs preflight checks before linking:

- start path exists and is a directory
- a `SKILL.md` file is found at or under the start path
- selected skill directory names are unique, ignoring case
- target path is not an existing file
- each existing mapped target is either absent or a symlink



## Reporting

Report the start and target directories and the total skill count. Then show `Created symlinks`, `Updated symlinks`, and `Unchanged symlinks` in that order. Print each group's count followed by its skill directory names in alphabetical order, one bullet per name. Show a count of zero for empty groups.

If skill names collide, report the conflicting source paths so the user can rename a directory or narrow the search.

If the script refuses to overwrite an existing non-symlink target, report that path and ask the user how they want to handle it.
