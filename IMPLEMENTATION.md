# Digital Spring Clean — Implementation Details

> Implementation appendix for Digital Spring Clean. Contains concrete detector algorithms, undo/restore semantics, CLI contracts, testing, CI, safety, performance budgets, and observability.

---

## 1. High-Level Modules & Interfaces

Project layout (implementation-focused):

```
cmd/clean.py            # CLI entrypoint (click)
core/
  scanner.py           # Filesystem scanner (du-style)
  detectors/
    cache_detector.py
    duplicate_detector.py
    log_detector.py
    download_detector.py
    docker_detector.py
    brew_detector.py
    xcode_detector.py
    general_detector.py
  actions/
    delete.py
    compress.py
    truncate.py
    archive.py
  calculator.py        # size math, projections
  safety.py            # whitelist, thresholds, confirmation
ui/
  live_display.py      # Rich Live display
  progress.py
  report.py
config.toml
undo_log.jsonl         # Append-only JSONL for undo operations
pyproject.toml
```

Core interfaces (Python types):

```python
@dataclass
class Finding:
    id: str             # stable id: sha256(path + detector)
    path: Path
    size_bytes: int
    category: str       # e.g., 'node_modules', 'duplicate', 'log'
    risk: Literal['none','low','medium','high']
    action_hint: str    # e.g., 'delete', 'compress', 'archive', 'truncate'
    metadata: dict      # detector-specific (hashes, ages, owners)

class Scanner:
    def scan_paths(self, paths: list[Path]) -> Iterator[Finding]: ...

class ActionRunner:
    def plan_actions(self, findings: list[Finding], policy: Policy) -> Plan: ...
    def execute_plan(self, plan: Plan) -> ExecutionReport: ...
    def undo_last(self) -> UndoReport: ...
```

---

## 2. Detector Algorithms (Design + Pseudocode)

All detectors must be idempotent, fast, and safe by default (report-only). Each detector returns a list of Findings.

### 2.1 Cache Detector (node/npm/pnpm/yarn, .cache, __pycache__)

- Detection rule: directories named `node_modules`, `.cache`, `__pycache__`, `.parcel-cache`, `.next/cache` etc.
- Additional heuristics:
  - If `node_modules` located inside a path that contains `package.json` in same or parent directories → mark as "project-local" (higher risk to delete).
  - If `node_modules` path does not have a package.json in parent tree within 4 levels, mark as "orphan" (safe to delete).
- Size calculation: sum of st_blocks * 512 or pathlib.rstat().st_size for files.
- Risk: orphan → none; project-local → low/medium (requires interactive approval).

Pseudocode:
```
for dir in walk(root):
    if dir.name in CACHE_DIRS:
        size = du(dir)
        parent_manifest = find_manifest(dir, max_levels=4)
        risk = 'none' if parent_manifest is None else 'low'
        yield Finding(id=sha(dir), path=dir, size_bytes=size, category='cache', risk=risk)
```

### 2.2 Duplicate Detector (xxhash chunk compare)

Goal: find identical content files and present dedup candidates.

Algorithm:
1. Gather candidate files > MIN_SIZE (default 1 KB) and not in ignore list.
2. Compute fast 64-bit rolling hash (xxhash64) of first 8KB to partition.
3. For each partition, compute full-file hash (xxhash64) in streaming/chunked fashion.
4. Group identical hashes; for groups with size > 1, create Findings per duplicate (keep heuristics: keep newest, or in repo with .git)

Safety:
- By default, duplicate detector only suggests `link` (hardlink or symlink) or `archive` action. Deletion requires explicit user confirmation.

### 2.3 Log Detector (large logs)

- Detect files in common log dirs and by extension (.log, .txt) with size > LOG_TRUNCATE_THRESHOLD (configurable, default 10MB).
- Action: truncate to `KEEP_LOG_BYTES` (default 1MB) or compress (gzip) older logs.
- Safety: never delete logs unless user opts-in. Always keep 1 compressed backup in archive.

### 2.4 Downloads Detector

- Find files under `~/Downloads` older than `N` days (default 30d) and not modified in last `MODIFIED_GRACE` (default 7d).
- Exclude active downloads by pattern (.crdownload, .partial etc.).
- Action: archive (move to `~/Archive/Downloads/YYYY-MM-DD/`) or delete.

### 2.5 Docker Detector

- Use `docker` CLI:
  - `docker images -f "dangling=true"` for dangling images
  - `docker ps -a --filter status=exited` for stopped containers
- Actions: `docker image prune -a --filter "until=72h"` in safe mode or offer preview of reclaimed space.

### 2.6 Xcode & DerivedData Detector

- Target dirs: `~/Library/Developer/Xcode/DerivedData/`, `~/Library/Developer/CoreSimulator/Devices/`
- Compute per-simulator size. For DerivedData, older than `N` days (default 30d) → safe to delete.
- Option: offer selective deletion by simulator device or only clear `Build/Products` and `Index.noindex`.

---

## 3. Actions & Undo Semantics

Primary requirement: every destructive action must be logged to `undo_log.jsonl` BEFORE executing. The undo log is append-only and structured.

Undo-log JSONL schema (one JSON per line):
```json
{
  "action_id": "uuid4",
  "timestamp": "2024-04-24T...Z",
  "action": "delete|move|truncate|compress",
  "paths": ["/path/to/target"],
  "backup_path": "/path/to/backup/or/archive.zip",   
  "size_bytes": 12345,
  "user": "joshua",
  "cwd": "/Users/joshua",
  "reason": "node_modules orphan detector",
  "confirm": true
}
```

