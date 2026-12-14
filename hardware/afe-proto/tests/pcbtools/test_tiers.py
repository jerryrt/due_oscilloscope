"""The tier table is complete and consistent (docs/testing.md). Fast; belongs to the commit tier itself."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS))
import tiers  # noqa: E402


def test_every_test_file_has_a_tier_and_no_entry_is_stale():
    table = tiers.load()
    on_disk = {str(p.relative_to(TESTS)) for p in TESTS.rglob("test_*.py")
               if not any(part in ("golden", "golden_capture", "fixtures") for part in p.relative_to(TESTS).parts)}
    assert on_disk, "no test files found"
    missing = sorted(on_disk - set(table["files"]))
    stale = sorted(set(table["files"]) - on_disk)
    assert not missing, f"files with no tier in tiers.json: {missing}"
    assert not stale, f"tiers.json names files that do not exist: {stale}"
    assert set(table["files"].values()) <= set(tiers.TIERS)
    assert set(table["tests"].values()) <= set(tiers.TIERS)


def test_overrides_name_files_that_are_listed():
    table = tiers.load()
    for tid in table["tests"]:
        assert tid.split("::", 1)[0] in table["files"], tid


def test_events_point_at_real_test_files():
    for row in json.load(open(TESTS / "events.json"))["events"]:
        for t in row["tests"]:
            assert (TESTS / t).exists(), f"{row['path']}: {t}"


def test_a_failed_design_is_frozen_and_never_a_live_tier():
    table = tiers.load()
    frozen = [k for k, v in {**table["files"], **table["tests"]}.items() if v == "frozen"]
    assert frozen, "no frozen tests: AFE-1 must be frozen"
    live = [k for k, v in {**table["files"], **table["tests"]}.items() if v != "frozen" and "AFE-1" in k]
    assert not live, live


def test_an_unlisted_file_is_refused_at_collection(tmp_path):
    """break the guard on purpose: a test file with no tier must stop the run, not slip into a tier"""
    d = tmp_path / "t"
    d.mkdir()
    (d / "test_new.py").write_text("def test_x():\n    pass\n")
    (d / "conftest.py").write_text(
        "import sys\nsys.path.insert(0, %r)\nimport pytest, tiers\n"
        "def pytest_collection_modifyitems(items):\n"
        "    miss = tiers.assign(items, {'files': {}, 'tests': {}})\n"
        "    if miss:\n        raise pytest.UsageError('no tier for: ' + ' '.join(miss))\n" % str(TESTS))
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", str(d)], capture_output=True, text=True, cwd=d)
    assert r.returncode != 0 and "no tier for" in (r.stdout + r.stderr)
