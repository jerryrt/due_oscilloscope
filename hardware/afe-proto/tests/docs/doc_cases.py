"""Small independent document copies. No source file is changed or imported from a copy."""
from doc_lint import (A, V2, RULES, LOG, SDR, SLOG, SIDS, INTERFACE, IDS, PENDING, BINDINGS, FROZEN,
                      EXCEPTION, GATES, PACKAGE, ROOT, Inputs, lint)

TABLE = "| ID | Requirement | Source | Status |\n|---|---|---|---|\n"
DECISION = """### D40

| ID | Question | Decision | Affects |
|---|---|---|---|
| D40 | Why? | Retain. | MC-1 |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Test |
| Need | Test |
| Floor | not stated |
| Margin | not stated |
| Source | MC-1 |
"""
BOARD = """| Board rules | these rows of [afe.md](afe.md) MC-1, MC-3 to MC-6, MC-9, MC-10, MC-12; PW-1, PW-2 where a rail is made, PW-4 to PW-6; LR-1, LR-2, LR-4, LR-9 to LR-11, LR-13, LR-14 |
| Mounting | MC-1's standoff requirement |
"""
EXTRA = "| LR-15 | Keep apart. | D40 | live |\n"


def sample(pins):
    keys = sorted(BINDINGS, key=lambda k: (k.split("-")[0], int(k.split("-")[1])))
    ledger = EXCEPTION + "\n"
    for key in keys + ["LR-15", "D40"]:
        ledger += key + " | issued | A | test | -\n"
    text = TABLE
    for key in keys:
        body = {"PW-2": "A rail is made.", "MC-1": "No standoff.",
                "PW-6": "Owner 2026-12-14 " + "x" * 401}.get(key, "Keep.")
        status = "moved to afe-rules.md#LR-1" if key == "LR-1" else "live"
        text += f"| {key} | {body} | D40 | {status} |\n"
    docs = {A: text, V2: "# Old\n", LOG: DECISION, SDR: BOARD, IDS: ledger,
            RULES: TABLE + "| LR-1 | Protect. | D40 | live |\n" + EXTRA,
            PENDING: "file " + V2 + "\n"}
    data = {p: s.encode() for p, s in docs.items()}
    for path in [*GATES, PACKAGE, FROZEN + "SHA256SUMS", *(FROZEN + k for k in pins)]:
        data[path] = (ROOT / path).read_bytes()
    return Inputs(data, {A: "requirements", V2: "requirements", LOG: "log", RULES: "requirements"},
                  {(p, "sample"): data[p] for p in (IDS, LOG, PENDING)}, {}, pins)


