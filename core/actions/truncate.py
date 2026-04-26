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
