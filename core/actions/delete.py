import shutil
from pathlib import Path

from core.models import Finding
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
    except (PermissionError, OSError):
        return False