# expected check, diagnostic fragment, file, original text (empty appends), replacement
CASES = {
    "compact-log": (5, "duplicate decision definition", LOG, "",
                    "\n|ID|Question|Decision|Affects|\n|---|---|---|---|\n|D40|X|Y|MC-1|\n"),
    "first-header": (1, "header", RULES, "| ID |", "| Other |"),
    "lowercase": (2, "LR-15 exceeds", RULES, "Keep apart.", "One. two. three. four."),
    "date-tail": (3, "invalid date", LOG, "2026-12-14", "2026-12-14nonsense"),
    "month-name": (4, "LR-15 date", RULES, "Keep apart.", "March 3, 2026"),
    "day-month": (4, "LR-15 date", RULES, "Keep apart.", "3 Mar 2026"),
    "shadow": (6, "broken redirect", A, "| LR-1 |",
               "| LR-1 | See. | D40 | moved to missing.md#LR-1 |\n| LR-1 |"),
    "duplicate-redirect": (6, "ambiguous", A, "| LR-1 |",
                           "| LR-1 | See. | D40 | moved to afe-rules.md#LR-1 |\n| LR-1 |"),
    "after-for": (7, "LR-15 and D40", LOG, "Supersedes | —",
                  "Supersedes | MC-1 for mounting and LR-15"),
    "fenced-anchor": (8, "missing anchor", A, "", "\n~~~md\n## Phantom\n~~~\n[bad](#phantom)"),
    "requirement-decision": (6, "unresolved D999", RULES, "Protect.", "Protect per D999."),
    "why-decision": (6, "unresolved D999", LOG, "Why | Test", "Why | see D999"),
    "words-decision": (6, "unresolved D999", LOG, "not recorded", '"see D999"'),
    "need-decision": (6, "unresolved D999", LOG, "Need | Test", "Need | see D999"),
    "decision-cell": (6, "unresolved D999", LOG, "Retain.", "See D999."),
    "decision-section": (5, "decision section outside log", A, "", "\n### D1\n"),
    "source-decision": (6, "unresolved D999", RULES, "apart. | D40", "apart. | D999"),
    "withdraw-reuse": (5, "unexpected definitions", IDS, "", "LR-15 | withdrawn | D40 | test | retired\n"),

    "header": (1, "header", RULES, "Requirement", "Requirements"),
    "decision-id": (3, "invalid decision id", LOG, "### D40", "### D040"),
    "bad-checker": (5, "unknown checker-only", IDS, "", "LR-16 | issued (no row) | A | test | -\n"),
    "no-pending": (5, "missing or empty", PENDING, None, ""),
    "v2-snapshot": (9, "snapshot hash", FROZEN + "afe-v2.md", "", "x"),
    "cell-count": (1, "four nonempty", RULES, "Keep apart.", "Keep | apart."),
    "empty": (1, "four nonempty", RULES, "Keep apart.", ""),
    "stray-pipe": (1, "four nonempty", RULES, "Keep apart.", r"Keep \| apart."),
    "id": (1, "invalid id", RULES, "LR-15", "LR-015"),
    "status": (1, "invalid status", RULES, "apart. | D40 | live", "apart. | D40 | maybe"),
    "chars": (2, "LR-15 exceeds", RULES, "Keep apart.", "x" * 401),
    "sentences": (2, "LR-15 exceeds", RULES, "Keep apart.", "One. Two. Three. Four."),
    "afe-size": (2, "60000 bytes", A, "", "x" * 60001),
    "rules-size": (2, "25000 bytes", RULES, "", "x" * 25001),
    "ratchet": (2, "file exceeds", V2, "", "longer"),
    "question": (3, "decision cells", LOG, "Why?", ""),
    "affects": (3, "decision cells", LOG, "Retain. | MC-1", "Retain. | "),
    "kind": (3, "unknown Kind", LOG, "owner decision", "unknown"),
    "by": (3, "unknown By", LOG, "By | owner", "By | someone"),
    "date": (3, "invalid date", LOG, "2026-12-14", "2026-02-30"),
    "words": (3, "expected quotation", LOG, "not recorded", "approved"),
    "decision-status": (3, "invalid decision status", LOG, "decided", "maybe"),
    "owner": (4, "LR-15 date", RULES, "Keep apart.", "Jerry says so."),
    "quote": (4, "LR-15 date", RULES, "Keep apart.", '"Keep apart."'),
    "dated": (4, "LR-15 date", RULES, "Keep apart.", "2026-12-14"),
    "duplicate": (5, "unexpected definitions", RULES, "", EXTRA),
    "unlisted": (5, "unlisted", RULES, "", EXTRA.replace("LR-15", "LR-16")),
    "order": (5, "nonascending", IDS, "", "LR-8 | issued | A | test | -\n"),
    "removed": (5, "append-only", IDS, EXCEPTION, ""),
    "no-ledger": (5, "missing or empty", IDS, None, ""),
    "withdrawn": (5, "unexpected definitions", IDS, "LR-15 | issued", "LR-15 | withdrawn"),
    "range": (6, "unresolved LR-3", RULES, "Keep apart.", "LR-2 to LR-4"),
    "citation": (6, "unresolved D41", RULES, "", "\nSee D41."),
    "redirect": (6, "broken redirect", A, "afe-rules.md#", "missing.md#"),
    "redirect-id": (6, "broken redirect", A, "afe-rules.md#LR-1", "afe-rules.md#LR-3"),
    "redirect-cycle": (6, "broken redirect", A, "afe-rules.md#", "afe.md#"),
    "binding": (6, "21 Board rules", SDR, "MC-6", "MC-5"),
    "anchor": (6, "Board rules anchor", SDR, "these rows", "those rows"),
    "rail": (6, "PW-2 where", A, "rail is made", "rail"),
    "mount": (6, "MC-1 standoff", A, "standoff", "hole"),
    "rail-clause": (6, "PW-2 where", SDR, "where a rail is made", ""),
    "mount-clause": (6, "MC-1 standoff", SDR, "standoff requirement", "exception"),
    "pending": (7, "open decision", RULES, "apart. | D40 | live", "apart. | D40 | pending D40"),
    "status-only": (7, "disagree", RULES, "apart. | D40 | live", "apart. | D40 | superseded in part by D40"),
    "reverse-only": (7, "disagree", LOG, "Supersedes | —", "Supersedes | LR-15"),
    "link": (8, "missing link", A, "", "[lost](missing.md)"),
    "fragment": (8, "missing anchor", A, "", "[lost](afe-v2.md#missing)"),
    "snapshot": (9, "snapshot hash", FROZEN + "afe.md", "", "x"),
    "manifest": (9, "manifest differs", FROZEN + "SHA256SUMS", "", "bad\n"),
    "gate1": (9, "RULE_DOC", GATES[0], "frozen/afe.md", "docs/afe.md"),
    "gate2": (9, "RULE_DOC", GATES[1], "frozen/afe.md", "docs/afe.md"),
    "package": (9, "package source", PACKAGE, "frozen/afe-v2.md", "docs/afe-v2.md"),
    "log-byte": (10, "append-only", LOG, "Retain.", "Retain!"),
    "log-field": (10, "append-only", LOG, "Need | Test", "Need | New"),
    "no-log": (10, "missing or empty", LOG, None, ""),
}
for field in ("Date", "By", "Kind", "Status", "Supersedes", "Owner's words", "Why", "Need", "Floor", "Margin", "Source"):
    CASES["missing-" + field] = (3, "malformed " + field, LOG, "| " + field + " |", "| Other |")


