"""The golden-skip rule (golden_cache.py): a changed input must change the hash, an unchanged one must not, and the spec must name real files."""
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS))
import golden_cache as gc  # noqa: E402
import tiers  # noqa: E402


def _h(globs, root, extra=""):
    gc._DIGESTS.clear()                      # the per-run digest cache is keyed by mtime and size; a rewrite inside one clock tick keeps both
    return gc.input_hash(globs, root=root, extra=extra)


def test_hash_changes_with_an_input_and_not_without(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "tool.py").write_text("x = 1\n")
    (tmp_path / "gold.json").write_text("{}")
    g = ["a/**/*.py", "gold.json"]
    h0 = _h(g, tmp_path)
    assert _h(g, tmp_path) == h0
    (tmp_path / "a" / "tool.py").write_text("x = 2\n")
    assert _h(g, tmp_path) != h0                      # the tool moved
    (tmp_path / "a" / "tool.py").write_text("x = 1\n")
    assert _h(g, tmp_path) == h0
    (tmp_path / "gold.json").write_text("{ }")
    assert _h(g, tmp_path) != h0                      # the golden moved
    (tmp_path / "gold.json").write_text("{}")
    assert _h(g, tmp_path, "image-2") != _h(g, tmp_path, "image-1")   # the image moved
    (tmp_path / "a" / "new.py").write_text("")
    assert _h(g, tmp_path) != h0                      # a file appeared


def test_every_golden_file_is_a_test_file_with_a_tier_and_every_glob_matches():
    sp = gc.spec()
    table = tiers.load()
    for rel, extra in sp["files"].items():
        assert (TESTS / rel).exists(), rel
        assert rel in table["files"], rel
        for g in extra:
            assert gc.input_hash([g]) != gc.input_hash([]), f"{rel}: glob matches no file: {g}"
    for g in sp["common"]:
        assert gc.input_hash([g]) != gc.input_hash([]), f"common glob matches no file: {g}"


def test_unchanged_is_decided_from_the_stored_hash():
    sp = gc.spec()
    rel = next(iter(sp["files"]))
    assert gc.unchanged(rel, {rel: gc.file_hash(rel, sp)}, sp)
    assert not gc.unchanged(rel, {rel: "0" * 64}, sp)
    assert not gc.unchanged(rel, {}, sp)
