"""AFE document checks. Read inputs once so broken copies never touch the checkout."""
import ast
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

import doc_history
from doc_history import history

ROOT = Path(__file__).resolve().parents[4]
AFE = "hardware/afe-proto/"
HERE = AFE + "tests/docs/"
A, V2, RULES = "docs/afe.md", "docs/afe-v2.md", "docs/afe-rules.md"
LOG, IDS, PENDING = "docs/afe-decisions.md", "docs/afe-ids.txt", HERE + "PENDING"
SDR, SLOG = "docs/sdr-requirements.md", "docs/sdr-decisions.md"
SIDS, INTERFACE = "docs/sdr-ids.txt", "docs/sdr-interface.md"
CAPS = {A: 60000, RULES: 25000, SDR: 11000, INTERFACE: 17000}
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
    SDR: "sdr-requirements", SLOG: "sdr-log", INTERFACE: "sdr-contract",
    "hardware/sdr-design/**/*.md": "sdr-links", "hardware/sdr-acceptance/**/*.md": "sdr-links",
}
DEC = r"D(?:-V2-)?[1-9]\d*"
PREFIX = r"(?:SM|SC|DF|AW|PA|PR|PW|CA|EN|MC|LR(?:3[ab])?|VT|AN|P2|V2)"
ID = rf"(?:{DEC}|{PREFIX}-[1-9]\d*)"
LOCAL = r"(?:SY|RX|TX|CO|CK|PR|LK)-[1-9]\d*"
SD = r"SD-[1-9]\d*"
SD_HEADER = ["ID", "Date", "By", "Kind", "Question", "Decision", "Reason",
             "Owner's words", "Affects", "Supersedes", "Status"]


def status_pattern(key, decision):
    return re.compile(
        rf"live|pending {decision}|superseded in part by {decision}|superseded by {key} \({decision}\)"
        rf"|moved to [^#\s]+#{key}|withdrawn \((?:{decision}|[0-9a-f]{{7,40}})\)"
        rf"|umbrella: {key}(?:, {key})*")


STATUS = status_pattern(ID, DEC)
SDR_STATUS = status_pattern(LOCAL, SD)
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
    transitions: list = field(default_factory=list)


def load(pins, sdr=False):
    kinds = {}
    for pattern, kind in LINT_SETS.items():
        if sdr or not kind.startswith("sdr"):
            for path in ROOT.glob(pattern):
                kinds[path.relative_to(ROOT).as_posix()] = kind
    paths = set(kinds) | {IDS, LOG, A, V2, SDR, PENDING, PACKAGE, *GATES,
                          FROZEN + "SHA256SUMS", *(FROZEN + k for k in pins)}
    if sdr:
        # An absent required file would otherwise disappear from glob results.
        for path in (SDR, SLOG, INTERFACE):
            kinds[path] = LINT_SETS[path]
        paths.update((SIDS, SLOG, INTERFACE))
    data = {p: (ROOT / p).read_bytes() for p in paths if (ROOT / p).is_file()}
    bases, sizes = {}, {}
    transitions = []
    with history(ROOT) as (read, edges):
        bases[LOG, "START"] = read(LOG, doc_history.START)
        for p in (IDS, LOG, PENDING):
            copy = HERE + "baseline/" + Path(p).name
            bases[p, "baseline"] = (ROOT / copy).read_bytes()
            bases[p, "HEAD"] = read(p, "HEAD")
            versions = {rev: read(p, rev) for rev in {r for edge in edges for r in edge}}
            for parent, child in edges:
                before, after = versions[parent], versions[child]
                if before != after or before is None:
                    transitions.append((p, parent, child, before, after))
            bases[p, "baseline at HEAD"] = read(copy, "HEAD")
            base = read(p)
            if base is not None:
                bases[p, "merge-base"] = base
        for p, kind in kinds.items():
            if not kind.endswith("log"):
                old = read(p)
                if old is not None:
                    sizes[p] = len(old)
    return Inputs(data, kinds, bases, sizes, pins, transitions)


def cells(line):
    return [s.strip() for s in line.strip().removeprefix("|").removesuffix("|").split("|")]


def sentences(text):
    text = re.sub(r"\b(?:e\.g|i\.e|p|Fig|Rev|Sec|etc|Dr)\.", "abbr", text)
    return len(re.split(r'[.!?][*_"”)]*\s+(?=[*_"“]*[A-Za-z0-9])', text.strip()))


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
        # A later withdrawal leaves the issuance and high-water mark intact.
        if state == "withdrawn" and states.get(key) == "issued":
            states[key] = state
            continue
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


