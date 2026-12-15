"""Frozen document inputs shared by gate-3 and the status LED package (L9)."""
import hashlib
import runpy
from pathlib import Path

AFE = Path(__file__).resolve().parents[2]
FROZEN = AFE / "frozen"


# The digests of docs/afe.md and docs/afe-v2.md at 2f89aa89, written here as
# well as in SHA256SUMS so that changing a copy needs two edits in two files.
PINNED = {
    "afe.md": "9f6629f2660f6156c78d48afbcc02c9207370a890346b791868a1179fcb0d5d1",
    "afe-v2.md": "1ccb71bf372305a7b9db9fe02f648226f9670993dece76375f9eae94c37d9927",
}


def test_frozen_document_hashes():
    pins = {}
    for line in (FROZEN / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert name not in pins
        pins[name] = digest
    assert pins == PINNED
    for name, expected in PINNED.items():
        path = FROZEN / name
        assert not path.is_symlink()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name


def test_gate3_rule_sources(monkeypatch):
    # Prefer the package over tests/pcbkit when this event runs alone.
    monkeypatch.syspath_prepend(str(AFE.parent / "pcbkit"))
    from pcbtools.boards import gate3_v1, gate3_v2

    for table in (gate3_v1, gate3_v2):
        assert table.RULE_DOC == "hardware/afe-proto/frozen/afe.md", table.__name__


def test_led_package_document_sources():
    files = runpy.run_path(str(AFE / "v2/tasks/status-leds/make_package.py"))["FILES"]
    for name in ("afe.md", "afe-v2.md"):
        sources = [src for src, dest in files if dest == f"docs/{name}"]
        assert sources == [FROZEN / name]
