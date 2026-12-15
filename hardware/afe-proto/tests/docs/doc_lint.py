"""AFE document checks. Read inputs once so broken copies never touch the checkout."""
import ast
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

from doc_history import history

ROOT = Path(__file__).resolve().parents[4]
AFE = "hardware/afe-proto/"
HERE = AFE + "tests/docs/"
A, V2, RULES = "docs/afe.md", "docs/afe-v2.md", "docs/afe-rules.md"
LOG, IDS, PENDING = "docs/afe-decisions.md", "docs/afe-ids.txt", HERE + "PENDING"
SDR, SLOG = "docs/sdr-requirements.md", "docs/sdr-decisions.md"
GATES = [AFE + f"pcbtools/boards/gate3_v{i}.py" for i in (1, 2)]
PACKAGE = AFE + "v2/tasks/status-leds/make_package.py"
FROZEN = AFE + "frozen/"
# Keyed by glob. Global ledger, binding and history checks always run.
LINT_SETS = {
    A: "requirements", V2: "requirements", RULES: "requirements",
    AFE + "v3*/RULES.md": "requirements", LOG: "log",
    "docs/afe-plan.md": "process", AFE + "docs/j602-correction-plan.md": "process",
    "docs/design-workflow.md": "links", "docs/hardware.md": "links",
    "docs/writing.md": "links", "README.md": "links", "CLAUDE.md": "links",
    SDR: "sdr-requirements", SLOG: "sdr-log", "docs/sdr-interface.md": "sdr-contract",
    "hardware/sdr-design/**/*.md": "sdr-links", "hardware/sdr-acceptance/**/*.md": "sdr-links",
}
DEC = r"D(?:-V2-)?[1-9]\d*"
PREFIX = r"(?:SM|SC|DF|AW|PA|PR|PW|CA|EN|MC|LR(?:3[ab])?|VT|AN|P2|V2)"
ID = rf"(?:{DEC}|{PREFIX}-[1-9]\d*)"
LOCAL = r"(?:RX|TX|CO|CK|PR|LK)-[1-9]\d*"
STATUS = re.compile(
    rf"live|pending {DEC}|superseded in part by {DEC}|superseded by {ID} \({DEC}\)"
    rf"|moved to [^#\s]+#{ID}|withdrawn \((?:{DEC}|[0-9a-f]{{7,40}})\)"
    rf"|umbrella: {ID}(?:, {ID})*")
BINDINGS = set("""MC-1 MC-3 MC-4 MC-5 MC-6 MC-9 MC-10 MC-12 PW-1 PW-2 PW-4 PW-5 PW-6
                  LR-1 LR-2 LR-4 LR-9 LR-10 LR-11 LR-13 LR-14""".split())
HISTORIC = {f"D{i}" for i in range(1, 34)} | {f"D-V2-{i}" for i in range(1, 19)}
FIELDS = ("Date", "By", "Kind", "Status", "Supersedes", "Owner's words",
          "Why", "Need", "Floor", "Margin", "Source")
EXCEPTION = "# exception: PW-6 L2,L4 until Q6"


@dataclass
class Inputs:
    data: dict
    kinds: dict
    bases: dict
    sizes: dict
    pins: dict


def load(pins, sdr=False):
    kinds = {}
    for pattern, kind in LINT_SETS.items():
        if sdr or not kind.startswith("sdr"):
            for path in ROOT.glob(pattern):
                kinds[path.relative_to(ROOT).as_posix()] = kind
    paths = set(kinds) | {IDS, LOG, A, V2, SDR, PENDING, PACKAGE, *GATES,
                          FROZEN + "SHA256SUMS", *(FROZEN + k for k in pins)}
    data = {p: (ROOT / p).read_bytes() for p in paths if (ROOT / p).is_file()}
    bases, sizes = {}, {}
    with history(ROOT) as read:
        for p in (IDS, LOG, PENDING):
            baseline = read(p)
            if baseline is None:
                copy = HERE + "baseline/" + Path(p).name
                baseline = (ROOT / copy).read_bytes()
                previous = read(copy, "HEAD")
                if previous is not None:
                    bases[p, "previous"] = previous
            bases[p, "base"] = baseline
            committed = read(p, "HEAD")
            if committed is not None:
                bases[p, "HEAD"] = committed
        for p, kind in kinds.items():
            if not kind.endswith("log"):
                old = read(p)
                if old is not None:
                    sizes[p] = len(old)
    return Inputs(data, kinds, bases, sizes, pins)


