"""Check AFE documents against PLAN L1–L10 and the frozen PCB inputs."""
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


def test_afe_documents():
    from doc_lint import check
    errors = check(PINNED)
    assert not errors, "\n".join(errors)


if __name__ != "__main__":
    import pytest
    from doc_cases import CASES, break_copy, migration, review, withdrawal

    @pytest.fixture
    def isolated_cache(tmp_path, monkeypatch):
        # The broken package is compiled from bytes. Isolate even incidental imports.
        import sys
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=tmp_path) as cache:
            monkeypatch.setattr(sys, "pycache_prefix", cache)
            yield

    @pytest.mark.parametrize("case", sorted(CASES))
    def test_deliberate_break(case, isolated_cache):
        break_copy(case, PINNED)

    @pytest.mark.parametrize("case", ["third-definition", "wrong-source", "removed-too-soon",
                                      "missing-redirect", "redirect"])
    def test_decision_migration(case, isolated_cache):
        migration(PINNED, case)

    def test_git_required(monkeypatch):
        import doc_lint

        def unavailable(root):
            raise OSError("no Git backend")

        monkeypatch.setattr(doc_lint, "history", unavailable)
        assert "Git baseline unavailable" in doc_lint.check(PINNED)[0]

    def test_ranges_and_sentences():
        from doc_lint import references, sentences
        assert [k for k, _ in references("LR-1/2/4/9–11/13/14")] == [
            "LR-1", "LR-2", "LR-4", "LR-9", "LR-10", "LR-11", "LR-13", "LR-14"]
        assert sentences("**Test.** Use e.g. 1.5 V. Keep 3 mm.") == 3

    @pytest.mark.parametrize("case", ["source", "v2-source", "log", "stub", "compact", "vt-6", "vt-12",
                                      "links", "designators", "order", "reopen"])
    def test_review(case, isolated_cache):
        review(PINNED, case)


    def test_withdrawal(isolated_cache):
        withdrawal(PINNED)

    @pytest.mark.parametrize("path", ["PENDING", "afe-ids.txt", "afe-decisions.md"])
    @pytest.mark.parametrize("case", ["stale-copy", "refreshed"])
    def test_committed_history(path, case, monkeypatch):
        from contextlib import contextmanager
        import doc_lint as dl

        live = dl.PENDING if path == "PENDING" else "docs/" + path
        copy = dl.HERE + "baseline/" + path
        current = (dl.ROOT / live).read_bytes()
        if live == dl.PENDING:
            # A removed file entry can be reintroduced even after all IDs migrate.
            current += b"file historic.md\n"
            original_read = Path.read_bytes

            def read_bytes(p):
                return current if p in (dl.ROOT / live, dl.ROOT / copy) else original_read(p)

            monkeypatch.setattr(Path, "read_bytes", read_bytes)
        previous = (current.removesuffix(b"file historic.md\n") if live == dl.PENDING
                    else current.replace(b"D1", b"D9", 1))
        assert previous != current

        @contextmanager
        def history(root):
            def read(name, rev=None):
                if rev is None:
                    return None
                if name in (live, copy) and ((case == "refreshed" and rev == "HEAD^") or
                                            (case == "stale-copy" and name == copy)):
                    return previous
                return (root / name).read_bytes()
            yield read

        monkeypatch.setattr(dl, "history", history)
        errors = dl.check(PINNED)
        expected = "L10 " if live == dl.LOG else "L5 "
        assert any(e.startswith(expected + live) and
                   ("baseline" if case == "stale-copy" else "HEAD^") in e for e in errors), errors


if __name__ == "__main__":
    import argparse
    from doc_lint import check, ROOT

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", nargs="+", help="select local checks (global checks always run)")
    parser.add_argument("--sdr", action="store_true", help="preview deferred SDR checks")
    args = parser.parse_args()
    paths = set()
    for name in args.files or ():
        path = Path(name).resolve()
        if not path.is_file() or ROOT not in path.parents:
            parser.error(f"not a file in this checkout: {name}")
        paths.add(path.relative_to(ROOT).as_posix())
    findings = check(PINNED, args.sdr, paths)
    for finding in findings:
        print(finding)
    raise SystemExit(bool(findings))
