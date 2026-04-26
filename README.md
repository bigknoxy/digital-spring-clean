# 🧹 Digital Spring Clean

> One command. Dramatic results. An intelligent cleanup engine that reclaims gigabytes with a beautiful real-time progress report.

## Quick Start

```bash
cd ~/projects/digital-spring-clean
uv venv && source .venv/bin/activate
uv pip install -e .

# Dry-run scan (safe, no changes)
clean scan

# Actually execute cleanup
clean scan --confirm

# Undo last action
clean undo

# Health summary
clean health
```

## Safety

- **Dry-run by default** — nothing is touched without `--confirm`
- **Undo log** — every action logged to `undo_log.jsonl` before execution
- **Protected paths** — Desktop, Documents, Pictures, Music, Movies are never touched
- **Configurable** — edit `config.toml` to tune thresholds and exclusions

## Development

```bash
uv pip install -e ".[dev]"
python -m pytest tests/ -v
ruff check .
```
