# Digital Spring Clean — Atomic Task List

> Every task is self-contained. Read it fully, execute each step exactly,
> run the verification command, and only proceed when it passes.
> Small models: do NOT skip verifications. Fix failures before continuing.

Reference docs:
- `PLAN.md` — architecture, cleanup tiers, UX flow
- `IMPLEMENTATION.md` — detector algorithms, undo semantics, CLI contracts, testing

---

## TASK-001: Initialize Python project with uv

**Depends on:** nothing
**Files created:** `pyproject.toml`, `.python-version`, `.gitignore`

### Steps

```bash
cd ~/projects/digital-spring-clean
uv init --name digital-spring-clean --python 3.12
```

Replace generated `pyproject.toml` with:
```toml
[project]
name = "digital-spring-clean"
version = "0.1.0"
description = "Intelligent macOS cleanup engine with live TUI progress"
requires-python = ">=3.12"
dependencies = [
    "rich>=13.7.0",
    "click>=8.1.0",
    "psutil>=5.9.0",
    "xxhash>=3.4.0",
    "tomli>=2.0.1",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.1.0",
    "pytest-cov>=5.0.0",
    "pyfakefs>=5.3.0",
    "ruff>=0.4.0",
]

[project.scripts]
clean = "cmd.clean:cli"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]
```

Create `.python-version`:
```
3.12
```

Create `.gitignore`:
```
.venv/
__pycache__/
*.pyc
undo_log.jsonl
*.db
.coverage
dist/
*.egg-info/
.mypy_cache/
.ruff_cache/
SpringCleanArchives/
```

### Verification
```bash
cd ~/projects/digital-spring-clean
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
python -c "import rich, click, psutil, xxhash; print('OK')"
```
**Done when:** prints `OK`.

---

## TASK-002: Create full directory skeleton

**Depends on:** TASK-001
**Files created:** all packages + `__init__.py` files

### Steps

```bash
cd ~/projects/digital-spring-clean
mkdir -p cmd
mkdir -p core/detectors
mkdir -p core/actions
mkdir -p ui
mkdir -p tests/unit
mkdir -p tests/integration
mkdir -p tests/fixtures/fake_home/projects/my_app
mkdir -p tests/fixtures/fake_home/projects/old_app
mkdir -p tests/fixtures/fake_home/Downloads
mkdir -p tests/fixtures/fake_home/Library/Caches
mkdir -p .github/workflows

touch cmd/__init__.py
touch core/__init__.py core/detectors/__init__.py core/actions/__init__.py
touch ui/__init__.py
touch tests/__init__.py tests/unit/__init__.py tests/integration/__init__.py
```

Create `tests/conftest.py`:
```python
import pytest
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FAKE_HOME = FIXTURES_DIR / "fake_home"
```

### Verification
```bash
cd ~/projects/digital-spring-clean
python -c "
from pathlib import Path
required = [
    'cmd/__init__.py', 'core/__init__.py', 'core/detectors/__init__.py',
    'core/actions/__init__.py', 'ui/__init__.py', 'tests/conftest.py',
    'tests/fixtures/fake_home/projects/my_app',
    'tests/fixtures/fake_home/Downloads',
]
for p in required:
    assert Path(p).exists(), f'Missing: {p}'
print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-003: Create config.toml and config parser

**Depends on:** TASK-002
**Files created:** `config.toml`, `core/config.py`

### Steps

Create `config.toml`:
```toml
[scan]
# Paths to scan. Default is home directory.
paths = ["~/"]
# Glob patterns to never touch
exclude = ["~/Documents/**", "~/Pictures/**", "~/Music/**", "~/Movies/**", "~/Desktop/**"]
max_scan_depth = 10

[policy]
# Tier 1: always safe
allow_delete_orphan_node_modules = true
allow_delete_pycache = true
allow_empty_trash = true
allow_docker_cleanup = true

# Tier 2: configurable
downloads_age_days = 30
log_truncate_bytes = 1_000_000       # 1 MB: keep this much of each log
min_file_size_bytes = 102_400        # 100 KB: don't bother with smaller files
min_duplicate_size_bytes = 1024      # 1 KB: min size for duplicate detection

# Tier 3: must be enabled explicitly
allow_aggressive = false

[archive]
enabled = true
archive_dir = "~/SpringCleanArchives"
compression = "zip"

[ui]
# How often to refresh progress display (times per second)
refresh_rate = 10
```

Create `core/config.py`:
```python
from pathlib import Path
from dataclasses import dataclass, field
import tomllib


@dataclass
class ScanConfig:
    paths: list[str] = field(default_factory=lambda: ["~/"])
    exclude: list[str] = field(default_factory=lambda: [
        "~/Documents/**", "~/Pictures/**", "~/Music/**", "~/Movies/**", "~/Desktop/**"
    ])
    max_scan_depth: int = 10


@dataclass
class PolicyConfig:
    allow_delete_orphan_node_modules: bool = True
    allow_delete_pycache: bool = True
    allow_empty_trash: bool = True
    allow_docker_cleanup: bool = True
    downloads_age_days: int = 30
    log_truncate_bytes: int = 1_000_000
    min_file_size_bytes: int = 102_400
    min_duplicate_size_bytes: int = 1024
    allow_aggressive: bool = False


@dataclass
class ArchiveConfig:
    enabled: bool = True
    archive_dir: str = "~/SpringCleanArchives"
    compression: str = "zip"


