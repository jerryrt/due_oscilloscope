# Step 3 review | AFE decision log

Branch `afe-j602-correction`, baseline `aab39bfc`. The original commit `67c30af2` added only
`docs/afe-decisions.md` and this report. The follow-up corrects both, amends [PLAN](PLAN.md) and adds the three source records under `records/`. No source requirement, design,
frozen input or test registration changed.

## Reproducible byte check

Run from the repository root with Python 3 and assertions enabled. This
compares entire lines including the final LF against the baseline Git
blobs, also checking the frozen copies, adjacent fields and J602 excerpt.

```python
from pathlib import Path
import re
import subprocess

def original(path):
    return subprocess.check_output(["git", "show", "aab39bfc:" + path])

log = Path("docs/afe-decisions.md").read_bytes()
pattern = rb"^\| (D(?:-V2-)?[0-9]+) \| [^\n]*\n"
def rows(data):
    return [(m[1], m[0]) for m in re.finditer(pattern, data, re.M)]

actual = rows(log)
assert len(actual) == len(dict(actual)) == 57
for name, prefix, count in [("afe.md", "D", 33), ("afe-v2.md", "D-V2-", 18)]:
    source = original("docs/" + name)
    assert source == Path("hardware/afe-proto/frozen", name).read_bytes()
    expected = rows(source)
    assert [k for k, _ in expected] == [
        (prefix + str(i)).encode() for i in range(1, count + 1)]
    for key, row in expected:
        assert dict(actual)[key] == row and log.count(row) == 1, key
    print(name, count, "identical rows,", sum(len(r) for _, r in expected), "bytes")

assert [k for k, _ in actual[-6:]] == [f"D{i}".encode() for i in range(34, 40)]
for key, row in actual:
    section = log.split(b"### " + key + b"\n", 1)[1].split(b"\n### D", 1)[0]
    assert row in section
    for field in (b"Date", b"By", b"Kind", b"Status", b"Supersedes", b"Owner's words",
                  b"Why", b"Need", b"Floor", b"Margin", b"Source"):
        assert len(re.findall(rb"^\| " + field + rb" \| [^|\n]+ \|$", section, re.M)) == 1, (key, field)
    if key in dict(actual[-6:]):
        assert b"| ID | Question | Decision | Affects |" in section
j = original("hardware/afe-proto/docs/j602-correction-plan.md").splitlines(True)
assert j[47].startswith(b"### Choosing between")
assert log.count(b"#" + b"".join(j[47:69])) == 1
print("57 unique IDs with fields, 6 new entries, J:48 heading demoted, J:49-69 identical")
```

Observed output (exit 0)

```text
afe.md 33 identical rows, 25971 bytes
afe-v2.md 18 identical rows, 10331 bytes
57 unique IDs with fields, 6 new entries, J:48 heading demoted, J:49-69 identical
```

## Review findings

- All 51 original rows retain every clause in the entry of the same ID, including dates, figures, qualifications and checks. D29 at A:385 has three cells. Its local header omits the absent Affects column.
- All 15 quoted excerpts in the owner fields match A or the coordinator's 17-line owner record. D13 and D33 contain direct quotations. D35 and D36 give attributed decisions without direct quotations. D-V2-6 separates the reply to the full list from the Q-D answer. D-V2-2 retains the historical 44 dB wording with its supersession by D19 marked in the status field (D39 Q-A).
- PLAN §2.6, the draft ledger and OR:6 Q0 reserve D34 for the board decisions. D34 points to D37 for consolidation and D38 for the hop model. Q10's subject comes from HOP-VIA-MODEL-PLAN.md §6. D39 distinguishes owner replies from the author closures in OR:16–17.
- D18, D30 and D33 carry the specified reverse references. A:380 explicitly marks D24 superseded in part by D33. A:387 replaces the 8 MHz AWG floor with 7 MHz under PLAN §2.3. The scope floor survives.
- OR:12–17 resolves the earlier V2 proposals. D-V2-1 remains open pending pricing, D-V2-4 remains open and unneeded. D15 and D19 decide D-V2-2 and D-V2-3. D15 decides D-V2-6 for both boards. OR records the part decision without distinguishing proof from waiver of the earlier conditions.
- DF-2 still needs the final-divider calculation. PR-4 voltage reference points and the PA-3 and VT-18 warm-up criterion remain unresolved. No design work was undertaken.

**Accepted plan amendment pending review (rev 5, owner-visible).**
PLAN §§4–5 defer source redirects to step 6. Until then L5 permits
exactly one original definition and one log definition for each of the
51 decision IDs explicitly on `PENDING`. That list can only shrink.
Step 6 removes each ID in the same commit as its redirect. L7 still
awaits the LR-11 status in the requirements.

## Container checks for `67c30af2`

The requested invocation ran exactly as supplied.

```sh
docker/pcb/run.sh -m 3G -t 600 -c 2 bash hardware/afe-proto/tests/run_tier.sh commit docs/afe-decisions.md
```

It exited 4 before running tests. The commit branch of
`run_tier.sh` passes extra arguments directly to pytest, which could
not collect the Markdown path. The existing `docs/afe-*.md` event in
`tests/events.json` already covers the log. The two supported forms ran
separately with the same resource limits.

```sh
docker/pcb/run.sh -m 3G -t 600 -c 2 bash hardware/afe-proto/tests/run_tier.sh event docs/afe-decisions.md
docker/pcb/run.sh -m 3G -t 600 -c 2 bash hardware/afe-proto/tests/run_tier.sh commit
```

- Path event passed all 3 tests in 1 s wall time.
- Commit tier exited 0 in 50 s, within the 100 s budget. Pytest reported 861 passed, 170 skipped, 347 deselected, 9 expected failures and one Pillow deprecation warning.

## Follow-up verification

The byte check above passed after review. D19 carries the reverse
reference to D-V2-2's superseded 44 dB clause for L7. All relative
links in the decision log resolve.

The commit tier ran with the same limits and exited 0 in 50 s.
Pytest reported 861 passed, 170 skipped, 347 deselected, 9 expected
failures and one Pillow deprecation warning. The decision log path
event passed all 3 tests.