def break_copy(case, pins):
    check, message, path, old, new = CASES[case]
    inputs = sample(pins)
    if case == "ratchet":
        inputs.data[PENDING] = b"file placeholder\n"
        inputs.bases[PENDING, "sample"] = inputs.data[PENDING]
        inputs.sizes[V2] = len(inputs.data[V2])
    assert not lint(inputs)
    if old is None:
        del inputs.data[path]
    elif old:
        assert old.encode() in inputs.data[path]
        inputs.data[path] = inputs.data[path].replace(old.encode(), new.encode(), 1)
    else:
        inputs.data[path] += new.encode()
    errors = lint(inputs)
    assert any(e.startswith(f"L{check} ") and message in e for e in errors), errors


def coexistence(pins):
    """Use pinned source rows even after step 6 redirects the live files."""
    inputs = sample(pins)
    data = inputs.data
    for key in ("SC-4", "SC-7", "SC-11", "DF-3", "SM-6", "VT-6", "VT-12", "VT-21"):
        data[IDS] += f"{key} | issued | A | test | -\n".encode()
        data[A] += f"| {key} | Keep. | D40 | live |\n".encode()
    data[IDS] = data[IDS].replace(b"D40 | issued", b"D1 | issued | A | test | -\nD18 | issued | A | test | -\nD40 | issued")
    # Frozen D1 cites D18. Model D18 as already redirected.
    data[A] += b"| D18 | See log | D18 | moved to afe-decisions.md#D18 |\n"
    data[LOG] += DECISION.replace("D40", "D18").replace(
        "Question | Decision", "Decision | Recommendation").encode()
    data[A] += b"\n| ID | Decision | Recommendation | Affects |\n|---|---|---|---|\n"
    data[PENDING] += b"file docs/afe.md\n"
    data[IDS] += b"D-V2-2 | issued | V2 | test | -\nD-V2-14 | issued | V2 | test | -\n"
    data[LOG] = data[LOG].replace("Supersedes | —".encode(), b"Supersedes | D1", 1)
    for path, key in ((V2, "D-V2-2"), (V2, "D-V2-14"), (A, "D1")):
        source = data[FROZEN + path.split("/")[-1]].splitlines(keepends=True)
        original = next(line for line in source if line.startswith(f"| {key} |".encode()))
        old = DECISION.replace("D40", key).replace("Question | Decision", "Decision | Recommendation")
        if path == V2:
            old = old.replace(" | Affects |", " |").replace("|---|---|---|---|", "|---|---|---|")
        else:
            old = old.replace("Status | decided", "Status | superseded by D40")
        data[LOG] += old.encode().replace(f"| {key} | Why? | Retain. | MC-1 |\n".encode(), original)
        data[PENDING] += key.encode() + b"\n"
        data[path] += original
    for path in (IDS, LOG, PENDING):
        inputs.bases[path, "sample"] = data[path]
    assert not lint(inputs), lint(inputs)
    return inputs