@dataclass
class AppConfig:
    scan: ScanConfig = field(default_factory=ScanConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    archive: ArchiveConfig = field(default_factory=ArchiveConfig)

    @classmethod
    def from_toml(cls, path: Path = Path("config.toml")) -> "AppConfig":
        if not path.exists():
            return cls()
        with open(path, "rb") as f:
            data = tomllib.load(f)
        cfg = cls()
        if "scan" in data:
            for k, v in data["scan"].items():
                if hasattr(cfg.scan, k):
                    setattr(cfg.scan, k, v)
        if "policy" in data:
            for k, v in data["policy"].items():
                if hasattr(cfg.policy, k):
                    setattr(cfg.policy, k, v)
        if "archive" in data:
            for k, v in data["archive"].items():
                if hasattr(cfg.archive, k):
                    setattr(cfg.archive, k, v)
        return cfg
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from core.config import AppConfig
cfg = AppConfig.from_toml()
assert cfg.policy.downloads_age_days == 30
assert cfg.archive.compression == 'zip'
print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-004: Define the core data models (Finding, Plan, ExecutionReport)

**Depends on:** TASK-002
**Files created:** `core/models.py`

### Steps

Create `core/models.py`:
```python
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
import uuid


@dataclass
class Finding:
    """One item that the scanner identified as reclaimable."""
    id: str
    path: Path
    size_bytes: int
    category: str          # e.g. 'node_modules', 'pycache', 'duplicate', 'log', 'download'
    risk: Literal["none", "low", "medium", "high"]
    action_hint: Literal["delete", "compress", "truncate", "archive", "link"]
    metadata: dict = field(default_factory=dict)

    @property
    def size_mb(self) -> float:
        return round(self.size_bytes / 1024 / 1024, 2)

    @property
    def size_gb(self) -> float:
        return round(self.size_bytes / 1024 / 1024 / 1024, 3)

    @staticmethod
    def make_id(path: Path, category: str) -> str:
        import hashlib
        return hashlib.sha256(f"{path}{category}".encode()).hexdigest()[:16]


@dataclass
class ActionEntry:
    """A planned action on a Finding."""
    finding: Finding
    action: Literal["delete", "compress", "truncate", "archive", "skip"]


@dataclass
class Plan:
    """A set of approved actions ready to execute."""
    entries: list[ActionEntry] = field(default_factory=list)

    @property
    def total_size_bytes(self) -> int:
        return sum(e.finding.size_bytes for e in self.entries if e.action != "skip")

    @property
    def action_count(self) -> int:
        return sum(1 for e in self.entries if e.action != "skip")


@dataclass
class UndoRecord:
    """Written to undo_log.jsonl BEFORE each destructive action."""
    action_id: str
    timestamp: str
    action: str
    paths: list[str]
    backup_path: str | None
    size_bytes: int
    reason: str
    confirm: bool = True

    def to_json_line(self) -> str:
        import json
        return json.dumps({
            "action_id": self.action_id,
            "timestamp": self.timestamp,
            "action": self.action,
            "paths": self.paths,
            "backup_path": self.backup_path,
            "size_bytes": self.size_bytes,
            "reason": self.reason,
            "confirm": self.confirm,
        })


@dataclass
class ExecutionReport:
    deleted_count: int = 0
    archived_count: int = 0
    truncated_count: int = 0
    skipped_count: int = 0
    bytes_reclaimed: int = 0
    errors: list[str] = field(default_factory=list)
    elapsed_seconds: float = 0.0

    @property
    def mb_reclaimed(self) -> float:
        return round(self.bytes_reclaimed / 1024 / 1024, 2)
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from core.models import Finding, Plan, ActionEntry, UndoRecord
from pathlib import Path

f = Finding(
    id=Finding.make_id(Path('/tmp/node_modules'), 'node_modules'),
    path=Path('/tmp/node_modules'),
    size_bytes=5_000_000_000,
    category='node_modules',
    risk='none',
    action_hint='delete',
)
assert f.size_gb > 4.0
entry = ActionEntry(finding=f, action='delete')
plan = Plan(entries=[entry])
assert plan.total_size_bytes == 5_000_000_000

ur = UndoRecord(
    action_id='abc', timestamp='now', action='delete',
    paths=['/tmp/node_modules'], backup_path=None,
    size_bytes=5000, reason='test'
)
line = ur.to_json_line()
assert 'action_id' in line
print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-005: Implement the filesystem scanner (core/scanner.py)

**Depends on:** TASK-004
**Files created:** `core/scanner.py`

### Steps

Create `core/scanner.py`:
```python
import os
from pathlib import Path
from typing import Iterator, Callable

from core.models import Finding


# Protected paths — never scan deeper into these
PROTECTED_PATHS = {
    "Desktop", "Documents", "Pictures", "Music", "Movies",
    ".ssh", ".gnupg",
}

# Directories to skip entirely when recursing
SKIP_DIRS = {".git", ".svn", ".hg"}


def dir_size(path: Path) -> int:
    """Return total size in bytes of a directory tree using os.scandir for speed."""
    total = 0
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                    elif entry.is_dir(follow_symlinks=False):
                        total += dir_size(Path(entry.path))
                except (PermissionError, OSError):
                    pass
    except (PermissionError, OSError):
        pass
    return total


def file_size(path: Path) -> int:
    """Return size in bytes of a single file."""
    try:
        return path.stat().st_size
    except (PermissionError, OSError):
        return 0


def walk_filesystem(
    roots: list[Path],
    max_depth: int = 10,
    exclude_patterns: list[str] | None = None,
    on_progress: Callable[[Path], None] | None = None,
) -> Iterator[Path]:
    """
    Yield all file paths under roots.
    Skips protected and excluded paths.
    """
    import fnmatch

    def _should_exclude(p: Path) -> bool:
        if p.name in PROTECTED_PATHS:
            return True
        if exclude_patterns:
            path_str = str(p)
            for pattern in exclude_patterns:
                if fnmatch.fnmatch(path_str, pattern.replace("~", str(Path.home()))):
                    return True
        return False

    def _walk(path: Path, depth: int) -> Iterator[Path]:
        if depth > max_depth:
            return
        try:
            with os.scandir(path) as it:
                for entry in it:
                    p = Path(entry.path)
                    if _should_exclude(p):
                        continue
                    if entry.is_file(follow_symlinks=False):
                        if on_progress:
                            on_progress(p)
                        yield p
                    elif entry.is_dir(follow_symlinks=False) and entry.name not in SKIP_DIRS:
                        yield from _walk(p, depth + 1)
        except (PermissionError, OSError):
            pass

    for root in roots:
        root = root.expanduser().resolve()
        if root.exists():
            yield from _walk(root, 0)
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from core.scanner import walk_filesystem, dir_size
from pathlib import Path
from tests.conftest import FAKE_HOME

# Create some files in the fake home
import os
(FAKE_HOME / 'projects' / 'my_app').mkdir(parents=True, exist_ok=True)
test_file = FAKE_HOME / 'projects' / 'my_app' / 'index.py'
test_file.write_text('x = 1')

files = list(walk_filesystem([FAKE_HOME], max_depth=5))
assert len(files) >= 1, f'Expected files, got {len(files)}'

size = dir_size(FAKE_HOME)
assert size >= 5  # at least the 5 bytes from index.py
print(f'Found {len(files)} files, total {size} bytes. OK')
"
```
**Done when:** prints `Found N files, total N bytes. OK`.

---

## TASK-006: Implement cache_detector.py

**Depends on:** TASK-005
**Files created:** `core/detectors/cache_detector.py`

### Steps

Create `core/detectors/cache_detector.py`:
```python
from pathlib import Path
from typing import Iterator

from core.models import Finding
from core.scanner import dir_size

# Directory names that are always safe to delete
ZERO_RISK_CACHE_DIRS = {
    "__pycache__", ".pyc_cache", ".ruff_cache", ".mypy_cache",
    ".parcel-cache", ".turbo", ".next/cache", ".nuxt",
    ".pytest_cache", ".tox",
}

# npm/yarn/pnpm cache directories (global, not project-local)
NPM_GLOBAL_CACHE_NAMES = {
    ".npm", ".yarn", ".pnpm-store", ".pnpm",
}

# node_modules — need to check for parent package.json
NODE_MODULES = "node_modules"


def _has_package_json(path: Path, max_levels: int = 4) -> bool:
    """Check if any parent up to max_levels has a package.json."""
    current = path.parent
    for _ in range(max_levels):
        if (current / "package.json").exists():
            return True
        parent = current.parent
        if parent == current:
            break
        current = parent
    return False


def detect_caches(root: Path, policy=None) -> Iterator[Finding]:
    """
    Walk root and yield Findings for cache directories.
    Skips symlinks and unreadable directories.
    """
    min_size = policy.min_file_size_bytes if policy else 102_400

    def _walk(path: Path, depth: int) -> Iterator[Finding]:
        if depth > 8:
            return
        try:
            for entry in path.iterdir():
                if not entry.is_dir() or entry.is_symlink():
                    continue

                # Zero-risk caches
                if entry.name in ZERO_RISK_CACHE_DIRS:
                    size = dir_size(entry)
                    if size >= min_size:
                        yield Finding(
                            id=Finding.make_id(entry, "pycache"),
                            path=entry,
                            size_bytes=size,
                            category="pycache",
                            risk="none",
                            action_hint="delete",
                            metadata={"dir_name": entry.name},
                        )
                    continue  # don't recurse into cache dirs

                # Global npm/yarn/pnpm caches (in home dir)
                if entry.name in NPM_GLOBAL_CACHE_NAMES:
                    size = dir_size(entry)
                    if size >= min_size:
                        yield Finding(
                            id=Finding.make_id(entry, "npm_cache"),
                            path=entry,
                            size_bytes=size,
                            category="npm_global_cache",
                            risk="none",
                            action_hint="delete",
                            metadata={"dir_name": entry.name},
                        )
                    continue

                # node_modules — check orphan vs project-local
                if entry.name == NODE_MODULES:
                    size = dir_size(entry)
                    if size < min_size:
                        continue
                    has_pkg = _has_package_json(entry)
                    yield Finding(
                        id=Finding.make_id(entry, "node_modules"),
                        path=entry,
                        size_bytes=size,
                        category="node_modules",
                        risk="none" if not has_pkg else "low",
                        action_hint="delete",
                        metadata={"orphan": not has_pkg},
                    )
                    continue  # don't recurse into node_modules

                yield from _walk(entry, depth + 1)
        except (PermissionError, OSError):
            pass

    yield from _walk(root, 0)
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from pathlib import Path
from core.detectors.cache_detector import detect_caches
import tempfile, os

# Create test structure
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / '__pycache__').mkdir()
    (root / '__pycache__' / 'test.pyc').write_bytes(b'x' * 200_000)  # 200KB
    (root / 'myapp' / 'node_modules').mkdir(parents=True)
    # node_modules without package.json (orphan)
    nm = root / 'myapp' / 'node_modules'
    (nm / 'somepkg').mkdir()
    (nm / 'somepkg' / 'index.js').write_bytes(b'x' * 500_000)

    findings = list(detect_caches(root))
    print(f'Found {len(findings)} findings')
    cats = [f.category for f in findings]
    assert 'pycache' in cats, f'pycache not found in {cats}'
    print('OK')
