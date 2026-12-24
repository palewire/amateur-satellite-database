# Agent Guide

This repository mirrors two public amateur satellite databases (JE9PEL and
SatNOGS) as clean CSV and JSON files. It is a set of scripts and data, not a
Python package, and it is not released to PyPI.

## Repository Structure

- `src/download.py`: Click command line tool with two commands, `satnogs` and `je9pel`.
- `data/`: The published CSV and JSON files. Written only by the scheduled ETL workflow.
- `tests/`: Tests. They never touch the network.
- `.github/workflows/etl.yaml`: Scheduled job (every 12 hours) that downloads fresh data and commits it to `main`.
- `.github/workflows/continuous-deployment.yaml`: Checks and tests on pushes and pull requests. Publishes nothing.
- `pyproject.toml`: Dependencies (uv dependency groups) and tool settings. `uv.lock` pins them.
- `Makefile`: Common development commands.

## Do not touch

- Never edit files in `data/` by hand or in a pull request. The ETL workflow owns them.
- Never change the ETL schedule, its commit step, or what it downloads without a person's approval. A merge to `main` changes what the next scheduled run executes, so ask first.
- Never dispatch the ETL workflow while testing. Run the downloader only against a temporary folder.
- Never commit `.env` files or credentials.

## Development Workflow

```sh
make bootstrap   # Install locked dependencies
make check       # Fast, non-mutating lint, format, type, dependency and workflow checks
make verify      # Checks plus tests
make test        # Tests only
```

Use `make fix` or `make format` only when changes to source files are intended.
`make hooks` may also modify files. The pre-commit hooks skip `data/`.

Python 3.11 to 3.14 are supported. CI tests all four. The ETL job runs on 3.14.

### Lint and type suppressions

`make check` includes `make suppression-check`, which compares every `# noqa`,
`# ty: ignore[...]` and `# type: ignore` comment with
`scripts/suppression_baseline.json`. Never add a suppression just to pass a
check. Fix the code first. If one is truly needed, name the rule and give the
reason, and get a reviewer to agree before updating the baseline with
`uv run python scripts/check_suppression_inventory.py --write-baseline --allow-growth`.
Prefer a per-file ignore with a reason in `pyproject.toml`.

### Agent skills

Skills live in `.github/skills/<name>/SKILL.md`. Run `make link-skills` (part of
`make bootstrap`) so Claude Code finds them. `tests/test_skills.py` checks the
layout.

## Worktrees and Parallel Agents

Start new work from the remote copy of `main`:

```sh
git fetch origin main
git worktree add -b my-branch ../my-repo-my-branch origin/main
cd ../my-repo-my-branch
make bootstrap
```

Never branch from local `main`. Edit only the current checkout. Do not run
`git stash`, `git reset`, `git clean`, or `git checkout -- .` in a checkout that
another session may be using. Give each agent its own worktree. After a pull
request merges, remove its worktree and branch (`make prune-worktrees`).

## Change Guidelines

- Write Google-style docstrings for every function, including private ones, with `Args`, `Returns` and `Raises` where they apply.
- Use short type hints (`list`, `X | None`).
- Keep code, tests and docs in step. Add tests under `tests/` when logic changes, and mock all network calls.
