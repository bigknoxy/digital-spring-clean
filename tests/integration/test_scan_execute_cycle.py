from pathlib import Path
from core.detectors.cache_detector import detect_caches
from core.detectors.log_detector import detect_large_logs
from core.actions.delete import safe_delete
from core.undo_log import read_undo_records
from core.config import PolicyConfig
from core.safety import apply_policy


def setup_fake_home(tmp_path: Path) -> Path:
    """Create a fake home dir with known bloat."""
    projects = tmp_path / "projects" / "myapp"
    projects.mkdir(parents=True)
    pycache = projects / "__pycache__"
    pycache.mkdir()
    (pycache / "module.pyc").write_bytes(b"x" * 300_000)
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    (log_dir / "app.log").write_bytes(b"x" * (12 * 1024 * 1024))
    return tmp_path


def test_scan_finds_expected_items(tmp_path):
    home = setup_fake_home(tmp_path)
    cache_findings = list(detect_caches(home))
    log_findings = list(detect_large_logs(home, min_size=10 * 1024 * 1024))
    assert any(f.category == "pycache" for f in cache_findings)
    assert any(f.category == "large_log" for f in log_findings)


def test_dry_run_changes_nothing(tmp_path):
    home = setup_fake_home(tmp_path)
    log_path = tmp_path / "undo.jsonl"
    findings = list(detect_caches(home))
    policy = PolicyConfig()
    plan = apply_policy(findings, policy, [])
    for entry in plan.entries:
        if entry.action == "delete":
            safe_delete(entry.finding, log_path, dry_run=True)
    assert not log_path.exists()
    assert (home / "projects" / "myapp" / "__pycache__").exists()


def test_full_cycle_execute_and_verify(tmp_path):
    home = setup_fake_home(tmp_path)
    log_path = tmp_path / "undo.jsonl"
    pycache_dir = home / "projects" / "myapp" / "__pycache__"
    assert pycache_dir.exists()
    findings = list(detect_caches(home))
    assert findings
    for finding in findings:
        if finding.category == "pycache":
            safe_delete(finding, log_path, dry_run=False)
    assert not pycache_dir.exists()
    records = read_undo_records(log_path)
    assert len(records) >= 1