Undo behavior:
- For `delete`: if `backup_path` exists (archive), `undo` restores from archive and re-creates files with original metadata where possible (mtime, mode). If no archive, the undo is irreversible; warn user and mark as permanent.
- For `truncate`: undo attempts to restore truncated content from backup copy created prior to truncate.
- For `move` (archive): `undo` moves files back to original location and verifies permissions.

CLI command:
- `clean.py undo --latest N` will read the last N actions from undo_log.jsonl and attempt to reverse them in reverse chronological order.
- Each undo step is idempotent and tested for collision (if target path exists, write to `path.restore_<timestamp>` and warn).

---

## 4. Safety & Configuration

Default behavior:
- Dry-run by default. No destructive changes without `--confirm`.
- Respect explicit exclusions in `config.toml`.
- Never touch user directories: Desktop, Documents, Pictures, Music, Movies by default.
- Provide `--safe-mode` (only Tier 1 quick wins allowed).

config.toml example:
```toml
[scan]
paths = ["~/"]
exclude = ["~/Documents/**", "~/Pictures/**"]
max_scan_depth = 10

[policy]
allow_delete_orphan_node_modules = false
downloads_age_days = 30
log_truncate_bytes = 1_000_000
min_duplicate_size = 1024

[archive]
enabled = true
archive_dir = "~/SpringCleanArchives"
compression = "zip"  # or tar.gz
```

Verification & Safety Checklist before executing actions:
1. Show a summarized list grouped by action and risk
2. Show estimated total reclaim size
3. Ask user to confirm with an explicit phrase `CONFIRM CLEAN` if total reclaimed > threshold (configurable)
4. Option to run interactive selection per category

---

## 5. CLI & UX Contracts (cmd/clean.py)

Commands (click):
- `clean.py scan [--paths ...] [--json-output path]` → prints findings, writes JSON if requested
- `clean.py plan --from-scan scan.json --policy config.toml` → produces a Plan (YAML/JSON)
- `clean.py execute --plan plan.json [--confirm] [--dry-run]` → execute actions
- `clean.py undo --latest 1` → undo last action
- `clean.py schedule --weekly` → writes a LaunchAgent (macOS) or `cron` entry (linux)
- `clean.py config --init` → create config.toml

Interactive UI:
- Use Rich Live to show scanning progress, top offenders, and interactive approval prompts.
- Provide keyboard shortcuts: `A` (apply all safe), `S` (skip risky), `I` (inspect), `Q` (quit)

---

## 6. Testing Strategy

Unit Tests (pytest):
- `tests/unit/test_detectors.py` — small directory fixtures for node_modules, cache, logs, duplicates
- `tests/unit/test_actions.py` — mocked filesystem (pyfakefs) to assert delete/move/archive behaviors and undo logging
- `tests/unit/test_undo.py` — create sample undo_log and verify undo restores files and metadata
- `tests/unit/test_config.py` — validate config parsing and defaulting

Integration Tests:
- `tests/integration/test_scan_execute_cycle.py` — on a temp directory with composed fixtures, run full scan → plan → execute in dry-run then actual with `--confirm` and validate expected files are moved to archive and log entries exist
- `tests/integration/test_docker_detector.py` — if `docker` available in CI, create a dangling image and verify detection (optional; skip if not available)

E2E tests (optional manual):
- Run on a disposable VM or container with larger datasets to observe performance and safety.

Coverage targets:
- Core detectors 90%+, actions 95%+, UI 60% (visual smoke tests)

---

## 7. CI/CD (`.github/workflows/ci.yml`)

```yaml
name: Digital-Spring-Clean CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: python -m pip install -r requirements-dev.txt
      - run: pytest -q
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m pip install ruff
      - run: ruff check .
```

Notes: Docker detector tests may be gated behind a `DOCKER_AVAILABLE` matrix variable.

---

## 8. Performance Budgets & Profiling

Targets:
- Scan 100GB home directory (macOS typical dev) in < 30s (multi-threaded I/O)
- Duplicate detection: preliminary partitioning pass streaming metadata < 10s per 100k files
- UI live update latency < 100ms per progress tick

Profiling hints:
- Use `os.scandir()` and file descriptor reuse to maximize speed
- Parallelize detectors across worker threads/processes with an I/O-limited pool
- Use a memory-mapped index for dedup candidate lists when > 100k files

---

## 9. Observability & Logging

- Structured JSONL logs at `~/.cache/digital-spring-clean/log.jsonl`:
  - Level, timestamp, module, message, context
- Metrics exported to Prometheus textfile for optional scrape (local agent): scan duration, files scanned, findings count, actions executed
- Health endpoint (optional): `clean.py health` summarizes last run, total reclaimed, errors

---

## 10. Security & Permissions

- Always check file ownership and permissions before deleting. Warn and require `--force` if files owned by other users.
- For system-level cleanups requiring elevated permissions (brew, docker system prune), clearly request `sudo` and show exact command. Prefer to call `docker` or `brew` CLIs rather than modifying system files directly.
- Archive files should be stored with restricted permissions (600) unless configured.

---

## 11. Packaging & Distribution

- Package as a Python package with console entry point `clean`.
- Provide prebuilt macOS release with `pyinstaller` if desired.
- Homebrew tap in future for convenient install.

---

## 12. Next Immediate Implementation Tasks
1. Implement `scanner.py` using `os.scandir()` with configurable thread pool.
2. Implement `cache_detector.py`, `log_detector.py`, and `duplicate_detector.py` (fast partition + chunked hash).
3. Implement `actions/delete.py` with undo_log append-before-delete semantics and an `undo` CLI.
4. Build Rich live UI scaffold and integrate scanner progress events.
5. Add robust tests using `pyfakefs` and small fixtures.

---

End of Digital Spring Clean Implementation Details