def cells(line):
    return [s.strip() for s in line.strip().removeprefix("|").removesuffix("|").split("|")]


def sentences(text):
    text = re.sub(r"\b(?:e\.g|i\.e|p|Fig|Rev|Sec|etc|Dr)\.", "abbr", text)
    return len(re.split(r'[.!?][*_"”)]*\s+(?=[*_"“]*[A-Z0-9])', text.strip()))


def ledger(text, fail):
    states, last = {}, defaultdict(int)
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("#") or not line:
            continue
        parts = line.split(" | ")
        key, state = (parts + [""])[:2]
        if (len(parts) != 5 or not all(parts) or not re.fullmatch(ID, key)
                or state not in ("issued", "withdrawn", "issued (no row)")):
            fail(5, IDS, n, "invalid ledger entry " + key)
            continue
        prefix, num = re.fullmatch(r"(.*?)(\d+)", key).groups()
        if state == "issued (no row)" and key != "LR-12":
            fail(5, IDS, n, "unknown checker-only id " + key)
        if int(num) <= last[prefix]:
            fail(5, IDS, n, "duplicate or nonascending " + key)
        last[prefix] = int(num)
        states[key] = state
    return states


@dataclass
class Row:
    file: str
    n: int
    key: str
    text: str
    status: str

    @property
    def redirect(self):
        return self.status.startswith("moved to ")


def requirements(path, text, pending, exempt, fail):
    header = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            header = []
            continue
        c = cells(line)
        if not c or re.match(r":?-+", c[0]):
            continue
        if c[0].lower() == "id":
            header = c
            if "file " + path not in pending and [v.lower() for v in c] != ["id", "requirement", "source", "status"]:
                fail(1, path, n, "expected id, requirement, source, status header")
            continue
        key = c[0]
        if path == SDR and not header:  # bench limits are references
            continue
        if not header and not re.fullmatch(ID, key):
            continue
        if path == V2 and "file " + V2 in pending and len(header) == 2 and header[1] == "Requirement" and re.fullmatch("V2-[1234589]", key):
            continue  # X14 section 2 restates the rule table
        if path == V2 and "file " + V2 in pending and key in ("VT-6", "VT-12", "VT-10 (addition)", "VT-23 (addition)") and len(header) == 3:
            continue  # X14 amendments
        if not re.fullmatch(LOCAL if path == SDR else ID, key):
            fail(1, path, n, "invalid id " + key)
            continue
        legacy = key in pending and key in HISTORIC and not c[-1].startswith("moved to ")
        status = c[-1] if len(c) == 4 and not legacy else ""
        row = Row(path, n, key, c[1] if len(c) > 1 else "", status)
        if row.redirect and key in pending and path in (A, V2):
            fail(5, path, n, key + " redirect remains in PENDING")
        if key in pending and path in (A, V2) and not row.redirect:
            if len(c) == 4 and key not in HISTORIC:
                fail(5, path, n, key + " migrated row remains in PENDING")
            yield row
            continue
        if len(c) != 4 or not all(c) or not line.endswith("|") or r"\|" in line:
            fail(1, path, n, key + " requires four nonempty cells without escaped pipes")
        elif not STATUS.fullmatch(re.sub(LOCAL, "PR-1", status) if path == SDR else status):
            fail(1, path, n, key + " invalid status " + status)
        if not (key == "PW-6" and exempt):
            if len(row.text) > 400 or sentences(row.text) > 3:
                fail(2, path, n, key + " exceeds 400 characters or three sentences")
            if re.search(r"""\b(?:\d{4}[-/]\d\d?[-/]\d\d?|owner|Jerry|Tian)\b|["“”‘]|(?<!\w)'[^']+'""", row.text, re.I):
                fail(4, path, n, key + " date, quotation or owner in requirement")
        yield row