def migration(pins, case):
    inputs = coexistence(pins)
    data = inputs.data
    original = data[A].splitlines(keepends=True)[-1]
    if case == "third-definition":
        data[A] += original
    elif case == "wrong-source":
        data[A] = data[A].removesuffix(original)
        data[V2] += original
    else:
        data[PENDING] = data[PENDING].removesuffix(b"D1\n")
        if case != "removed-too-soon":
            data[A] = data[A].removesuffix(original)
        if case == "redirect":
            data[A] += b"| D1 | See log | D1 | moved to afe-decisions.md#D1 |\n"
            assert not lint(inputs)
            return
    assert any(e.startswith("L5 ") and "D1 unexpected definitions" in e for e in lint(inputs))


def review(pins, case):
    inputs = coexistence(pins)
    data = inputs.data
    if case == "order":
        inputs.kinds = dict(reversed(list(inputs.kinds.items())))
        assert not lint(inputs)
        return
    if case == "designators":
        # V2:72 contains two free pins. Change them to non-existent decision IDs.
        data[V2] += data[FROZEN + "afe-v2.md"].splitlines(keepends=True)[71]
        assert b"D38 and D39 are free" in data[V2]
        assert not lint(inputs)  # Neither D38 nor D39 exists in this fixture.
        data[V2] = data[V2].replace(b"D38 and D39 are free", b"D998 and D999 are free")
        assert not lint(inputs)
        data[V2] = data[V2].replace(b"are free", b"are free per D997")
        assert any(e.startswith("L6 ") and "unresolved D997" in e for e in lint(inputs))
        return
    if case == "links":
        inputs.kinds["docs/hardware.md"] = "links"
        data["docs/hardware.md"] = b"\nSee LR-999.\n"
        assert any(e.startswith("L6 ") and "LR-999" in e for e in lint(inputs))
        return
    if case == "reopen":
        # A previously pending D1 was redirected and removed in the last revision.
        old = data[PENDING]
        data[PENDING] = old.replace(b"\nD1\n", b"\n")
        inputs.bases[PENDING, "HEAD"] = data[PENDING]
        original = next(l for l in data[A].splitlines() if l.startswith(b"| D1 |"))
        data[A] = data[A].replace(original, b"| D1 | See log | D1 | moved to afe-decisions.md#D1 |")
        assert not lint(inputs)
        data[PENDING] = old
        assert any(e.startswith("L5 ") and "PENDING grew: D1" in e for e in lint(inputs))
        return
    if case.startswith("vt-"):
        key = case.upper().encode()
        data[V2] += b"\n| ID | Test | Covers |\n|---|---|---|\n|" + key + b"| Divergent | MC-1 |\n"
    elif case == "stub":
        original = data[A].splitlines(keepends=True)[-1]
        data[A] = data[A].removesuffix(original) + b"| D1 | Stub | Stub | MC-1 |\n"
    elif case == "compact":
        data[LOG] += b"\n| ID | Decision | Recommendation | Affects |\n|---|---|---|---|\n|D1|X|Y|MC-1|\n"
    else:
        path = {"source": A, "v2-source": V2, "log": LOG}[case]
        key = b"D-V2-2" if path == V2 else b"D1"
        original = next(l for l in data[path].splitlines() if l.startswith(b"| " + key + b" |"))
        data[path] = data[path].replace(original, original.replace(b" | ", b" |  ", 1))
    if case in ("source", "stub", "v2-source", "log"):
        if case == "stub":
            path, key = A, b"D1"
        n = next(n for n, line in enumerate(data[path].splitlines(), 1)
                 if line.startswith(b"| " + key + b" |"))
        assert any(e.startswith(f"L5 {path}:{n} ") and "frozen" in e for e in lint(inputs))
        return
    assert any(e.startswith("L5 ") and "definition" in e for e in lint(inputs))


def withdrawal(pins):
    inputs = sample(pins)
    inputs.data[IDS] += b"LR-15 | withdrawn | D40 | test | retired\n"
    inputs.data[RULES] = inputs.data[RULES].replace(EXTRA.encode(), b"")
    assert not lint(inputs)
    inputs.data[IDS] += b"LR-15 | withdrawn | D40 | test | again\n"
    assert any(e.startswith("L5 ") and "LR-15" in e for e in lint(inputs))


def withdrawn_sample(pins):
    inputs = coexistence(pins)
    data = inputs.data
    assert all(b"VT-21 measures" in data[path] for path in (V2, LOG))
    data[LOG] = data[LOG].replace(b"Why | Test", b"Why | VT-21 tests it.", 1)
    inputs.bases[LOG, "START"] = inputs.bases[LOG, "sample"] = data[LOG]
    data[IDS] += b"VT-21 | withdrawn | D40 | test | retired\n"
    data[A] = data[A].replace(b"| VT-21 | Keep. | D40 | live |\n", b"")
    assert not lint(inputs), lint(inputs)
    return inputs


