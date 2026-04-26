from pathlib import Path
from typing import Iterator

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
