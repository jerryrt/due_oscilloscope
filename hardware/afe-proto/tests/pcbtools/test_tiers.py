"""The tier table is complete and consistent (docs/testing.md). Fast; belongs to the commit tier itself."""
import json
import re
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


FAILED = re.compile(r"AFE-1|(?<![a-z0-9])v1(?![a-z0-9])|_v1_|/test_v1_", re.I)         # AFE-1
FAILED_2 = re.compile(r"AFE-2")                                                           # AFE-2, by its parameter id
LIVE_ARMS_ON_A_COPY = {      # the guard's own broken-on-purpose arms, run on a J602-corrected copy of the AFE-2 text; they stay live until AFE-3 is in BOARDS
    "test_a_board_with_j602_corrected_passes", "test_the_original_channel_reading_fails_the_corrected_board",
    "test_a_mirrored_frame_fails", "test_dac0_one_pin_over_fails", "test_a_reference_net_on_a_scope_pin_fails",
}


def _collected():
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--no-tiers", "--collect-only", "-q", str(TESTS)],
                       capture_output=True, text=True, cwd=TESTS)
    ids = [l.strip() for l in r.stdout.splitlines() if "::" in l]
    assert ids, r.stdout[-500:] + r.stderr[-500:]
    return ids


def test_a_failed_design_is_frozen_and_never_a_live_tier():
    """read the collected ids, not the table: a v1 test with an unrevealing name must still be frozen"""
    table = tiers.load()
    ids = _collected()
    live = [i for i in ids if tiers.resolve(i, table) != "frozen"]
    assert len(ids) > 500 and len(live) < len(ids)
    one = [i for i in live if FAILED.search(i)]
    assert not one, f"AFE-1 tests outside frozen: {one[:8]}"
    two = [i for i in live if FAILED_2.search(i) and i.split("::")[1].split("[")[0] not in LIVE_ARMS_ON_A_COPY]
    assert not two, f"AFE-2 tests outside frozen: {two[:8]}"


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