def decisions(path, text, fail):
    for n, line in enumerate(text.splitlines(), 1):
        if re.match(r"^### D\S*\s*$", line) and not re.fullmatch(DEC, line[4:].strip()):
            fail(3, path, n, "invalid decision id")
        if line.startswith("| D") and re.match(r"^\| D(?:-|\d)", line):
            if not re.fullmatch(DEC, cells(line)[0]) or not line.endswith("|") or r"\|" in line:
                fail(3, path, n, "malformed decision row")
    sections = re.split(r"^### (" + DEC + r")\s*$", text, flags=re.M)
    keys = sections[1::2]
    ids = re.findall(r"^\| (" + DEC + r") \|", text, re.M)
    if ids != keys or not keys or len(keys) != len(set(keys)):
        fail(3, path, 1, "decision headings and rows differ")
    for key, body in zip(keys, sections[2::2]):
        n = text[:text.index("### " + key)].count("\n") + 1
        tables = [cells(line) for line in body.splitlines() if line.startswith("|")]
        header = ["ID", "Question", "Decision", "Affects"]
        if path == LOG and key in HISTORIC:
            header = ["ID", "Decision", "Recommendation"]
            if "-" not in key and key != "D29":
                header.append("Affects")
        if (len(tables) < 3 or tables[0] != header or len(tables[2]) != len(header)
                or not all(tables[2]) or tables[2][0] != key):
            fail(3, path, n, key + " wrong heading or decision cells")
        values = {}
        for field in FIELDS:
            matches = [c for c in tables if c[0] == field]
            if len(matches) != 1 or len(matches[0]) != 2 or not matches[0][1]:
                fail(3, path, n, key + " missing or malformed " + field)
            else:
                values[field] = matches[0][1]
        for field, choices in {
            "By": {"owner", "spec lead", "not recorded", "owner for rulings, author with both reviewers for closures"},
            "Kind": {"owner decision", "delegated decision", "proposal", "cleanup approval and disposition review"},
        }.items():
            if field in values and values[field] not in choices:
                fail(3, path, n, key + " unknown " + field)
        try:
            date.fromisoformat(values.get("Date", "")[:10])
        except ValueError:
            fail(3, path, n, key + " invalid date")
        words = values.get("Owner's words", "")
        if words != "not recorded" and (not re.search('"[^"]+"', words) or words.count('"') % 2):
            fail(3, path, n, key + " expected quotation or not recorded")
        status = values.get("Status", "")
        if not re.fullmatch(r"decided(?: by .+)?|open(?: \(.+\))?|superseded (?:in part )?by .+|pending \(open, .+\)", status):
            fail(3, path, n, key + " invalid decision status")
        yield Row(path, n, key, body, status), values.get("Supersedes", "")


# Match only ledger families, never arbitrary BOM/simulation labels.
REF = re.compile(rf"(?<![\w-])(?P<p>{PREFIX}-|D-V2-|D)(?P<n>[1-9]\d*)\b"
                 r"(?P<tail>(?:(?:\s+to\s+|\.\.|[-–/])(?:(?P=p))?[1-9]\d*\b)*)")


def references(text, decisions=True):
    for match in REF.finditer(text):
        p, start, tail = match.groups()
        if p == "D" and (not decisions or re.search(r"\bpin[s]? $", text[:match.start()], re.I)):
            continue
        yield p + start, False
        lo = int(start)
        for sep, num in re.findall(rf"( to |\.\.|[-–/])(?:{p})?(\d+)", tail):
            hi = int(num)
            if sep != "/" and hi - lo > 1000:
                yield p + "range-too-large", False
            elif sep != "/" and lo < hi:
                for i in range(lo + 1, hi):
                    yield p + str(i), True
            yield p + num, False
            lo = hi


