# AGENTS.md — Digital Spring Clean

> Instructions for all AI coding agents working on this project.
> Read this file **before** reading any other file.

---

## Project at a Glance

| Item | Value |
|------|-------|
| Language | Python 3.12+ |
| Package manager | `uv` |
| Test runner | `pytest` + `pyfakefs` |
| Linter | `ruff` |
| TUI | `Rich` (Live display) |
| CLI | `click` |
| Platform | macOS (primary), Linux (CI) |

---

## Golden Rule

**Never mark a task complete unless its verification command exits 0.**
If verification fails: fix, re-run, then proceed. Do not skip.

**SAFETY CRITICAL: This tool deletes files.**
- All destructive tests MUST use `tmp_path` fixtures or `pyfakefs`
- NEVER run cleanup operations on real directories during testing
- NEVER delete anything outside `/tmp/` in tests

---

## Workflow Protocol

1. Read `TASKS.md` — single source of truth for build order.
2. Execute tasks **sequentially** (TASK-001 → TASK-015).
3. For each task:
   a. Read the full task before writing any code.
   b. Execute every step in order.
   c. Run the `### Verification` command.
   d. Pass → move on. Fail → fix and re-run.
4. After every 3 tasks, run:
   ```bash
   cd ~/projects/digital-spring-clean && source .venv/bin/activate
   python -m pytest tests/ -q --tb=short
   ```
5. After every bug fix, record in `LEARNINGS.md`.

---

## Environment Setup

```bash
cd ~/projects/digital-spring-clean
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
```

---

## Task Tracking Rules

- Before starting: write `## In Progress: TASK-NNN` in `LEARNINGS.md`.
- After completing: update to `## Completed: TASK-NNN`.
- After a bug fix: write a full learning entry.

---

## Code Standards

### Safety First
- Every destructive function (`safe_delete`, `safe_truncate`, `safe_archive`) must:
  1. Accept a `dry_run: bool` parameter
  2. Return early without touching the filesystem when `dry_run=True`
  3. Write to `undo_log.jsonl` BEFORE executing when `dry_run=False`
- The undo log must be append-only — never overwrite, never truncate

### Python Style
- `ruff check .` must pass with zero warnings
- Line length: 100 chars
- Type annotations on every public function
- Use `pathlib.Path` — never `os.path`
- No bare `except:` clauses

### Testing Rules
- NEVER test on real filesystem paths outside `/tmp/`
- Use `pytest`'s `tmp_path` fixture for all filesystem tests
- Use `pyfakefs` (`fs` fixture) for complex filesystem mocking
- Test the undo log: every destructive action test must verify a record was written
- Test dry-run: every destructive action test must verify dry-run leaves filesystem unchanged

### Detector Rules
- Every detector must be a generator (`Iterator[Finding]`)
- Every detector must be idempotent (running twice gives same results)
- Every detector must handle `PermissionError` and `OSError` gracefully (skip, don't crash)
- Detectors must NOT modify the filesystem

---

## Common Mistakes — Read Before Coding

1. **Not checking file size before yielding**: Always check `size >= min_size` before creating a Finding.
2. **Following symlinks**: Use `is_symlink()` check — never follow symlinks in detectors.
3. **Recursive node_modules**: `node_modules` contains millions of tiny files. Always `continue` (don't recurse into it) after yielding its Finding.
4. **xxhash chunk size**: Use `CHUNK_SIZE = 65536` (64 KB). Smaller chunks are slower, larger cause memory issues on huge files.
5. **pyfakefs and xxhash**: `xxhash` may not work inside pyfakefs. For duplicate detection tests, use real `tmp_path` instead.
6. **Undo log path**: The undo log path must be passed explicitly to all action functions — don't use a global.
7. **Rich Live conflicts**: Do not nest `with Live()` inside another `with Live()` — it causes display corruption.
8. **Download age calculation**: Use both `st_mtime` AND `st_ctime` for age detection (use the max). `st_ctime` changes on metadata updates.
9. **Docker detector on CI**: Docker may not be available in CI. Gate docker detection with `shutil.which('docker')`.
10. **Protected path check**: Always call `is_protected()` before executing any action.

---

## Learnings System

Append to `LEARNINGS.md` for every non-trivial discovery:

```markdown
## Learning NNN — YYYY-MM-DD: TASK-NNN — <title>
**Problem:** What went wrong
**Root cause:** Why
**Fix:** What you did
**Prevention:** Rule to follow next time
```

---

## Verification Quick Reference

```bash
source .venv/bin/activate

# Tests
python -m pytest tests/ -v --tb=short
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v

# Lint
ruff check .

# CLI smoke test (DRY RUN — safe)
python cmd/clean.py scan --config config.toml    # always dry-run

# NEVER run with --confirm on real dirs during development
```

---

## Definition of Done

- [ ] All 15 tasks in `TASKS.md` verified (exit 0)
- [ ] `python -m pytest tests/ -v` shows 0 failed
- [ ] `ruff check .` shows 0 issues
- [ ] `python cmd/clean.py scan` (dry-run) completes without crash
- [ ] `python cmd/clean.py health` works
- [ ] `python cmd/clean.py undo --latest 1` handles empty undo log gracefully
- [ ] `LEARNINGS.md` populated with any discoveries
