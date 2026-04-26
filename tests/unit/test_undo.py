from core.undo_log import append_undo_record, read_undo_records, make_record
from pathlib import Path


def test_undo_log_append_and_read(tmp_path):
    log_path = tmp_path / "undo.jsonl"
    rec = make_record("delete", Path("/tmp/x"), 100, "test")
    append_undo_record(rec, log_path)
    records = read_undo_records(log_path)
    assert len(records) == 1
    assert records[0].action == "delete"
