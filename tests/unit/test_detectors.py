from core.detectors.cache_detector import detect_caches, _has_package_json
from core.detectors.duplicate_detector import detect_duplicates
from core.detectors.log_detector import detect_large_logs
from core.detectors.download_detector import detect_old_downloads
import time


def test_cache_detector_finds_pycache(tmp_path):
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "test.pyc").write_bytes(b"x" * 200_000)
    findings = list(detect_caches(tmp_path))
    assert any(f.category == "pycache" for f in findings)


def test_cache_detector_finds_orphan_node_modules(tmp_path):
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "pkg").mkdir()
    (nm / "pkg" / "index.js").write_bytes(b"x" * 500_000)
    findings = list(detect_caches(tmp_path))
    nms = [f for f in findings if f.category == "node_modules"]
    assert len(nms) == 1
    assert nms[0].risk == "none"
    assert nms[0].metadata["orphan"] is True


def test_cache_detector_project_node_modules_has_low_risk(tmp_path):
    (tmp_path / "package.json").write_text('{"name":"app"}')
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "pkg").mkdir()
    (nm / "pkg" / "index.js").write_bytes(b"x" * 500_000)
    findings = list(detect_caches(tmp_path))
    nms = [f for f in findings if f.category == "node_modules"]
    assert len(nms) == 1
    assert nms[0].risk == "low"


def test_has_package_json_detects_parent(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    deep = tmp_path / "a" / "b" / "node_modules"
    deep.mkdir(parents=True)
    assert _has_package_json(deep, max_levels=4) is True


def test_duplicate_detector_finds_duplicates(tmp_path):
    content = b"hello world " * 200
    for i in range(3):
        (tmp_path / f"file{i}.txt").write_bytes(content)
    files = list(tmp_path.rglob("*"))
    findings = list(detect_duplicates(files, min_size=100))
    assert len(findings) == 2


def test_duplicate_detector_no_false_positives(tmp_path):
    for i in range(3):
        (tmp_path / f"file{i}.txt").write_bytes((f"unique content {i} ").encode() * 100)
    files = list(tmp_path.rglob("*"))
    findings = list(detect_duplicates(files, min_size=100))
    assert len(findings) == 0


def test_log_detector_finds_large_log(tmp_path):
    log = tmp_path / "app.log"
    log.write_bytes(b"x" * (11 * 1024 * 1024))
    findings = list(detect_large_logs(tmp_path, min_size=10 * 1024 * 1024))
    assert len(findings) == 1
    assert findings[0].category == "large_log"


def test_log_detector_ignores_small_log(tmp_path):
    (tmp_path / "small.log").write_bytes(b"x" * 1000)
    findings = list(detect_large_logs(tmp_path, min_size=10 * 1024 * 1024))
    assert len(findings) == 0


def test_download_detector_finds_old(tmp_path):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    old_file = dl / "old.pdf"
    old_file.write_bytes(b"x" * 50_000)
    old_time = time.time() - (60 * 86400)
    import os

    os.utime(old_file, (old_time, old_time))
    findings = list(detect_old_downloads(dl, age_days=30, min_size=1024))
    assert len(findings) == 1
