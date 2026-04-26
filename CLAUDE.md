# Digital Spring Clean — Claude Code Project Instructions

## Project Overview
Python 3.12 macOS cleanup tool with Rich TUI, dry-run by default, full undo log.
SAFETY-CRITICAL: this tool deletes files. All tests must use tmp_path or pyfakefs.

## Before Starting Any Work
1. Read `AGENTS.md` — safety rules, workflow, common mistakes.
2. Read `TASKS.md` — atomic task list; work in order.
3. Read `IMPLEMENTATION.md` — detector algorithms, undo semantics, CLI contracts.

## Allowed Shell Commands

```bash
# Package management
uv venv
uv pip install -e ".[dev]"

# Testing (ALWAYS use these — never run clean on real dirs)
python -m pytest tests/ -v --tb=short
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/ -q

# Linting
ruff check .
ruff check --fix .

# CLI (DRY-RUN ONLY — never --confirm in development)
python cmd/clean.py --help
python cmd/clean.py scan --help
python cmd/clean.py health
```

## Code Style

- **Safety annotations**: functions touching filesystem must document `dry_run` behavior
- **No comments** unless the WHY is non-obvious
- **Type annotations** on every public function
- **Pathlib** everywhere — never `os.path`
- **No bare except** — catch `PermissionError`, `OSError` explicitly
- Line length: 100 chars (`ruff` enforces)

## File Structure Rules

```
cmd/               — CLI entrypoints only (click)
core/detectors/    — read-only filesystem scanners (generators)
core/actions/      — write operations (always with undo logging)
core/              — shared utilities (scanner, calculator, safety, config, undo_log)
ui/                — Rich display (no business logic)
tests/unit/        — pure unit tests (tmp_path or pyfakefs)
tests/integration/ — full cycle tests (tmp_path only)
tests/fixtures/    — static structure for test setup
```

## Safety Non-Negotiables

1. Every action function has `dry_run: bool = True` parameter
2. When `dry_run=True`: return immediately, touch nothing, write no undo log
3. Undo log MUST be written BEFORE the destructive operation
4. Protected paths (`~/Desktop`, `~/Documents`, etc.) are NEVER acted upon
5. Every integration test uses `tmp_path` — NEVER real home directory

## Testing Rules

- `pyfakefs` (`fs` fixture) for simple filesystem structure tests
- `tmp_path` for tests that use real tools (git, xxhash)  
- Every action test MUST verify the undo log entry was created
- Every action test MUST verify dry-run leaves filesystem unchanged
- Test filenames: `test_<module_name>.py`

## Learnings Protocol

After completing each task:
```bash
echo "## Completed: TASK-NNN — $(date +%Y-%m-%d)" >> LEARNINGS.md
```

After any bug:
```bash
# Append full learning entry to LEARNINGS.md
```

## Do NOT

- Run `clean scan --confirm` on any real directory during development
- Use `shutil.rmtree()` directly — always use `safe_delete()`
- Skip the undo log for any destructive action
- Create detectors that modify files
- Use `os.remove()`, `os.unlink()` directly in detector code
- Test on `~/projects/` or any real user directory
