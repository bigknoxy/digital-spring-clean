from core.actions.delete import safe_delete
from core.actions.truncate import safe_truncate
from core.actions.archive import safe_archive
from core.models import Finding


def test_safe_delete_and_undo(tmp_path):
    log_path = tmp_path / "undo.jsonl"
    test_file = tmp_path / "deleteme.txt"
    test_file.write_text("hello")
    f = Finding(
        id="t1", path=test_file, size_bytes=5, category="test", risk="none", action_hint="delete"
    )
    assert safe_delete(f, log_path, dry_run=True) is True
    assert test_file.exists()
    assert safe_delete(f, log_path, dry_run=False) is True
    assert not test_file.exists()


def test_safe_truncate_creates_backup(tmp_path):
    test_file = tmp_path / "big.log"
    test_file.write_bytes(b"a" * 2000000)
    f = Finding(
        id="t2",
        path=test_file,
        size_bytes=2000000,
        category="large_log",
        risk="low",
        action_hint="truncate",
    )
    log_path = tmp_path / "undo.jsonl"
    assert safe_truncate(f, log_path, keep_bytes=1000, dry_run=True) is True
    assert test_file.exists()


def test_safe_archive_moves_file(tmp_path):
    test_file = tmp_path / "file.txt"
    test_file.write_text("data")
    f = Finding(
        id="t3",
        path=test_file,
        size_bytes=4,
        category="download",
        risk="medium",
        action_hint="archive",
    )
    log_path = tmp_path / "undo.jsonl"
    archive_dir = tmp_path / "archive"
    assert safe_archive(f, log_path, archive_dir, dry_run=True) is True