def historical_withdrawal(pins):
    inputs = withdrawn_sample(pins)
    data = inputs.data
    data[RULES] = data[RULES].replace(b"Keep apart.", b"See VT-21.")
    assert any(e.startswith("L6 " + RULES) and "withdrawn id VT-21" in e for e in lint(inputs))


def citation_scope(pins, case):
    inputs = withdrawn_sample(pins) if case in ("drop", "new-log") else sample(pins)
    data = inputs.data
    if case == "drop":
        path, message = RULES, "withdrawn id VT-21"
        data[path] = data[path].replace(b"Protect.", b"VT-21 was dropped.")
        assert not lint(inputs)
        data[path] = data[path].replace(b"was dropped.", b"was dropped. Verify using VT-21.")
    elif case == "new-log":
        path, message = LOG, "withdrawn id VT-21"
        data[IDS] += b"D41 | issued | A | test | -\n"
        data[path] += DECISION.replace("D40", "D41").replace("Why | Test", "Why | VT-21 tests it.").encode()
        inputs.bases[LOG, "HEAD"] = inputs.bases[LOG, "baseline"] = data[path]
    elif case == "diode":
        path, message = "hardware/afe-proto/docs/j602-correction-plan.md", "unresolved D101"
        inputs.kinds[path] = "process"
        data[path] = b"CH1's D101 is a diode."
        assert not lint(inputs)
        data[path] += b" See decision D101."
    else:
        path, message = (A if case == "pin" else V2), "unresolved D999"
        data[path] += b"pin D999." if case == "pin" else b"D998 and D999 are free."
    errors = lint(inputs)
    assert any(e.startswith(f"L6 {path}:") and message in e for e in errors), errors


def scratch_history(root, snapshots):
    """Write a tiny loose-object repo, also usable in the image without git."""
    import hashlib
    import zlib

    repo = root / ".git"
    (repo / "refs/remotes/origin").mkdir(parents=True)

    def obj(kind, body):
        raw = f"{kind} {len(body)}\0".encode() + body
        oid = hashlib.sha1(raw).hexdigest()
        path = repo / "objects" / oid[:2] / oid[2:]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(zlib.compress(raw))
        return oid

    def tree(entries):
        body = b""
        for name, value in sorted(entries.items()):
            if isinstance(value, dict):
                mode, oid = "40000", tree(value)
            else:
                mode, oid = "100644", obj("blob", value)
            body += f"{mode} {name}\0".encode() + bytes.fromhex(oid)
        return obj("tree", body)

    commits = []
    for n, files in enumerate(snapshots):
        entries = {"other": str(n).encode()}
        for path, content in files.items():
            folder = entries
            *dirs, name = path.split("/")
            for part in dirs:
                folder = folder.setdefault(part, {})
            folder[name] = content
        parent = f"parent {commits[-1]}\n" if commits else ""
        who = f"Test <test@example.org> {1700000000 + n} +0000"
        commits.append(obj("commit", f"tree {tree(entries)}\n{parent}author {who}\ncommitter {who}\n\ntest\n".encode()))
    (repo / "HEAD").write_text(commits[-1] + "\n")
    (repo / "refs/remotes/origin/main").write_text(commits[0] + "\n")
    return commits


# Synthetic SDR inputs keep the default test tier independent of x1's live rows.
SDR_TABLE = """| ID | Date | By | Kind | Question | Decision | Reason | Owner's words | Affects | Supersedes | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| SD-1 | 2026-12-13 | owner | ruling | Why? | First | Test | not recorded | TX-1 | none | superseded in part by SD-10 |
| SD-2 | 2026-12-13 | agent | question | Why? | Second | Test | not recorded | LK-1 | none | open |
| SD-10 | 2026-12-14 | owner | ruling | Why? | Last | Test | not recorded | TX-1 | SD-1 (TX-1) | live |
"""