"
```
**Done when:** prints `Found N findings` and `OK`.

---

## TASK-007: Implement duplicate_detector.py

**Depends on:** TASK-005
**Files created:** `core/detectors/duplicate_detector.py`

### Steps

Create `core/detectors/duplicate_detector.py`:
```python
from pathlib import Path
from typing import Iterator
from collections import defaultdict

import xxhash

from core.models import Finding

CHUNK_SIZE = 65_536  # 64 KB chunks for hashing


def _hash_file_quick(path: Path) -> str | None:
    """Hash first 8KB of file for fast pre-grouping."""
    try:
        with open(path, "rb") as f:
            return xxhash.xxh64(f.read(8192)).hexdigest()
    except (PermissionError, OSError):
        return None


def _hash_file_full(path: Path) -> str | None:
    """Full file hash using xxhash64 with 64KB chunks."""
    h = xxhash.xxh64()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                h.update(chunk)
        return h.hexdigest()
    except (PermissionError, OSError):
        return None


def detect_duplicates(
    files: list[Path],
    min_size: int = 1024,
) -> Iterator[Finding]:
    """
    Find duplicate files by content hash.
    Yields one Finding per duplicate file (keeps the first/newest as canonical).
    Action hint is 'link' (safe default) — user must confirm deletion.
    """
    # Filter by minimum size
    candidates = []
    for f in files:
        try:
            size = f.stat().st_size
            if size >= min_size and f.is_file():
                candidates.append((f, size))
        except (PermissionError, OSError):
            pass

    # Phase 1: Quick hash grouping
    quick_groups: dict[str, list[tuple[Path, int]]] = defaultdict(list)
    for path, size in candidates:
        qhash = _hash_file_quick(path)
        if qhash:
            quick_groups[qhash].append((path, size))

    # Phase 2: Full hash on groups with > 1 member
    full_groups: dict[str, list[tuple[Path, int]]] = defaultdict(list)
    for group in quick_groups.values():
        if len(group) < 2:
            continue
        for path, size in group:
            fhash = _hash_file_full(path)
            if fhash:
                full_groups[fhash].append((path, size))

    # Phase 3: Emit Findings for all but the canonical file
    for fhash, group in full_groups.items():
        if len(group) < 2:
            continue
        # Canonical = most recently modified file
        group.sort(key=lambda x: x[0].stat().st_mtime if x[0].exists() else 0, reverse=True)
        canonical = group[0][0]
        for path, size in group[1:]:
            yield Finding(
                id=Finding.make_id(path, "duplicate"),
                path=path,
                size_bytes=size,
                category="duplicate",
                risk="low",
                action_hint="link",
                metadata={"hash": fhash, "canonical": str(canonical)},
            )
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from pathlib import Path
from core.detectors.duplicate_detector import detect_duplicates
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    # Create 3 files with identical content (large enough for detection)
    content = b'hello world duplicate content ' * 100  # ~3KB
    for i in range(3):
        (root / f'file{i}.txt').write_bytes(content)
    # Create one unique file
    (root / 'unique.txt').write_bytes(b'something different ' * 100)

    all_files = list(root.rglob('*'))
    findings = list(detect_duplicates(all_files, min_size=100))
    print(f'Found {len(findings)} duplicates')
    assert len(findings) == 2, f'expected 2 duplicates (3 files - 1 canonical), got {len(findings)}'
    print('OK')
"
```
**Done when:** prints `Found 2 duplicates` and `OK`.

---

## TASK-008: Implement log_detector.py and download_detector.py

**Depends on:** TASK-005
**Files created:** `core/detectors/log_detector.py`, `core/detectors/download_detector.py`

### Steps

Create `core/detectors/log_detector.py`:
```python
from pathlib import Path
from typing import Iterator
from datetime import datetime

from core.models import Finding

LOG_EXTENSIONS = {".log", ".out", ".err"}
LOG_DIRS = {"log", "logs", "var/log", ".pm2"}


