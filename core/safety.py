from pathlib import Path
import fnmatch

from core.models import Finding, Plan, ActionEntry
from core.config import PolicyConfig


# Absolute never-touch list (requires --force to override)
NEVER_TOUCH = {
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
    str(Path.home() / "Pictures"),
    str(Path.home() / "Music"),
    str(Path.home() / "Movies"),
}


def is_protected(path: Path) -> bool:
    """Return True if path is under a protected directory."""
    path_str = str(path.resolve())
    for protected in NEVER_TOUCH:
        if path_str.startswith(protected):
            return True
    return False


def is_excluded(path: Path, exclude_patterns: list[str]) -> bool:
    """Return True if path matches any exclude glob pattern."""
    path_str = str(path)
    home = str(Path.home())
    for pattern in exclude_patterns:
        expanded = pattern.replace("~", home)
        if fnmatch.fnmatch(path_str, expanded):
            return True
    return False


def apply_policy(
    findings: list[Finding],
    policy: PolicyConfig,
    exclude_patterns: list[str],
    force: bool = False,
) -> Plan:
    """
    Convert a list of Findings into a Plan by applying policy rules.
    Protected paths are always skipped.
    """
    entries: list[ActionEntry] = []

    for finding in findings:
        # Safety: never touch protected paths
        if not force and is_protected(finding.path):
            entries.append(ActionEntry(finding=finding, action="skip"))
            continue

        if is_excluded(finding.path, exclude_patterns):
            entries.append(ActionEntry(finding=finding, action="skip"))
            continue

        # Apply per-category policy
        action = finding.action_hint
        if finding.category == "node_modules" and not policy.allow_delete_orphan_node_modules:
            action = "skip"
        elif finding.category == "pycache" and not policy.allow_delete_pycache:
            action = "skip"
        elif finding.risk == "high" and not policy.allow_aggressive:
            action = "skip"

        entries.append(ActionEntry(finding=finding, action=action))

    return Plan(entries=entries)
