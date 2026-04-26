import os
from pathlib import Path
from typing import Iterator, Callable, List, Optional


# Protected paths — never scan deeper into these
PROTECTED_PATHS = {
    "Desktop",
    "Documents",
    "Pictures",
    "Music",
    "Movies",
    ".ssh",
    ".gnupg",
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
    roots: List[Path],
    max_depth: int = 10,
    exclude_patterns: Optional[List[str]] = None,
    on_progress: Optional[Callable[[Path], None]] = None,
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