def detect_large_logs(
    root: Path,
    min_size: int = 10 * 1024 * 1024,  # 10 MB
    max_depth: int = 8,
) -> Iterator[Finding]:
    """Find log files larger than min_size bytes."""
    def _walk(path: Path, depth: int) -> Iterator[Finding]:
        if depth > max_depth:
            return
        try:
            for entry in path.iterdir():
                if entry.is_symlink():
                    continue
                if entry.is_file():
                    if entry.suffix.lower() in LOG_EXTENSIONS:
                        size = entry.stat().st_size
                        if size >= min_size:
                            yield Finding(
                                id=Finding.make_id(entry, "log"),
                                path=entry,
                                size_bytes=size,
                                category="large_log",
                                risk="low",
                                action_hint="truncate",
                                metadata={"extension": entry.suffix},
                            )
                elif entry.is_dir():
                    yield from _walk(entry, depth + 1)
        except (PermissionError, OSError):
            pass

    yield from _walk(root, 0)
```

Create `core/detectors/download_detector.py`:
```python
from pathlib import Path
from typing import Iterator
from datetime import datetime, timezone

from core.models import Finding

# Extensions that indicate active/partial downloads — never touch
ACTIVE_DOWNLOAD_EXTENSIONS = {".crdownload", ".part", ".partial", ".download", ".tmp"}


def detect_old_downloads(
    downloads_dir: Path,
    age_days: int = 30,
    min_size: int = 1024,
) -> Iterator[Finding]:
    """Find files in Downloads that are older than age_days and not partial."""
    if not downloads_dir.exists():
        return

    cutoff = datetime.now(timezone.utc).timestamp() - (age_days * 86400)

    try:
        for entry in downloads_dir.rglob("*"):
            if not entry.is_file() or entry.is_symlink():
                continue
            if entry.suffix.lower() in ACTIVE_DOWNLOAD_EXTENSIONS:
                continue
            try:
                stat = entry.stat()
                if stat.st_size < min_size:
                    continue
                # Use both mtime and ctime: if either is recent, skip
                last_touched = max(stat.st_mtime, stat.st_ctime)
                if last_touched > cutoff:
                    continue
                yield Finding(
                    id=Finding.make_id(entry, "download"),
                    path=entry,
                    size_bytes=stat.st_size,
                    category="old_download",
                    risk="medium",
                    action_hint="archive",
                    metadata={"age_days": int((datetime.now().timestamp() - last_touched) / 86400)},
                )
            except (PermissionError, OSError):
                pass
    except (PermissionError, OSError):
        pass
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from pathlib import Path
from core.detectors.log_detector import detect_large_logs
from core.detectors.download_detector import detect_old_downloads
import tempfile, time

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    # Create a large log file (>10MB)
    big_log = root / 'app.log'
    big_log.write_bytes(b'x' * (11 * 1024 * 1024))
    findings = list(detect_large_logs(root, min_size=10 * 1024 * 1024))
    assert len(findings) == 1
    assert findings[0].category == 'large_log'
    
    # Create an old download file
    dl_dir = root / 'Downloads'
    dl_dir.mkdir()
    old_file = dl_dir / 'old_report.pdf'
    old_file.write_bytes(b'x' * 50_000)
    # Make it old (set mtime to 60 days ago)
    old_time = time.time() - (60 * 86400)
    import os
    os.utime(old_file, (old_time, old_time))
    
    dl_findings = list(detect_old_downloads(dl_dir, age_days=30, min_size=1024))
    assert len(dl_findings) == 1
    assert dl_findings[0].category == 'old_download'
    print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-009: Implement the undo log and actions module

**Depends on:** TASK-004
**Files created:** `core/actions/delete.py`, `core/actions/truncate.py`, `core/actions/archive.py`, `core/undo_log.py`

### Steps

Create `core/undo_log.py`:
```python
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

from core.models import UndoRecord

UNDO_LOG_PATH = Path("undo_log.jsonl")


def append_undo_record(record: UndoRecord, log_path: Path = UNDO_LOG_PATH) -> None:
    """Append one undo record BEFORE executing the action."""
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(record.to_json_line() + "\n")


def read_undo_records(log_path: Path = UNDO_LOG_PATH, last_n: int | None = None) -> list[UndoRecord]:
    """Read undo records from the log, optionally limiting to last N."""
    if not log_path.exists():
        return []
    records = []
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                records.append(UndoRecord(**data))
            except (json.JSONDecodeError, TypeError):
                pass
    if last_n is not None:
        return records[-last_n:]
    return records


def make_record(action: str, path: Path, size_bytes: int,
                reason: str, backup_path: str | None = None) -> UndoRecord:
    return UndoRecord(
        action_id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc).isoformat(),
        action=action,
        paths=[str(path)],
        backup_path=backup_path,
        size_bytes=size_bytes,
        reason=reason,
    )
```

Create `core/actions/delete.py`:
```python
import shutil
from pathlib import Path

from core.models import Finding, UndoRecord
from core.undo_log import append_undo_record, make_record


def safe_delete(finding: Finding, log_path: Path, dry_run: bool = True) -> bool:
    """
    Delete a file or directory.
    Always logs to undo_log BEFORE executing.
    Returns True on success, False on error.
    """
    record = make_record(
        action="delete",
        path=finding.path,
        size_bytes=finding.size_bytes,
        reason=f"{finding.category} detector",
    )
    
    if dry_run:
        return True

    append_undo_record(record, log_path)
    
    try:
        if finding.path.is_dir():
            shutil.rmtree(finding.path, ignore_errors=False)
        else:
            finding.path.unlink()
        return True
    except (PermissionError, OSError) as e:
        return False
```

Create `core/actions/truncate.py`:
```python
import shutil
from pathlib import Path

from core.models import Finding
from core.undo_log import append_undo_record, make_record


def safe_truncate(
    finding: Finding,
    log_path: Path,
    keep_bytes: int = 1_000_000,
    dry_run: bool = True,
) -> bool:
    """
    Truncate a log file to keep_bytes, keeping the tail (most recent content).
    Saves a .bak copy before truncating.
    """
    backup_path = finding.path.with_suffix(finding.path.suffix + ".bak")
    record = make_record(
        action="truncate",
        path=finding.path,
        size_bytes=finding.size_bytes,
        reason="log_detector truncation",
        backup_path=str(backup_path),
    )

    if dry_run:
        return True

    append_undo_record(record, log_path)

    try:
        # Copy backup
        shutil.copy2(finding.path, backup_path)
        # Read tail
        content = finding.path.read_bytes()
        tail = content[-keep_bytes:]
        finding.path.write_bytes(tail)
        return True
    except (PermissionError, OSError):
        return False
```

