import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from core.models import UndoRecord

UNDO_LOG_PATH = Path("undo_log.jsonl")


def append_undo_record(record: UndoRecord, log_path: Path = UNDO_LOG_PATH) -> None:
    """Append one undo record BEFORE executing the action."""
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(record.to_json_line() + "\n")


def read_undo_records(
    log_path: Path = UNDO_LOG_PATH, last_n: Optional[int] = None
) -> list[UndoRecord]:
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


def make_record(
    action: str, path: Path, size_bytes: int, reason: str, backup_path: Optional[str] = None
) -> UndoRecord:
    # Import uuid locally to avoid top-level unused import
    import uuid

    return UndoRecord(
        action_id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc).isoformat(),
        action=action,
        paths=[str(path)],
        backup_path=backup_path,
        size_bytes=size_bytes,
        reason=reason,
    )
