from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional


@dataclass
class Finding:
    """One item that the scanner identified as reclaimable."""

    id: str
    path: Path
    size_bytes: int
    category: str  # e.g. 'node_modules', 'pycache', 'duplicate', 'log', 'download'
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
    backup_path: Optional[str]
    size_bytes: int
    reason: str
    confirm: bool = True

    def to_json_line(self) -> str:
        import json

        return json.dumps(
            {
                "action_id": self.action_id,
                "timestamp": self.timestamp,
                "action": self.action,
                "paths": self.paths,
                "backup_path": self.backup_path,
                "size_bytes": self.size_bytes,
                "reason": self.reason,
                "confirm": self.confirm,
            }
        )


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