Create `core/actions/archive.py`:
```python
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

from core.models import Finding
from core.undo_log import append_undo_record, make_record


def safe_archive(
    finding: Finding,
    log_path: Path,
    archive_dir: Path,
    dry_run: bool = True,
) -> bool:
    """
    Move file to archive directory (with date-based subdirectory).
    Returns True on success.
    """
    date_str = datetime.now().strftime("%Y-%m-%d")
    dest_dir = archive_dir / date_str
    dest_path = dest_dir / finding.path.name
    
    record = make_record(
        action="move",
        path=finding.path,
        size_bytes=finding.size_bytes,
        reason="archive action",
        backup_path=str(dest_path),
    )

    if dry_run:
        return True

    append_undo_record(record, log_path)

    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Handle name collision
        if dest_path.exists():
            stem = finding.path.stem
            suffix = finding.path.suffix
            dest_path = dest_dir / f"{stem}_{finding.id[:6]}{suffix}"
        shutil.move(str(finding.path), str(dest_path))
        return True
    except (PermissionError, OSError, shutil.Error):
        return False
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from pathlib import Path
from core.models import Finding
from core.undo_log import read_undo_records
from core.actions.delete import safe_delete
from core.actions.truncate import safe_truncate
import tempfile, os

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    log_path = tmp / 'undo.jsonl'
    
    # Test dry run (no actual changes)
    test_file = tmp / 'deleteme.txt'
    test_file.write_text('hello')
    f = Finding(id='t1', path=test_file, size_bytes=5, category='test', risk='none', action_hint='delete')
    result = safe_delete(f, log_path, dry_run=True)
    assert result == True
    assert test_file.exists(), 'dry run should not delete file'
    records = read_undo_records(log_path)
    assert len(records) == 0, 'dry run should not write undo record'
    
    # Test actual delete
    result = safe_delete(f, log_path, dry_run=False)
    assert result == True
    assert not test_file.exists(), 'file should be deleted'
    records = read_undo_records(log_path)
    assert len(records) == 1
    assert records[0].action == 'delete'
    print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-010: Implement the safety module (core/safety.py)

**Depends on:** TASK-004, TASK-003
**Files created:** `core/safety.py`

### Steps

Create `core/safety.py`:
```python
from pathlib import Path
import fnmatch

from core.models import Finding, Plan, ActionEntry
from core.config import PolicyConfig


# Absolute never-touch list (requires --force to override)
NEVER_TOUCH = {
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
    str(Path.home() / "Pictures"),
    str(Path.home() / "Music"),
    str(Path.home() / "Movies"),
}


def is_protected(path: Path) -> bool:
    """Return True if path is under a protected directory."""
    path_str = str(path.resolve())
    for protected in NEVER_TOUCH:
        if path_str.startswith(protected):
            return True
    return False


def is_excluded(path: Path, exclude_patterns: list[str]) -> bool:
    """Return True if path matches any exclude glob pattern."""
    path_str = str(path)
    home = str(Path.home())
    for pattern in exclude_patterns:
        expanded = pattern.replace("~", home)
        if fnmatch.fnmatch(path_str, expanded):
            return True
    return False


def apply_policy(
    findings: list[Finding],
    policy: PolicyConfig,
    exclude_patterns: list[str],
    force: bool = False,
) -> Plan:
    """
    Convert a list of Findings into a Plan by applying policy rules.
    Protected paths are always skipped.
    """
    entries: list[ActionEntry] = []

    for finding in findings:
        # Safety: never touch protected paths
        if not force and is_protected(finding.path):
            entries.append(ActionEntry(finding=finding, action="skip"))
            continue

        if is_excluded(finding.path, exclude_patterns):
            entries.append(ActionEntry(finding=finding, action="skip"))
            continue

        # Apply per-category policy
        action = finding.action_hint
        if finding.category == "node_modules" and not policy.allow_delete_orphan_node_modules:
            action = "skip"
        elif finding.category == "pycache" and not policy.allow_delete_pycache:
            action = "skip"
        elif finding.risk == "high" and not policy.allow_aggressive:
            action = "skip"

        entries.append(ActionEntry(finding=finding, action=action))

    return Plan(entries=entries)
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from pathlib import Path
from core.models import Finding
from core.safety import is_protected, apply_policy
from core.config import PolicyConfig

# Test protected path detection
home = Path.home()
assert is_protected(home / 'Documents' / 'resume.pdf')
assert not is_protected(Path('/tmp/test'))

# Test policy application
policy = PolicyConfig(allow_delete_orphan_node_modules=True)
findings = [
    Finding(id='1', path=Path('/tmp/node_modules'), size_bytes=1000,
            category='node_modules', risk='none', action_hint='delete'),
    Finding(id='2', path=home / 'Documents' / 'file.txt', size_bytes=1000,
            category='other', risk='low', action_hint='delete'),
]
plan = apply_policy(findings, policy, [])
actions = {str(e.finding.path): e.action for e in plan.entries}
assert actions['/tmp/node_modules'] == 'delete'
assert actions[str(home / 'Documents' / 'file.txt')] == 'skip'
print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-011: Implement the Rich TUI live display (ui/live_display.py)

**Depends on:** TASK-004, TASK-010
**Files created:** `ui/live_display.py`, `ui/report.py`

### Steps

Create `ui/live_display.py`:
```python
from pathlib import Path
from typing import Iterator
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.text import Text

from core.models import Finding, Plan, ExecutionReport


console = Console()


def display_findings_table(findings: list[Finding]) -> Table:
    """Build a Rich table summarizing findings by category."""
    from collections import defaultdict
    categories: dict[str, tuple[int, int]] = defaultdict(lambda: (0, 0))
    for f in findings:
        count, total = categories[f.category]
        categories[f.category] = (count + 1, total + f.size_bytes)

    table = Table(title="Reclaimable Space", border_style="blue")
    table.add_column("Category", style="cyan")
    table.add_column("Items", justify="right")
    table.add_column("Size", justify="right", style="green")
    table.add_column("Risk", justify="center")

    risk_colors = {"none": "green", "low": "blue", "medium": "yellow", "high": "red"}
    for cat, (count, size_bytes) in sorted(categories.items(), key=lambda x: -x[1][1]):
        risk = findings[[f.category for f in findings].index(cat)].risk
        color = risk_colors.get(risk, "white")
        size_str = _fmt_size(size_bytes)
        table.add_row(cat, str(count), size_str, f"[{color}]{risk}[/{color}]")

    total_bytes = sum(f.size_bytes for f in findings)
    table.add_section()
    table.add_row("[bold]TOTAL[/bold]", str(len(findings)), f"[bold]{_fmt_size(total_bytes)}[/bold]", "")
    return table


def _fmt_size(size_bytes: int) -> str:
    if size_bytes >= 1024**3:
        return f"{size_bytes/1024**3:.1f} GB"
    if size_bytes >= 1024**2:
        return f"{size_bytes/1024**2:.1f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes/1024:.1f} KB"
    return f"{size_bytes} B"


def run_scan_with_progress(
    detector_fns: list,
    root: Path,
) -> list[Finding]:
    """Run detectors with a live spinner and return all findings."""
    findings: list[Finding] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Scanning filesystem...", total=None)
        for detector_fn in detector_fns:
            for finding in detector_fn(root):
                findings.append(finding)
                progress.update(task, description=f"Found {len(findings)} items...")

    return findings
```