def resolve(path, key, index):
    seen = set()
    while (path, key) in index and (path, key) not in seen:
        seen.add((path, key))
        row = index[path, key]
        if not row.redirect:
            return row
        target, mark, key = row.status[9:].partition("#")
        if not mark:
            break
        path = (Path(path).parent / target).as_posix() if "/" not in target else target
    return None


def binding(text, index, fail):
    lines = [s for s in text.splitlines() if "these rows of [afe.md]" in s]
    if len(lines) != 1 or not re.match(r"^\|\s*Board rules\s*\|", lines[0]):
        fail(6, SDR, 1, "missing or ambiguous Board rules anchor")
        return
    actual = {k for k, _ in references(lines[0], False)}
    if actual != BINDINGS:
        fail(6, SDR, 1, "21 Board rules differ: " + ", ".join(sorted(actual ^ BINDINGS)))
    for key in sorted(BINDINGS):
        row = resolve(A, key, index)
        if not row or row.status.startswith(("withdrawn", "superseded by")):
            fail(6, A, 1, "unresolved Board rules binding " + key)
        elif key == "PW-2" and ("PW-2 where a rail is made" not in lines[0]
                                or not re.search(r"\brail\b[^.]*\bmade\b", row.text, re.I)):
            fail(6, row.file, row.n, "PW-2 where a rail is made")
        elif key == "MC-1" and ("MC-1's standoff requirement" not in text
                                or not re.search(r"\bstandoffs?\b", row.text, re.I)):
            fail(6, row.file, row.n, "MC-1 standoff anchor")


def citations(path, text, states, index, fail):
    for n, line in enumerate(text.splitlines(), 1):
        if path == SDR:
            for local in re.findall(rf"\b{LOCAL}\b", line):
                if (SDR, local) not in index and not local.startswith("PR-"):
                    fail(6, path, n, "unresolved SDR id " + local)
        for key, interior in references(line, path != SDR):
            if path == SDR and ((SDR, key) in index or key.startswith("D-V2-")):
                continue
            if path.endswith("j602-correction-plan.md") and key == "D101" and "CH1's D101" in line:
                continue  # diode, not a decision
            if states.get(key) == "withdrawn" and re.search(rf"\b{key} (?:was )?dropped\b", line):
                continue
            if key == "LR-15" and path == LOG and "start at LR-15" in line:
                continue  # D39 names the first reserved number
            if states.get(key) == "issued (no row)" or (interior and states.get(key) == "withdrawn"):
                continue
            if states.get(key) == "withdrawn":
                if not (line.startswith("| " + key + " |") and "withdrawn (" in line):
                    fail(6, path, n, "withdrawn id " + key)
                continue
            if (path, key) in index:
                ok = resolve(path, key, index)
            else:
                ok = any(k == key and f not in (SDR, SLOG) and not r.redirect for (f, k), r in index.items())
            if not ok:
                fail(6, path, n, "unresolved " + key)


def relationships(rows, replaces, pending, fail, log=LOG):
    current = {row.key: row for row in rows if not row.redirect}
    forward, reverse = set(), set()
    for key, row in current.items():
        status = row.status
        if status.startswith("pending D"):
            target = current.get(status.split()[1])
            if not target or target.file != log or not re.match(r"(open\b|pending \(open\b)", target.status):
                fail(7, row.file, row.n, key + " must name an open decision")
        if "superseded" in status:
            tail = status.split("superseded", 1)[1].split(" (D39 Q-A)")[0]
            if not re.fullmatch(DEC, key) and status.startswith("superseded by "):
                tail = tail.partition("(")[2]
            for decision in re.findall(rf"\b{DEC}\b", tail):
                forward.add((key, decision))
    for decision, clause in replaces.items():
        if clause == "—":
            continue
        pattern = ID if log == LOG else rf"(?:{LOCAL}|{DEC})"
        targets = re.findall(rf"(?<![\w-]){pattern}\b", re.sub(r"\([^)]*\)", "", clause.split(" for ")[0]))
        if not targets:
            fail(7, log, 1, decision + " invalid Supersedes")
        reverse.update((k, decision) for k in targets)
    for key, dec in sorted(forward ^ reverse):
        if (key, dec) == ("LR-11", "D30") and key in pending and (key, dec) in reverse:
            continue
        fail(7, log, 1, f"status/Supersedes disagree for {key} and {dec}")


