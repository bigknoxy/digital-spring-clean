from pathlib import Path
from typing import Iterator

from core.models import Finding
from core.scanner import dir_size

# Directory names that are always safe to delete
ZERO_RISK_CACHE_DIRS = {
    "__pycache__",
    ".pyc_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".parcel-cache",
    ".turbo",
    ".next/cache",
    ".nuxt",
    ".pytest_cache",
    ".tox",
}

# npm/yarn/pnpm cache directories (global, not project-local)
NPM_GLOBAL_CACHE_NAMES = {
    ".npm",
    ".yarn",
    ".pnpm-store",
    ".pnpm",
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