Create `ui/report.py`:
```python
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from core.models import ExecutionReport


console = Console()


def print_completion_report(
    report: ExecutionReport,
    before_free_bytes: int,
    after_free_bytes: int,
) -> None:
    """Print the final before/after report."""

    def fmt(b: int) -> str:
        return f"{b/1024**3:.1f} GB"

    panel_content = (
        f"[bold green]✅ Cleanup Complete![/bold green]\n\n"
        f"📉 Before:  {fmt(before_free_bytes)} free\n"
        f"📈 After:   {fmt(after_free_bytes)} free\n"
        f"🎯 Freed:   {fmt(report.bytes_reclaimed)} recovered\n\n"
        f"Files deleted:    {report.deleted_count:>6}\n"
        f"Files archived:   {report.archived_count:>6}\n"
        f"Files truncated:  {report.truncated_count:>6}\n"
        f"Files skipped:    {report.skipped_count:>6}\n"
        f"Time elapsed:     {report.elapsed_seconds:.1f}s\n"
    )
    if report.errors:
        panel_content += f"\n[red]{len(report.errors)} errors (see log)[/red]"

    console.print(Panel(panel_content, title="Digital Spring Clean", border_style="green"))
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -c "
from ui.live_display import display_findings_table, _fmt_size
from core.models import Finding
from pathlib import Path

f = Finding(id='1', path=Path('/tmp/test'), size_bytes=2_000_000_000,
            category='docker', risk='none', action_hint='delete')
table = display_findings_table([f])
assert table is not None
assert _fmt_size(1_500_000_000) == '1.4 GB'
assert _fmt_size(500_000) == '488.3 KB'
print('OK')
"
```
**Done when:** prints `OK`.

---

## TASK-012: Implement the main CLI entrypoint (cmd/clean.py)

**Depends on:** TASK-006, TASK-007, TASK-008, TASK-009, TASK-010, TASK-011
**Files created:** `cmd/clean.py`

### Steps

Create `cmd/clean.py`:
```python
import time
from pathlib import Path
from typing import Optional

import click
import psutil

from core.config import AppConfig
from core.models import ExecutionReport
from core.undo_log import UNDO_LOG_PATH, read_undo_records
from ui.live_display import run_scan_with_progress, display_findings_table, console
from ui.report import print_completion_report


@click.group()
def cli():
    """🧹 Digital Spring Clean — Reclaim your disk space."""
    pass


@cli.command()
@click.option("--confirm", is_flag=True, help="Actually execute cleanup (default: dry-run)")
@click.option("--safe-only", is_flag=True, help="Only Tier 1 zero-risk items")
@click.option("--aggressive", is_flag=True, help="Include Tier 3 high-risk items")
@click.option("--config", "cfg_path", default="config.toml", help="Path to config.toml")
def scan(confirm: bool, safe_only: bool, aggressive: bool, cfg_path: str):
    """Scan filesystem and show reclaimable space (dry-run by default)."""
    from core.detectors.cache_detector import detect_caches
    from core.detectors.log_detector import detect_large_logs
    from core.detectors.download_detector import detect_old_downloads
    from core.actions.delete import safe_delete
    from core.actions.truncate import safe_truncate
    from core.actions.archive import safe_archive
    from core.safety import apply_policy

    cfg = AppConfig.from_toml(Path(cfg_path))
    if aggressive:
        cfg.policy.allow_aggressive = True

    dry_run = not confirm
    if dry_run:
        console.print("[yellow]DRY RUN MODE — no files will be touched. Pass --confirm to execute.[/yellow]\n")

    before_disk = psutil.disk_usage(str(Path.home())).free

    # Collect findings from all detectors
    all_findings = []
    for raw_path in cfg.scan.paths:
        root = Path(raw_path).expanduser()
        if not root.exists():
            console.print(f"[yellow]Warning: {root} does not exist, skipping[/yellow]")
            continue
        console.print(f"Scanning [cyan]{root}[/cyan]...")
        
        # Cache detector
        for f in detect_caches(root, cfg.policy):
            all_findings.append(f)
        
        # Log detector
        for f in detect_large_logs(root, min_size=cfg.policy.log_truncate_bytes * 10):
            all_findings.append(f)
        
        # Download detector
        downloads_dir = root / "Downloads"
        for f in detect_old_downloads(downloads_dir, cfg.policy.downloads_age_days):
            all_findings.append(f)

    if not all_findings:
        console.print("[green]Nothing reclaimable found![/green]")
        return

    console.print(display_findings_table(all_findings))
    
    # Apply safety policy
    plan = apply_policy(all_findings, cfg.policy, cfg.scan.exclude)
    active = [e for e in plan.entries if e.action != "skip"]
    
    if not active:
        console.print("[yellow]All findings skipped by policy.[/yellow]")
        return

    total_bytes = sum(e.finding.size_bytes for e in active)
    console.print(f"\n[bold]Plan: {len(active)} actions | ~{total_bytes/1024**3:.2f} GB to reclaim[/bold]")

    if not confirm:
        console.print("\n[dim]Run with --confirm to execute this cleanup.[/dim]")
        return

    # Execute plan
    report = ExecutionReport()
    start = time.time()
    
    for entry in active:
        ok = False
        if entry.action == "delete":
            ok = safe_delete(entry.finding, UNDO_LOG_PATH, dry_run=False)
            if ok:
                report.deleted_count += 1
                report.bytes_reclaimed += entry.finding.size_bytes
        elif entry.action == "truncate":
            ok = safe_truncate(entry.finding, UNDO_LOG_PATH, cfg.policy.log_truncate_bytes, dry_run=False)
            if ok:
                report.truncated_count += 1
                report.bytes_reclaimed += max(0, entry.finding.size_bytes - cfg.policy.log_truncate_bytes)
        elif entry.action in ("archive", "link"):
            archive_dir = Path(cfg.archive.archive_dir).expanduser()
            ok = safe_archive(entry.finding, UNDO_LOG_PATH, archive_dir, dry_run=False)
            if ok:
                report.archived_count += 1
                report.bytes_reclaimed += entry.finding.size_bytes
        if not ok:
            report.errors.append(str(entry.finding.path))
    
    report.elapsed_seconds = time.time() - start
    after_disk = psutil.disk_usage(str(Path.home())).free
    print_completion_report(report, before_disk, after_disk)


@cli.command()
@click.option("--latest", default=1, help="Undo the last N actions")
@click.option("--log", "log_path", default=str(UNDO_LOG_PATH), help="Undo log path")
def undo(latest: int, log_path: str):
    """Undo the last N cleanup actions."""
    records = read_undo_records(Path(log_path), last_n=latest)
    if not records:
        console.print("[yellow]No undo records found.[/yellow]")
        return
    
    for record in reversed(records):
        console.print(f"Undoing {record.action} on {record.paths[0]}...")
        if record.action == "delete" and not record.backup_path:
            console.print(f"  [red]Cannot undo delete — no backup exists for {record.paths[0]}[/red]")
        elif record.action in ("move", "truncate") and record.backup_path:
            backup = Path(record.backup_path)
            original = Path(record.paths[0])
            if backup.exists():
                import shutil
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(backup), str(original))
                console.print(f"  [green]Restored {original}[/green]")
            else:
                console.print(f"  [red]Backup not found: {backup}[/red]")


@cli.command("config")
@click.option("--init", is_flag=True, help="Generate a default config.toml")
def config_cmd(init: bool):
    """Configuration management."""
    if init:
        default_cfg = Path(__file__).parent.parent / "config.toml"
        dest = Path("config.toml")
        if dest.exists():
            console.print("[yellow]config.toml already exists. Not overwriting.[/yellow]")
        else:
            import shutil
            shutil.copy(default_cfg, dest)
            console.print("[green]Created config.toml with defaults.[/green]")


@cli.command()
def health():
    """Show last cleanup summary."""
    records = read_undo_records()
    if not records:
        console.print("No cleanup history found. Run: clean scan")
        return
    total_size = sum(r.size_bytes for r in records)
    console.print(f"[bold]Digital Spring Clean — History[/bold]")
    console.print(f"  Total actions logged: {len(records)}")
    console.print(f"  Total space reclaimed: {total_size/1024**3:.2f} GB")
    console.print(f"  Last action: {records[-1].timestamp[:10]}")


if __name__ == "__main__":
    cli()
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python cmd/clean.py --help
python cmd/clean.py scan --help
```
**Done when:** both `--help` commands print usage without error.