def anchors(text):
    found = set(re.findall(r'<[^>]+(?:name|id)=["\x27]([^"\x27]+)', text))
    for title in re.findall(r"^#{1,6}\s+(.+)$", text, re.M):
        title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", title)
        slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        key, i = slug, 0
        while key in found:
            i += 1
            key = f"{slug}-{i}"
        found.add(key)
    return found


def links(path, text, data, fail):
    if path.startswith("hardware/sdr-") and "/reviews/" in path:
        return
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("\x60\x60\x60", "~~~")):
            fenced = not fenced
        if fenced:
            continue
        line = re.sub(r"\x60[^\x60]*\x60", "", line)
        for target in re.findall(r"(?:\]\(|^\s*\[[^]]+\]:\s*)<?([^<>\s)]+)", line):
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue
            dest = (ROOT / path).parent / unquote(url.path) if url.path else ROOT / path
            try:
                name = dest.resolve().relative_to(ROOT).as_posix()
            except ValueError:
                name = ""
            if not name or (name not in data and not dest.exists()):
                fail(8, path, n, "missing link " + target)
            elif url.fragment and dest.suffix == ".md":
                body = data[name].decode() if name in data else dest.read_text()
                if unquote(url.fragment) not in anchors(body):
                    fail(8, path, n, "missing anchor " + target)


def frozen(data, pins, fail):
    manifest = FROZEN + "SHA256SUMS"
    if sorted(line.split() for line in data.get(manifest, b"").decode().splitlines()) != sorted(
            [digest, name] for name, digest in pins.items()):
        fail(9, manifest, 1, "hash manifest differs from pins")
    for name, digest in pins.items():
        path = FROZEN + name
        if (ROOT / path).is_symlink() or hashlib.sha256(data.get(path, b"")).hexdigest() != digest:
            fail(9, path, 1, "snapshot hash mismatch")
    for path in GATES:
        try:
            tree = ast.parse(data[path])
            # Read only the two string assignments, without importing PCB dependencies.
            strings = {}
            for node in tree.body:
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                    key = node.targets[0].id
                    if key in ("AFE", "RULE_DOC"):
                        value = node.value
                        if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
                            strings[key] = strings[value.left.id] + ast.literal_eval(value.right)
                        else:
                            strings[key] = ast.literal_eval(value)
            if strings["RULE_DOC"] != FROZEN + "afe.md":
                raise ValueError
        except (KeyError, ValueError, AttributeError, SyntaxError, TypeError):
            fail(9, path, 1, "invalid RULE_DOC")
    try:
        # Use the same FILES contract as the existing package test, from fresh source.
        env = {"__file__": str(ROOT / PACKAGE), "__name__": "check_package"}
        exec(compile(data[PACKAGE], PACKAGE, "exec"), env)
        for name in pins:
            sources = [src for src, dest in env["FILES"] if dest == "docs/" + name]
            if sources != [ROOT / FROZEN / name]:
                fail(9, PACKAGE, 1, "wrong package source for " + name)
    except Exception as exc:
        fail(9, PACKAGE, 1, "cannot read FILES: " + str(exc))