MONTH_DATE = re.compile(
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s+\d{1,4}\b", re.I)


def requirements(path, text, pending, exempt, fail, summaries):
    header = []
    valid_id, valid_status = (LOCAL, SDR_STATUS) if path == SDR else (ID, STATUS)
    for n, line in enumerate(text.splitlines(), 1):
        if not line.lstrip().startswith("|"):
            header = []
            continue
        c = cells(line)
        if all(re.fullmatch(r":?-+:?", v) for v in c):
            continue
        labels = [v.lower() for v in c]
        if labels[0] == "id" or (not re.fullmatch(valid_id, c[0]) and
                                 labels[1:] == ["requirement", "source", "status"]):
            header = c
            if "file " + path not in pending and labels != ["id", "requirement", "source", "status"]:
                fail(1, path, n, "expected id, requirement, source, status header")
            continue
        key = c[0]
        if path == SDR and not header:  # bench limits are references
            continue
        if not header and not re.fullmatch(ID, key):
            continue
        if path == V2 and "file " + V2 in pending and summaries[line]:
            summaries[line] -= 1
            continue
        if not re.fullmatch(valid_id, key):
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
        elif not valid_status.fullmatch(status):
            fail(1, path, n, key + " invalid status " + status)
        if not (key == "PW-6" and exempt):
            if len(row.text) > 400 or sentences(row.text) > 3:
                fail(2, path, n, key + " exceeds 400 characters or three sentences")
            # SDR assigns approval duties to a role (SY-19..22). L4 still
            # rejects personal names, past attribution, quotations and dates.
            wording = row.text
            if path == SDR:
                wording = re.sub(r"\b(?:goes to the owner|the owner(?: decides|'s (?:word|approvals|decision)))\b",
                                 "the approver", wording, flags=re.I)
            if MONTH_DATE.search(row.text) or re.search(
                    r"""\b(?:\d{4}[-/]\d\d?[-/]\d\d?|owner|Jerry|Tian)\b|["“”‘]|(?<!\w)'[^']+'""", wording, re.I):
                fail(4, path, n, key + " date, quotation or owner in requirement")
        yield row


def decisions(path, text, fail):
    ids = []
    for n, line in enumerate(text.splitlines(), 1):
        if re.match(r"^### D\S*\s*$", line) and not re.fullmatch(DEC, line[4:].strip()):
            fail(3, path, n, "invalid decision id")
        if re.match(r"^\s*\|\s*D(?:-|\d)", line):
            ids.append(cells(line)[0])
            if not re.fullmatch(DEC, ids[-1]) or not line.endswith("|") or r"\|" in line:
                fail(3, path, n, "malformed decision row")
    sections = re.split(r"^### (" + DEC + r")\s*$", text, flags=re.M)
    keys = sections[1::2]
    for key, count in Counter(ids).items():
        if count > 1:
            fail(5, path, 1, key + " duplicate decision definition")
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
            value = values.get("Date", "")
            iso = r"\d{4}-\d{2}-\d{2}"
            # The log includes dated confirmations and separately dated rulings.
            item = rf"{iso}(?: \([^()]+\))?"
            if not re.fullmatch(rf"{item}(?:, {item})*", value):
                raise ValueError
            for day in re.findall(iso, value):
                date.fromisoformat(day)
        except ValueError:
            fail(3, path, n, key + " invalid date")
        words = values.get("Owner's words", "")
        if words != "not recorded" and (not re.search('"[^"]+"', words) or words.count('"') % 2):
            fail(3, path, n, key + " expected quotation or not recorded")
        status = values.get("Status", "")
        if not re.fullmatch(r"decided(?: by .+)?|open(?: \(.+\))?|superseded (?:in part )?by .+|pending \(open, .+\)", status):
            fail(3, path, n, key + " invalid decision status")
        yield Row(path, n, key, body, status), values.get("Supersedes", "")


def sdr_decisions(text, fail):
    # The SDR log has one table. Column 10 names SD targets with optional
    # parenthetical scope, e.g. "SD-5 (cost), SD-2 (TX-1)".
    table = [(n, cells(line)) for n, line in outside_fences(text) if "|" in line]
    if not table or table[0][1] != SD_HEADER:
        fail(3, SLOG, table[0][0] if table else 1, "expected SDR decision header")
        return
    if (len(table) < 2 or table[1][0] != table[0][0] + 1 or len(table[1][1]) != len(SD_HEADER)
            or not all(re.fullmatch(r":?-+:?", c) for c in table[1][1])):
        fail(3, SLOG, table[0][0] + 1, "expected 11-column separator")
        return
    if len(table) == 2:
        fail(3, SLOG, table[0][0], "empty SDR decision table")
        return
    seen = set()
    last = 0
    for position, (n, parts) in enumerate(table[2:], 2):
        if n != table[0][0] + position:
            fail(3, SLOG, n, "expected one continuous SDR decision table")
            return
        if len(parts) != len(SD_HEADER) or not all(parts):
            fail(3, SLOG, n, "expected 11 decision cells with values")
            continue
        key = parts[0]
        if not re.fullmatch(SD, key):
            fail(3, SLOG, n, "invalid SDR decision id " + key)
            continue
        number = int(key[3:])
        if key in seen:
            fail(3, SLOG, n, "duplicate decision " + key)
        elif number <= last:
            fail(3, SLOG, n, "nonascending decision " + key)
        seen.add(key)
        last = number
        yield Row(SLOG, n, key, parts[5], parts[10]), parts[9]


def sdr_ledger(text, rows, fail):
    # x1 owns the four-field ledger. The commented AFE inventory predates SY.
    states = {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        key = parts[0]
        if (len(parts) != 4 or not re.fullmatch(rf"{LOCAL}|{SD}", key)
                or parts[1] not in ("issued", "withdrawn") or key in states):
            fail(3 if key.startswith("SD-") else 5, SIDS, n, "invalid SDR ledger entry " + key)
            continue
        states[key] = parts[1]
    found = Counter(row.key for row in rows
                    if row.file == SLOG or not (row.redirect or row.status.startswith("withdrawn")))
    for key in sorted(states.keys() | found.keys()):
        if found[key] != int(states.get(key) == "issued"):
            decision = key.startswith("SD-")
            fail(3 if decision else 5, SLOG if decision else SDR, 1, "SDR ledger/definition mismatch " + key)


# Match only ledger families, never arbitrary BOM/simulation labels.
REF = re.compile(rf"(?<![\w-])(?P<p>{PREFIX}-|D-V2-|D)(?P<n>[1-9]\d*)\b"
                 r"(?P<tail>(?:(?:\s+to\s+|\.\.|[-–/])(?:(?P=p))?[1-9]\d*\b)*)")


def references(text, decisions=True):
    for match in REF.finditer(text):
        p, start, tail = match.groups()
        if not decisions and p in ("D", "D-V2-"):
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


def resolve(path, key, index, first=None):
    seen = set()
    while (path, key) in index and (path, key) not in seen:
        seen.add((path, key))
        candidates = index[path, key]
        if first is None and len(candidates) != 1:
            return None
        row = first or candidates[0]
        first = None
        if not row.redirect:
            return row
        target, mark, key = row.status[9:].partition("#")
        if not mark:
            break
        target = (Path(path).parent / target).as_posix() if "/" not in target else target
        if (path in (SDR, SLOG)) != (target in (SDR, SLOG)):
            return None  # AFE and SDR can both define PR-1.
        path = target
    return None


def binding(text, index, fail):
    anchor = "these rows of [afe.md]"
    lines = [line for _, line in outside_fences(text) if anchor in line]
    # Both the former Board rules table and SY-9 put the binding in cell two.
    parts = cells(lines[0]) if len(lines) == 1 and lines[0].lstrip().startswith("|") else []
    if len(parts) < 2 or anchor not in parts[1] or lines[0].count(anchor) != 1:
        fail(6, SDR, 1, "missing or ambiguous Board rules anchor")
        return
    actual = {k for k, _ in references(parts[1], False)}
    if actual != BINDINGS:
        fail(6, SDR, 1, "21 Board rules differ: " + ", ".join(sorted(actual ^ BINDINGS)))
    for key in sorted(BINDINGS):
        row = resolve(A, key, index)
        if not row or row.status.startswith(("withdrawn", "superseded by")):
            fail(6, A, 1, "unresolved Board rules binding " + key)
        elif key == "PW-2" and ("PW-2 where a rail is made" not in parts[1]
                                or not re.search(r"\brail\b[^.]*\bmade\b", row.text, re.I)):
            fail(6, row.file, row.n, "PW-2 where a rail is made")
        elif key == "MC-1" and ("MC-1's standoff requirement" not in text
                                or not re.search(r"\bstandoffs?\b", row.text, re.I)):
            fail(6, row.file, row.n, "MC-1 standoff anchor")


def citation_text(path, line, states):
    # Mask only the historical occurrence. Identify V2 rows by their text so
    # that moving a row during migration does not move its exception elsewhere.
    if path == V2:
        if line.startswith("| **SC-11**: a second range"):
            line = re.sub(r"(?<=No range selection, so )D[1-9]\d* and D[1-9]\d* are free\b", "", line, count=1)
        elif line.startswith("| **PA-3, PA-4**: the ratio switch's Due pin "):
            line = re.sub(r"(?<=Due pin )D40\b", "", line, count=1)
        elif line.startswith("| V2-8 | **A cheap DC precision ADC.**"):
            line = line.replace("version 1 bus pins D33 to D37.", "", 1)
    elif path == AFE + "docs/j602-correction-plan.md":
        line = re.sub(r"\bCH1's D101\b", "", line)
    elif path == LOG:
        return line.replace("New common rules start at LR-15 and board rules", "", 1)
    elif path == A and line.startswith("| SC-3 |"):
        # SC-3's original parenthesis names the retired mode twice.
        line = line.replace("the 20 to 30 kΩ input existed only for SM-5)", "", 1)

    def drop_note(match):
        return "" if states.get(match[1]) == "withdrawn" else match[0]

    line = re.sub(rf"(?<![\w-])({ID}) (?:was )?dropped\b", drop_note, line)
    if re.search(r"\|\s*withdrawn \([^)]+\)\s*\|\s*$", line):
        # Only the defining cell of a withdrawal row is exempt.
        line = re.sub(rf"^\s*\|\s*({ID})\s*\|", drop_note, line, count=1)
    return line


def citations(path, text, states, index, fail, frozen_rows=()):
    for n, line in enumerate(text.splitlines(), 1):
        refs = references(citation_text(path, line, states), path != SDR)
        if path == SDR:
            for local in re.findall(rf"\b(?:{LOCAL}|{SD})\b", line):
                target = SLOG if local.startswith("SD-") else SDR
                if (target, local) not in index:
                    fail(6, path, n, "unresolved SDR id " + local)
        for key, interior in refs:
            if path == SDR and re.fullmatch(LOCAL, key):
                continue
            if states.get(key) == "issued (no row)" or (interior and states.get(key) == "withdrawn"):
                continue
            if states.get(key) == "withdrawn":
                if n not in frozen_rows:
                    fail(6, path, n, "withdrawn id " + key)
                continue
            if (path, key) in index:
                ok = resolve(path, key, index)
            else:
                ok = any(k == key and f not in (SDR, SLOG) and not r.redirect
                         for (f, k), group in index.items() for r in group)
            if not ok:
                fail(6, path, n, "unresolved " + key)


# Historical phrasing where an ID describes scope or evidence instead of a target.
SUPERSEDES_EXCEPTIONS = {
    "D31": ("D3 for AW-3", "D3"),
    "D19": ("confirmed by D39 Q-A", ""),
}


def relationships(rows, replaces, pending, fail, log=LOG):
    current = {row.key: row for row in rows if not row.redirect}
    # During coexistence only the log owns decision status.
    current.update((row.key, row) for row in rows if row.file == log)
    decision_id = SD if log == SLOG else DEC
    forward, reverse = set(), set()
    for key, row in current.items():
        status = row.status
        if status.startswith("pending SD-" if log == SLOG else "pending D"):
            target = current.get(status.split()[1])
            if not target or target.file != log or not re.match(r"(open\b|pending \(open\b)", target.status):
                fail(7, row.file, row.n, key + " must name an open decision")
        if "superseded" in status:
            tail = status.split("superseded", 1)[1].split(" (D39 Q-A)")[0]
            if not re.fullmatch(decision_id, key) and status.startswith("superseded by "):
                tail = tail.partition("(")[2]
            for decision in re.findall(rf"\b{decision_id}\b", tail):
                forward.add((key, decision))
    for decision, clause in replaces.items():
        if clause == ("none" if log == SLOG else "—"):
            continue
        pattern = ID if log == LOG else SD
        if log == LOG and decision in SUPERSEDES_EXCEPTIONS:
            phrase, target = SUPERSEDES_EXCEPTIONS[decision]
            clause = clause.replace(phrase, target)
        targets = re.findall(rf"(?<![\w-]){pattern}\b", clause)
        if not targets:
            fail(7, log, 1, decision + " invalid Supersedes")
        reverse.update((k, decision) for k in targets)
    for key, dec in sorted(forward ^ reverse):
        if (key, dec) == ("LR-11", "D30") and key in pending and (key, dec) in reverse:
            continue
        fail(7, log, 1, f"status/Supersedes disagree for {key} and {dec}")


def outside_fences(text):
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
        elif start := re.match(r" {0,3}(\x60{3,}|~{3,})", line):
            fence = start[1]
        else:
            yield n, line


def anchors(text):
    text = "\n".join(line for _, line in outside_fences(text))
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
    for n, line in outside_fences(text):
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


def check_originals(data, pending, fail):
    def originals(path):
        result = defaultdict(list)
        for n, line in enumerate(data.get(path, b"").splitlines(keepends=True), 1):
            match = re.match(rb"^\s*\|\s*(D(?:-V2-)?\d+)\s*\|", line)
            if match:
                result[match[1].decode()].append((n, line))
        return result

    frozen_rows = defaultdict(set)
    log = originals(LOG)
    for source in (A, V2):
        live = originals(source)
        snapshot = originals(FROZEN + Path(source).name)
        for key, rows in snapshot.items():
            original_n, expected = rows[0]
            if key not in pending:
                continue
            for path, actual in ((source, live), (LOG, log)):
                if not actual[key]:
                    # A missing row has no live line. Cite its pinned location.
                    fail(5, FROZEN + Path(source).name, original_n, key + " missing frozen decision row in " + path)
                for i, (n, line) in enumerate(actual[key]):
                    if i or line != expected:
                        fail(5, path, n, key + " must match the frozen decision row")
                    elif path == source:
                        frozen_rows[path].add(n)
    return frozen_rows


def stray_decisions(path, text, frozen_rows, fail):
    for n, line in outside_fences(text):
        heading = re.match(rf"^ {{0,3}}#{{1,6}}\s+({DEC})\b", line)
        if heading:
            fail(5, path, n, heading[1] + " decision section outside log")
        elif "|" in line and n not in frozen_rows:
            parts = cells(line)
            if re.fullmatch(DEC, parts[0]):
                key = parts[0]
                source = V2 if key.startswith("D-V2-") else A
                if (key in HISTORIC and path == source and len(parts) == 4
                        and parts[-1] in (f"moved to afe-decisions.md#{key}", f"moved to {LOG}#{key}")):
                    continue
                fail(5, path, n, parts[0] + " decision row outside log")


def transition(path, base, actual, rev, fail):
    if base is None or actual is None:
        fail(10 if path == LOG else 5, path, 1, "missing protected file against " + rev)
    elif path == PENDING:
        for key in sorted(set(actual.decode().splitlines()) - set(base.decode().splitlines())):
            fail(5, path, 1, f"PENDING grew: {key} against {rev}")
    elif not actual.startswith(base):
        now = actual.splitlines(keepends=True)
        n = next(i for i, line in enumerate(base.splitlines(keepends=True), 1)
                 if i > len(now) or now[i - 1] != line)
        fail(10 if path == LOG else 5, path, n, f"changed append-only content against {rev}")


def lint(inputs, files=None):
    data, kinds = inputs.data, inputs.kinds
    findings = []

    def fail(check, path, n, message):
        findings.append(f"L{check} {path}:{n} {message}")

    for key in (A, V2, LOG, IDS, PENDING, SDR):
        if key not in data or (key != PENDING and not data[key]):
            fail(10 if key == LOG else 6 if key == SDR else 5, key, 1, "missing or empty input")
    if SDR in kinds:
        for path, check in ((SLOG, 3), (SIDS, 5), (INTERFACE, 2)):
            if not data.get(path):
                fail(check, path, 1, "missing or empty input")
    pending = set(data.get(PENDING, b"").decode().splitlines())
    if len(pending) != len(data.get(PENDING, b"").splitlines()):
        fail(5, PENDING, 1, "duplicate staging entry")
    for (path, rev), base in inputs.bases.items():
        if rev in ("baseline", "baseline at HEAD"):
            expected = data.get(path) if rev == "baseline" else inputs.bases.get((path, "HEAD"))
            if base is None or base != expected:
                fail(10 if path == LOG else 5, path, 1, rev + " differs from live file")
            continue
        transition(path, base, data.get(path), rev, fail)
    for path, parent, child, before, after in inputs.transitions:
        transition(path, before, after, f"{parent[:12]} -> {child[:12]}", fail)
    ledger_text = data.get(IDS, b"").decode()
    states = ledger(ledger_text, fail)
    # X14 repeats seven V2 rules and amends four A tests. Allow exactly one
    # copy of each such line from the pinned V2 snapshot.
    snapshot = data.get(FROZEN + "afe-v2.md", b"").decode().splitlines()
    summaries = Counter(snapshot[50:57] + snapshot[162:166])
    rows, replaces = [], {}
    sdr_rows, sdr_replaces = [], {}
    for path, kind in kinds.items():
        text = data.get(path, b"").decode()
        if not files or path in files:
            links(path, text, data, fail)
        if "file " + path not in pending and not kind.endswith("log"):
            cap = CAPS.get(path, inputs.sizes.get(path))
            if cap is not None and len(data.get(path, b"")) > cap:
                fail(2, path, 1, f"file exceeds {cap} bytes")
        if kind.endswith("requirements"):
            target = sdr_rows if path == SDR else rows
            target.extend(requirements(path, text, set() if path == SDR else pending,
                                       EXCEPTION in ledger_text.splitlines(), fail, summaries))
        elif kind == "log":
            for row, clause in decisions(path, text, fail):
                rows.append(row)
                replaces[row.key] = clause
        elif kind == "sdr-log":
            for row, clause in sdr_decisions(text, fail):
                sdr_rows.append(row)
                sdr_replaces[row.key] = clause
        elif kind == "sdr-contract":
            for n, line in enumerate(text.splitlines(), 1):
                if line.startswith("|") and any(len(c) > 400 for c in cells(line)):
                    fail(2, path, n, "contract cell exceeds 400 characters")

    index = defaultdict(list)
    for row in rows + sdr_rows:
        index[row.file, row.key].append(row)
    for (path, key), group in index.items():
        if len(group) > 1 and any(r.redirect for r in group):
            fail(6, path, group[0].n, key + " ambiguous redirect")

    if SDR in kinds:
        sdr_ledger(data.get(SIDS, b"").decode(), sdr_rows, fail)
        relationships(sdr_rows, sdr_replaces, set(), fail, SLOG)
    defs = defaultdict(list)
    for row in rows:
        if row.key not in states:
            fail(5, row.file, row.n, "unlisted " + row.key)
        if row.redirect:
            target = resolve(row.file, row.key, index, row)
            if (not target or target.key != row.key or
                    (target.file != LOG and not target.status.startswith(("live", "umbrella:", "pending ", "superseded in part")))):
                fail(6, row.file, row.n, "broken redirect " + row.status)
        elif not row.status.startswith("withdrawn"):
            defs[row.key].append(row.file)
    frozen_rows = check_originals(data, pending, fail)
    # A refreshed baseline or an appended copy of an old row grants no exemption.
    start_log = inputs.bases.get((LOG, "START")) or b""
    if data.get(LOG, b"").startswith(start_log):
        frozen_rows[LOG] = {n for n, line in enumerate(start_log.splitlines(), 1)
                            if line.lstrip().startswith(b"|")}
    for key, state in states.items():
        locations = defs[key]
        if key in HISTORIC and key in pending:
            expected = sorted([LOG, V2 if key.startswith("D-V2-") else A])
            ok = sorted(locations) == expected
        else:
            ok = len(locations) == int(state == "issued")
            if key in HISTORIC:
                source = V2 if key.startswith("D-V2-") else A
                originals = index.get((source, key), [])
                ok = ok and locations == [LOG] and len(originals) == 1 and originals[0].redirect
        if not ok:
            fail(5, IDS, 1, f"{key} unexpected definitions {locations}")
    for path, kind in kinds.items():
        if kind in ("requirements", "log", "process", "links", "sdr-requirements"):
            text = data.get(path, b"").decode()
            if kind in ("requirements", "process", "links"):
                stray_decisions(path, text, frozen_rows[path], fail)
            citations(path, text, states, index, fail, frozen_rows[path])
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