---

## TASK-013: Write unit tests

**Depends on:** TASK-006, TASK-007, TASK-008, TASK-009, TASK-010
**Files created:** `tests/unit/test_detectors.py`, `tests/unit/test_actions.py`, `tests/unit/test_undo.py`, `tests/unit/test_config.py`

### Steps

Create `tests/unit/test_detectors.py`:
```python
import pytest
from pathlib import Path
from core.detectors.cache_detector import detect_caches, _has_package_json
from core.detectors.duplicate_detector import detect_duplicates, _hash_file_full
from core.detectors.log_detector import detect_large_logs
from core.detectors.download_detector import detect_old_downloads
from core.config import PolicyConfig
import tempfile
import time
import os


def test_cache_detector_finds_pycache(tmp_path):
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "test.pyc").write_bytes(b"x" * 200_000)
    findings = list(detect_caches(tmp_path))
    assert any(f.category == "pycache" for f in findings)


def test_cache_detector_finds_orphan_node_modules(tmp_path):
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "pkg").mkdir()
    (nm / "pkg" / "index.js").write_bytes(b"x" * 500_000)
    findings = list(detect_caches(tmp_path))
    nms = [f for f in findings if f.category == "node_modules"]
    assert len(nms) == 1
    assert nms[0].risk == "none"  # orphan = no risk
    assert nms[0].metadata["orphan"] is True


def test_cache_detector_project_node_modules_has_low_risk(tmp_path):
    (tmp_path / "package.json").write_text('{"name":"app"}')
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "pkg").mkdir()
    (nm / "pkg" / "index.js").write_bytes(b"x" * 500_000)
    findings = list(detect_caches(tmp_path))
    nms = [f for f in findings if f.category == "node_modules"]
    assert len(nms) == 1
    assert nms[0].risk == "low"


def test_has_package_json_detects_parent(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    deep = tmp_path / "a" / "b" / "node_modules"
    deep.mkdir(parents=True)
    assert _has_package_json(deep, max_levels=4) is True


def test_duplicate_detector_finds_duplicates(tmp_path):
    content = b"hello world " * 200
    for i in range(3):
        (tmp_path / f"file{i}.txt").write_bytes(content)
    files = list(tmp_path.rglob("*"))
    findings = list(detect_duplicates(files, min_size=100))
    assert len(findings) == 2


def test_duplicate_detector_no_false_positives(tmp_path):
    for i in range(3):
        (tmp_path / f"file{i}.txt").write_bytes(f"unique content {i} " .encode() * 100)
    files = list(tmp_path.rglob("*"))
    findings = list(detect_duplicates(files, min_size=100))
    assert len(findings) == 0


def test_log_detector_finds_large_log(tmp_path):
    log = tmp_path / "app.log"
    log.write_bytes(b"x" * (11 * 1024 * 1024))
    findings = list(detect_large_logs(tmp_path, min_size=10 * 1024 * 1024))
    assert len(findings) == 1
    assert findings[0].category == "large_log"


def test_log_detector_ignores_small_log(tmp_path):
    (tmp_path / "small.log").write_bytes(b"x" * 1000)
    findings = list(detect_large_logs(tmp_path, min_size=10 * 1024 * 1024))
    assert len(findings) == 0


def test_download_detector_finds_old_files(tmp_path):
    old_file = tmp_path / "old_report.pdf"
    old_file.write_bytes(b"x" * 50_000)
    old_time = time.time() - (60 * 86400)
    os.utime(old_file, (old_time, old_time))
    findings = list(detect_old_downloads(tmp_path, age_days=30, min_size=1024))
    assert len(findings) == 1


def test_download_detector_ignores_recent_files(tmp_path):
    new_file = tmp_path / "recent.pdf"
    new_file.write_bytes(b"x" * 50_000)
    findings = list(detect_old_downloads(tmp_path, age_days=30, min_size=1024))
    assert len(findings) == 0


def test_download_detector_ignores_partial_downloads(tmp_path):
    partial = tmp_path / "video.crdownload"
    partial.write_bytes(b"x" * 50_000)
    old_time = time.time() - (60 * 86400)
    os.utime(partial, (old_time, old_time))
    findings = list(detect_old_downloads(tmp_path, age_days=30))
    assert all(f.path.suffix != ".crdownload" for f in findings)
```