def lint(inputs, files=None):
    data, kinds = inputs.data, inputs.kinds
    findings = []

    def fail(check, path, n, message):
        findings.append(f"L{check} {path}:{n} {message}")

    for key in (A, V2, LOG, IDS, PENDING, SDR):
        if key not in data or (key != PENDING and not data[key]):
            fail(10 if key == LOG else 6 if key == SDR else 5, key, 1, "missing or empty input")
    pending = set(data.get(PENDING, b"").decode().splitlines())
    if len(pending) != len(data.get(PENDING, b"").splitlines()):
        fail(5, PENDING, 1, "duplicate staging entry")
    for (path, _), base in inputs.bases.items():
        if path == PENDING:
            for key in sorted(pending - set(base.decode().splitlines())):
                fail(5, path, 1, "PENDING grew: " + key)
        elif not data.get(path, b"").startswith(base):
            now = data.get(path, b"").splitlines(keepends=True)
            n = next(i for i, line in enumerate(base.splitlines(keepends=True), 1)
                     if i > len(now) or now[i - 1] != line)
            fail(10 if path == LOG else 5, path, n, "changed append-only content")
    ledger_text = data.get(IDS, b"").decode()
    states = ledger(ledger_text, fail)
    rows, replaces = [], {}
    sdr_rows, sdr_replaces = [], {}
    for path, kind in kinds.items():
        text = data.get(path, b"").decode()
        if not files or path in files:
            links(path, text, data, fail)
        if "file " + path not in pending and not kind.endswith("log"):
            cap = {A: 60000, RULES: 25000}.get(path, inputs.sizes.get(path))
            if cap is not None and len(data.get(path, b"")) > cap:
                fail(2, path, 1, f"file exceeds {cap} bytes")
        if kind.endswith("requirements"):
            target = sdr_rows if path == SDR else rows
            target.extend(requirements(path, text, set() if path == SDR else pending,
                                       EXCEPTION in ledger_text.splitlines(), fail))
        elif kind.endswith("log"):
            for row, clause in decisions(path, text, fail):
                if path == LOG:
                    rows.append(row)
                    replaces[row.key] = clause
                else:
                    sdr_rows.append(row)
                    sdr_replaces[row.key] = clause
        elif kind == "sdr-contract":
            for n, line in enumerate(text.splitlines(), 1):
                if line.startswith("|") and any(len(c) > 400 for c in cells(line)):
                    fail(2, path, n, "contract cell exceeds 400 characters")

    index = {(r.file, r.key): r for r in rows + sdr_rows}
    if SDR in kinds:
        issued = Counter(re.findall(r"^# SDR \| (\S+)$", ledger_text, re.M))
        found = Counter(r.key for r in sdr_rows if r.file == SDR and not r.redirect)
        for key in sorted(issued.keys() | found.keys()):
            if issued[key] != 1 or found[key] != 1:
                fail(5, SDR, 1, "SDR ledger/definition mismatch " + key)
        relationships(sdr_rows, sdr_replaces, set(), fail, SLOG)
    defs = defaultdict(list)
    for row in rows:
        if row.key not in states:
            fail(5, row.file, row.n, "unlisted " + row.key)
        if row.redirect:
            target = resolve(row.file, row.key, index)
            if (not target or target.key != row.key or
                    (target.file != LOG and not target.status.startswith(("live", "umbrella:", "pending ", "superseded in part")))):
                fail(6, row.file, row.n, "broken redirect " + row.status)
        elif not row.status.startswith("withdrawn"):
            defs[row.key].append(row.file)
    for key, state in states.items():
        locations = defs[key]
        if key in HISTORIC and key in pending:
            expected = sorted([LOG, V2 if key.startswith("D-V2-") else A])
            ok = sorted(locations) == expected
        else:
            ok = len(locations) == int(state == "issued")
            if key in HISTORIC:
                source = V2 if key.startswith("D-V2-") else A
                original = index.get((source, key))
                ok = ok and locations == [LOG] and original is not None and original.redirect
        if not ok:
            fail(5, IDS, 1, f"{key} unexpected definitions {locations}")
    for path, kind in kinds.items():
        if kind in ("requirements", "log", "process", "sdr-requirements"):
            citations(path, data.get(path, b"").decode(), states, index, fail)
    binding(data.get(SDR, b"").decode(), index, fail)
    relationships(rows, replaces, pending, fail)
    frozen(data, inputs.pins, fail)
    if files:
        # Global invariants always run. Scope local formatting/size/link findings.
        findings = [f for f in findings if f.split()[0] not in {"L1", "L2", "L3", "L4", "L8"}
                    or any(f.startswith(f.split()[0] + " " + p + ":") for p in files)]
    return sorted(set(findings))


def check(pins, sdr=False, files=None):
    try:
        return lint(load(pins, sdr), files)
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        return [f"L5/L10 input or Git baseline unavailable: {exc}"]
