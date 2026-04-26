import shutil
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