Create `tests/unit/test_actions.py`:
```python
import pytest
from pathlib import Path
from core.models import Finding
from core.actions.delete import safe_delete
from core.actions.truncate import safe_truncate
from core.actions.archive import safe_archive
from core.undo_log import read_undo_records


def make_finding(path: Path, category: str = "test", size: int = 1000) -> Finding:
    return Finding(
        id=Finding.make_id(path, category),
        path=path, size_bytes=size,
        category=category, risk="none", action_hint="delete"
    )


def test_safe_delete_dry_run_does_not_delete(tmp_path):
    f = tmp_path / "target.txt"
    f.write_text("hello")
    log = tmp_path / "undo.jsonl"
    safe_delete(make_finding(f), log, dry_run=True)
    assert f.exists()
    assert not log.exists()


def test_safe_delete_actually_deletes(tmp_path):
    f = tmp_path / "target.txt"
    f.write_text("hello")
    log = tmp_path / "undo.jsonl"
    result = safe_delete(make_finding(f), log, dry_run=False)
    assert result is True
    assert not f.exists()
    records = read_undo_records(log)
    assert len(records) == 1
    assert records[0].action == "delete"


def test_safe_truncate_keeps_tail(tmp_path):
    f = tmp_path / "big.log"
    f.write_bytes(b"OLD" * 1000 + b"NEW" * 100)
    log = tmp_path / "undo.jsonl"
    finding = make_finding(f, "log", f.stat().st_size)
    safe_truncate(finding, log, keep_bytes=300, dry_run=False)
    assert f.exists()
    content = f.read_bytes()
    assert len(content) == 300
    assert b"NEW" in content


def test_safe_archive_moves_file(tmp_path):
    f = tmp_path / "downloads" / "report.pdf"
    f.parent.mkdir()
    f.write_bytes(b"pdf content")
    log = tmp_path / "undo.jsonl"
    archive_dir = tmp_path / "archive"
    finding = make_finding(f, "download", len(b"pdf content"))
    result = safe_archive(finding, log, archive_dir, dry_run=False)
    assert result is True
    assert not f.exists()
    archived = list(archive_dir.rglob("*.pdf"))
    assert len(archived) == 1
```

Create `tests/unit/test_undo.py`:
```python
import pytest
from pathlib import Path
from core.undo_log import append_undo_record, read_undo_records, make_record


def test_append_and_read(tmp_path):
    log = tmp_path / "undo.jsonl"
    r = make_record("delete", Path("/tmp/test"), 1000, "test reason")
    append_undo_record(r, log)
    records = read_undo_records(log)
    assert len(records) == 1
    assert records[0].action == "delete"
    assert records[0].size_bytes == 1000


def test_read_last_n(tmp_path):
    log = tmp_path / "undo.jsonl"
    for i in range(5):
        r = make_record("delete", Path(f"/tmp/file{i}"), i * 100, "reason")
        append_undo_record(r, log)
    records = read_undo_records(log, last_n=2)
    assert len(records) == 2


def test_read_nonexistent_returns_empty():
    records = read_undo_records(Path("/nonexistent/undo.jsonl"))
    assert records == []


def test_undo_record_json_line():
    r = make_record("move", Path("/tmp/file"), 500, "detector", "/tmp/backup")
    line = r.to_json_line()
    import json
    data = json.loads(line)
    assert data["action"] == "move"
    assert data["backup_path"] == "/tmp/backup"
```

Create `tests/unit/test_config.py`:
```python
import pytest
from pathlib import Path
from core.config import AppConfig
import tempfile


def test_defaults_when_no_config():
    cfg = AppConfig.from_toml(Path("/nonexistent/config.toml"))
    assert cfg.policy.downloads_age_days == 30
    assert cfg.scan.max_scan_depth == 10


def test_loads_from_toml(tmp_path):
    toml = tmp_path / "config.toml"
    toml.write_text("""
[policy]
downloads_age_days = 60

[archive]
compression = "tar.gz"
""")
    cfg = AppConfig.from_toml(toml)
    assert cfg.policy.downloads_age_days == 60
    assert cfg.archive.compression == "tar.gz"
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -m pytest tests/unit/ -v
```
**Done when:** all unit tests pass.

---

## TASK-014: Write integration tests

**Depends on:** TASK-013
**Files created:** `tests/integration/test_scan_execute_cycle.py`

### Steps

Create `tests/integration/test_scan_execute_cycle.py`:
```python
import pytest
import time
import os
from pathlib import Path
from core.detectors.cache_detector import detect_caches
from core.detectors.log_detector import detect_large_logs
from core.actions.delete import safe_delete
from core.undo_log import read_undo_records, UNDO_LOG_PATH
from core.config import PolicyConfig
from core.safety import apply_policy


def setup_fake_home(tmp_path: Path) -> Path:
    """Create a fake home dir with known bloat."""
    projects = tmp_path / "projects" / "myapp"
    projects.mkdir(parents=True)
    pycache = projects / "__pycache__"
    pycache.mkdir()
    (pycache / "module.pyc").write_bytes(b"x" * 300_000)
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    (log_dir / "app.log").write_bytes(b"x" * (12 * 1024 * 1024))
    return tmp_path


def test_scan_finds_expected_items(tmp_path):
    home = setup_fake_home(tmp_path)
    cache_findings = list(detect_caches(home))
    log_findings = list(detect_large_logs(home, min_size=10 * 1024 * 1024))
    assert any(f.category == "pycache" for f in cache_findings)
    assert any(f.category == "large_log" for f in log_findings)


def test_dry_run_changes_nothing(tmp_path):
    home = setup_fake_home(tmp_path)
    log_path = tmp_path / "undo.jsonl"
    findings = list(detect_caches(home))
    policy = PolicyConfig()
    plan = apply_policy(findings, policy, [])
    for entry in plan.entries:
        if entry.action == "delete":
            safe_delete(entry.finding, log_path, dry_run=True)
    assert not log_path.exists()
    assert (home / "projects" / "myapp" / "__pycache__").exists()


def test_full_cycle_execute_and_verify(tmp_path):
    home = setup_fake_home(tmp_path)
    log_path = tmp_path / "undo.jsonl"
    pycache_dir = home / "projects" / "myapp" / "__pycache__"
    assert pycache_dir.exists()
    findings = list(detect_caches(home))
    assert findings
    for finding in findings:
        if finding.category == "pycache":
            safe_delete(finding, log_path, dry_run=False)
    assert not pycache_dir.exists()
    records = read_undo_records(log_path)
    assert len(records) >= 1
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -m pytest tests/integration/ -v
```
**Done when:** all integration tests pass.

---

## TASK-015: Create GitHub Actions CI, run linter, and write README

**Depends on:** TASK-014
**Files created:** `.github/workflows/ci.yml`, `README.md`

### Steps

Create `.github/workflows/ci.yml`:
```yaml
name: Digital-Spring-Clean CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install uv
      - run: uv pip install -e ".[dev]" --system
      - run: python -m pytest tests/ -v --tb=short
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install ruff
      - run: ruff check .
```

Create `README.md`:
```markdown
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
```

Run linter and fix issues:
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
ruff check --fix .
ruff check .
```

### Verification
```bash
cd ~/projects/digital-spring-clean
source .venv/bin/activate
python -m pytest tests/ -v --tb=short
ruff check .
python cmd/clean.py scan --help
```
**Done when:** all tests pass, ruff shows no errors, help prints correctly.

---

## Summary

| Phase | Tasks | Goal |
|-------|-------|------|
| Setup | 001-004 | Project skeleton, config, models |
| Detectors | 005-008 | Scanner, cache, duplicate, log, download |
| Actions | 009-010 | Delete/truncate/archive + undo log + safety |
| UI + CLI | 011-012 | Rich TUI live display + click CLI |
| Tests | 013-014 | Unit + integration tests |
| Polish | 015 | CI, lint, README |
