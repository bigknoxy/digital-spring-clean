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
                # Use mtime as the primary signal for age
                last_touched = stat.st_mtime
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
