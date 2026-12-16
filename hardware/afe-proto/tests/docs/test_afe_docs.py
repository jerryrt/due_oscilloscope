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
    from doc_cases import CASES, SDR_CASES, break_copy, historical_withdrawal, migration, review, withdrawal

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

    @pytest.fixture
    def sdr_docs(isolated_cache):
        from doc_cases import sdr_sample
        return sdr_sample(PINNED)

    @pytest.mark.parametrize("case", sorted(SDR_CASES))
    def test_sdr_break(case, sdr_docs):
        import doc_lint as dl
        check, message, path, old, new = SDR_CASES[case]
        data = sdr_docs.data
        assert old.encode() in data[path]
        data[path] = data[path].replace(old.encode(), new.encode(), 1)
        errors = dl.lint(sdr_docs)
        assert any(e.startswith(f"L{check} ") and message in e for e in errors), errors

    @pytest.mark.parametrize("path,cap", [("docs/sdr-requirements.md", 11000),
                                         ("docs/sdr-interface.md", 17000)])
    def test_sdr_file_cap(path, cap, sdr_docs):
        import doc_lint as dl
        # A merge-base ratchet would reject the boundary or permit extra bytes.
        sdr_docs.sizes[path] = cap + 100
        sdr_docs.data[path] = sdr_docs.data[path].ljust(cap - 1) + b"x"
        assert not dl.lint(sdr_docs)
        sdr_docs.data[path] = sdr_docs.data[path][:-1] + "é".encode()
        assert f"L2 {path}:1 file exceeds {cap} bytes" in dl.lint(sdr_docs)

    @pytest.mark.parametrize("path", ["docs/sdr-ids.txt", "docs/sdr-decisions.md", "docs/sdr-interface.md"])
    def test_sdr_missing_file(path, sdr_docs):
        import doc_lint as dl
        del sdr_docs.data[path]
        assert any(f"{path}:1 missing or empty input" in e for e in dl.lint(sdr_docs))

    def test_sdr_default_scope():
        import doc_lint as dl
        inputs = dl.load(PINNED)
        assert not any(kind.startswith("sdr") for kind in inputs.kinds.values())
        assert dl.SDR in inputs.data and dl.SIDS not in inputs.data

    def test_sdr_enabled_scope():
        import doc_lint as dl
        inputs = dl.load(PINNED, sdr=True)
        assert inputs.kinds.get(dl.SDR) == "sdr-requirements"
        assert inputs.kinds.get(dl.SLOG) == "sdr-log"
        assert inputs.kinds.get(dl.INTERFACE) == "sdr-contract"
        assert dl.SIDS in inputs.data

        # Exercise the loaded requirements without enforcing unrelated SDR findings.
        original = inputs.data[dl.SDR]
        assert b"| SY-1 |" in original
        inputs.data[dl.SDR] = original.replace(b"| SY-1 |", b"| SY-01 |", 1)
        errors = dl.lint(inputs)
        assert any(e.startswith(f"L1 {dl.SDR}:") and "invalid id SY-01" in e for e in errors), errors

    def test_sdr_cli(monkeypatch):
        import sys
        import doc_lint as dl
        calls = []

        def check(pins, sdr=False, files=None):
            calls.append(sdr)
            return []

        monkeypatch.setattr(dl, "check", check)
        monkeypatch.setattr(sys, "argv", [__file__, "--sdr"])
        with pytest.raises(SystemExit) as result:
            runpy.run_path(__file__, run_name="__main__")
        assert result.value.code == 0
        assert calls == [True]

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

    def test_historical_withdrawal(isolated_cache):
        historical_withdrawal(PINNED)

    @pytest.mark.parametrize("kind", ["process", "links", "requirements"])
    @pytest.mark.parametrize("row", ["### D1", "|D1|another decision|",
                                     "ID | Decision\n---|---\nD1 | another decision"])
    def test_stray_decision(kind, row):
        from doc_cases import sample, lint
        inputs = sample(PINNED)
        path = "docs/example.md"
        inputs.kinds[path] = kind
        inputs.data[path] = (row + "\n").encode()
        n = len(row.splitlines())
        assert any(e.startswith(f"L5 {path}:{n} D1 decision") for e in lint(inputs))

    @pytest.mark.parametrize("level", range(1, 7))
    def test_decision_heading_in_afe(level):
        from doc_cases import A, sample, lint
        inputs = sample(PINNED)
        inputs.data[A] += ("\n" + "#" * level + " D1\n").encode()
        assert any(e.startswith(f"L5 {A}:") and "D1 decision section" in e for e in lint(inputs))

    @pytest.mark.parametrize("case", ["diode", "pin", "free", "drop", "new-log"])
    def test_citation_scope(case, isolated_cache):
        from doc_cases import citation_scope
        citation_scope(PINNED, case)

    def test_ratio_pin():
        import doc_lint as dl
        line = (FROZEN / "afe-v2.md").read_text().splitlines()[105]
        assert "Due pin D40" in line
        errors = []
        dl.citations(dl.V2, line + " See D40.", {}, {}, lambda *e: errors.append(e))
        assert errors.count((6, dl.V2, 1, "unresolved D40")) == 1

    def test_lr_decision():
        import doc_lint as dl
        line = next(line for line in (FROZEN / "afe.md").read_text().splitlines()
                    if line.startswith("| LR-1 |"))
        assert "D12" in line
        errors = []
        dl.citations(dl.A, line.replace("D12", "D999"), {}, {}, lambda *e: errors.append(e))
        assert (6, dl.A, 1, "unresolved D999") in errors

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
            yield read, [("HEAD^", "HEAD")]

        monkeypatch.setattr(dl, "history", history)
        errors = dl.check(PINNED)
        expected = "L10 " if live == dl.LOG else "L5 "
        assert any(e.startswith(expected + live) and
                   ("baseline" if case == "stale-copy" else "HEAD^") in e for e in errors), errors

    @pytest.mark.parametrize("name", ["PENDING", "afe-decisions.md", "afe-ids.txt"])
    @pytest.mark.parametrize("depth", [1, 2])
    def test_buried_transition(name, depth, tmp_path, monkeypatch):
        import doc_history
        import doc_lint as dl
        from doc_cases import scratch_history

        # Keep the working tree, HEAD and both copies identical after the bad edge.
        live = {Path(p).name: p for p in (dl.LOG, dl.IDS, dl.PENDING)}
        files = {}
        for key, path in live.items():
            files[path] = files[dl.HERE + "baseline/" + key] = (dl.ROOT / path).read_bytes()
        path = live[name]
        copy = dl.HERE + "baseline/" + name
        if path == dl.PENDING:
            first = files[path] + b"file historic.md\n"
            restored = {**files, path: first, copy: first}
            snapshots = [restored] + [files] * (depth + 1) + [restored] * (depth + 1)
            bad = depth + 2
            original_read = Path.read_bytes

            def read_bytes(p):
                return first if p in (dl.ROOT / path, dl.ROOT / copy) else original_read(p)

            monkeypatch.setattr(Path, "read_bytes", read_bytes)
        else:
            # The edit and refresh lead to today's bytes, then only 'other' changes.
            previous = files[path].replace(b"D1", b"D9", 1)
            assert previous != files[path]
            snapshots = [{**files, path: previous, copy: previous}] + [files] * (depth + 1)
            bad = 1
        commits = scratch_history(tmp_path, snapshots)
        monkeypatch.setattr(doc_history, "START", commits[0])
        monkeypatch.setattr(dl, "history", lambda root: doc_history.history(tmp_path))
        errors = dl.check(PINNED)
        label = "L10 " if path == dl.LOG else "L5 "
        edge = f"{commits[bad - 1][:12]} -> {commits[bad][:12]}"
        assert any(e.startswith(label + path) and edge in e for e in errors), errors


if __name__ == "__main__":
    import argparse
    from doc_lint import check, ROOT

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", nargs="+", help="select local checks (global checks always run)")
    parser.add_argument("--sdr", action="store_true", help="include SDR requirements, ledger, decisions, interface and links")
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