def sdr_sample(pins):
    inputs = sample(pins)
    inputs.kinds.update({SDR: "sdr-requirements", SLOG: "sdr-log", INTERFACE: "sdr-contract"})
    keys = ["SY-9", "SY-10", "RX-1", "TX-1", "CO-1", "CK-1", "PR-1", "LK-1"]
    board, mount = BOARD.splitlines()
    text = TABLE + board.replace("Board rules", "SY-9").rstrip("|") + "| SD-1 | live |\n"
    text += mount.replace("Mounting", "SY-10").rstrip("|") + "| SD-1 | live |\n"
    text += "".join(f"| {key} | Keep. | SD-1 | live |\n" for key in keys[2:])
    text += "| SY-19 | The owner decides. The question goes to the owner. | SD-1 | live |\n"
    keys.append("SY-19")
    text += "\n| Limits | Test |\n|---|---|\n| RX-1 | Check |\n"
    inputs.data[SDR] = text.encode()
    inputs.data[INTERFACE] = b"# Interface\n"
    inputs.data[SLOG] = SDR_TABLE.encode()
    inputs.data[SIDS] = ("".join(f"{key} | issued | 2026-12-13 | \n"
                                 for key in keys + ["SD-1", "SD-2", "SD-10"])
                         + "RX-2 | withdrawn | 2026-12-13 | removed\n").encode()
    assert not lint(inputs), lint(inputs)
    return inputs


SDR_CASES = {
    "anchor-missing": (6, "Board rules anchor", SDR, "these rows", "those rows"),
    "anchor-duplicate": (6, "Board rules anchor", SDR, "Keep.", "these rows of [afe.md](afe.md)"),
    "anchor-twice": (6, "Board rules anchor", SDR, "these rows", "these rows of [afe.md] and these rows"),
    "standoff": (6, "MC-1 standoff", SDR, "standoff requirement", "exception"),
    "binding": (6, "21 Board rules", SDR, "MC-6", "MC-5"),
    "bad-status": (1, "invalid status pending D40", SDR, "SD-1 | live", "SD-1 | pending D40"),
    "bad-id": (1, "invalid id SY-09", SDR, "SY-9", "SY-09"),
    "afe-id": (1, "invalid id AW-1", SDR, "TX-1", "AW-1"),
    "sdr-id": (1, "invalid id SY-1", RULES, "LR-15", "SY-1"),
    "namespace": (6, "unresolved PR-1", RULES, "Protect.", "See PR-1."),
    "redirect-namespace": (6, "broken redirect", A, "| LR-1 |",
                           "| PR-1 | See. | D40 | moved to sdr-requirements.md#PR-1 |\n| LR-1 |"),
    "unlisted": (5, "mismatch SY-9", SIDS, "SY-9 | issued", "SY-9 | withdrawn"),
    "duplicate-ledger": (5, "invalid SDR ledger entry", SIDS, "RX-2", "RX-1"),
    "header": (3, "expected SDR decision header", SLOG, "Owner's words", "Words"),
    "header-missing": (3, "expected SDR decision header", SLOG, SDR_TABLE.splitlines(True)[0], ""),
    "split-table": (3, "continuous SDR decision table", SLOG, "| SD-2 |", "\n| SD-2 |"),
    "separator": (3, "11-column separator", SLOG, "|---|---|", "|---|"),
    "short": (3, "11 decision cells", SLOG, "| First | Test |", "| First |"),
    "long": (3, "11 decision cells", SLOG, "| First |", "| First | extra |"),
    "decision-id": (3, "invalid SDR decision id", SLOG, "SD-2", "SD-02"),
    "duplicate": (3, "duplicate decision SD-1", SLOG, "SD-2", "SD-1"),
    "order": (3, "nonascending decision", SLOG, SDR_TABLE,
              "".join(SDR_TABLE.splitlines(True)[:3] + SDR_TABLE.splitlines(True)[3:][::-1])),
    "ledger-extra": (3, "mismatch SD-3", SIDS, "SD-2", "SD-3 | issued | 2026-12-13 | extra\nSD-2"),
    "ledger-duplicate": (3, "invalid SDR ledger entry", SIDS, "SD-2", "SD-1"),
    "ledger-missing": (3, "mismatch SD-2", SIDS, "SD-2 | issued", "SD-2 | withdrawn"),
    "reverse": (7, "disagree", SLOG, "SD-1 (TX-1)", "none"),
    "source": (6, "unresolved SDR id SD-99", SDR, "SD-1", "SD-99"),
    "role-name": (4, "owner in requirement", SDR, "Keep.", "The owner decides with Jerry."),
    "role-quote": (4, "quotation", SDR, "Keep.", 'The owner decides "yes".'),
    "role-afe": (4, "owner in requirement", RULES, "Protect.", "The owner decides."),
    "role-date": (4, "date", SDR, "Keep.", "The owner decides on 2026-12-14."),
    "attribution": (4, "owner in requirement", SDR, "Keep.", "The owner decided this."),
}
