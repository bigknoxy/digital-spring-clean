# Starting Prompt — Digital Spring Clean

> Paste this entire prompt into Claude Code (or your coding tool) to begin execution.

---

## Prompt

You are implementing the **digital-spring-clean** project from scratch. This is a Python 3.12 macOS disk cleanup tool with a Rich TUI, dry-run by default, and a full undo log system.

**Your working directory is:** `~/projects/digital-spring-clean`

⚠️ **SAFETY WARNING:** This tool deletes files. All tests MUST use `tmp_path` or `pyfakefs`. NEVER run cleanup with `--confirm` on real directories during development.

**Read these files FIRST, in this exact order, before writing any code:**
1. `AGENTS.md` — safety rules, workflow, common mistakes
2. `CLAUDE.md` — allowed commands, code standards, safety non-negotiables
3. `PLAN.md` — architecture, cleanup tiers, UX flow
4. `IMPLEMENTATION.md` — detector algorithms, undo semantics, CLI contracts, testing
5. `TASKS.md` — the atomic task list you will execute

**Your mission:** Work through `TASKS.md` from TASK-001 to TASK-015, completing each task fully before moving to the next.

**Task execution protocol (MANDATORY):**
1. Read the full task before writing any code
2. Execute every step in the exact order written
3. Run the `### Verification` command at the end of each task
4. If verification exits 0 → move to the next task
5. If verification fails → debug, fix, re-run, then proceed
6. NEVER skip a verification step
7. NEVER mark a task as done without a passing verification

**After completing each task:**
- Append a completion note to `LEARNINGS.md`
- If you encountered a bug or surprise, write a full learning entry

**After every 3 tasks, run the full test suite:**
```bash
cd ~/projects/digital-spring-clean && source .venv/bin/activate
python -m pytest tests/ -q --tb=short
```
All tests must pass before continuing.

**Safety checks before running ANY cleanup code:**
- Verify `dry_run=True` is the default
- Verify `is_protected()` is called before any action
- Verify undo log is written BEFORE the destructive operation

**The project is complete when:**
- All 15 tasks verified ✓
- `python -m pytest tests/ -v` shows 0 failed
- `ruff check .` shows 0 issues
- `python cmd/clean.py scan` (dry-run, no --confirm) completes without crash
- `python cmd/clean.py health` works
- `python cmd/clean.py undo --latest 1` handles empty undo log gracefully

Begin by reading `AGENTS.md`, then `TASKS.md`, then start TASK-001.
