from pathlib import Path
from typing import Iterator, Optional
from collections import defaultdict

import xxhash

from core.models import Finding

CHUNK_SIZE = 65_536  # 64 KB chunks for hashing


def _hash_file_quick(path: Path) -> Optional[str]:
    """Hash first 8KB of file for fast pre-grouping."""
    try:
        with open(path, "rb") as f:
            return xxhash.xxh64(f.read(8192)).hexdigest()
    except (PermissionError, OSError):
        return None


def _hash_file_full(path: Path) -> Optional[str]:
    """Full file hash using xxhash64 with 64KB chunks."""
    h = xxhash.xxh64()
    try:
        with open(path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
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
