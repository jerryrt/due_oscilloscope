# AFE test tiers

The AFE suite (`hardware/afe-proto/tests`, with its own `pytest.ini`; the repository's root suite is not affected) is grouped by **when** a test runs, not by what it checks. A test
that takes minutes and answers "may this board go to a fab" does not belong in
the loop that runs before every commit. Every test carries exactly one tier
marker, and a test with none fails the suite.

## The tiers

| tier (marker) | runs | holds |
|---|---|---|
| `commit` | before every commit; the whole tier stays under 100 s | Parsers, rule logic on synthetic boards and on the pinned snapshots, the header guard's broken-on-purpose arms, schematic and pin-label checks, planarity, fast mutation checks. No gate-3 rebuild, no full-board DRC, no ngspice study. The live board of the current design joins it when that design exists |
| `push` | before a push, and in CI on a branch; includes `commit` | Tests of 1 to 10 s: the schematic-parity DRC per live board, cleanup and fab regeneration, the quick simulation arms |
| `release` | when the owner sends a board out; includes `commit` and `push` | Gate-3 rebuilt byte for byte, full ngspice studies and their mutation arms, pour stitching, the capacitance extractor's report and convergence. The package must match the board file or the release is refused |
| `frozen` | never by default | The tests of a failed design |

A test's tier is declared, never inferred: `tests/tiers.json` gives one tier per
test file and lists the tests of a file that belong to another tier, and a
`@pytest.mark.<tier>` on a test wins over both. A test with no tier stops
collection, so a new file or a new slow test cannot land in a tier by omission.
`tests/pcbtools/test_tiers.py` keeps the table complete and free of stale names.

A shared fixture is charged to the first test that uses it. A test that looks
fast because it reuses a heavy fixture belongs in the same tier as the test
that pays for it, or the commit tier absorbs the cost.

A gate-3 package is allowed to be stale between releases and must be regenerated
at a release. A commit never needs to regenerate it.

## Events

An event is a changed path, not a tier. `tests/events.json` maps a path to the
test files that read it, and `run_tier.sh event <path>` runs them.

| change to | run |
|---|---|
| a live board file | the header guard, fab and copper-cleanup checks on that board |
| `docs/afe.md` | the gate-3 checks that quote its rows |
| a rule in `pcbtools/rules` | the rule's equivalence, synthetic and live tests |
| `tiers.json` or `events.json` | the tier-table tests |

## Golden tests are skipped when nothing they read has changed

A golden test runs a pinned tool on a frozen input and compares the output with a
saved file, so its result is fixed by four things: the tool's code, the input, the
golden, and the container image. `tests/golden_inputs.json` lists each such test file
and what it reads. When the hash of those inputs equals the hash recorded the last time
the whole file passed, the file is skipped with that reason. The record is per machine
and untracked (`tests/.golden-state.json`); a file is recorded only when all of it ran
and passed. A release sets `AFE_GOLDEN_FORCE=1` and runs everything, so a skip never
reaches a fab. Code in `pcbtools`, `pcbkit` and `simtools` is a shared input of every
golden file, so an edit there reruns them all; a change to one board reruns only the
files that read it.

## Frozen designs

A failed design keeps its files and its git tag and is not tested. Its tests carry
`frozen`, and the default run skips them with the reason written in `tests/tiers.py`.
AFE-1 and AFE-2 are frozen: each has its J602 pin order wrong, the owner will not
correct either, and nothing is checked on them. A test whose subject is the board,
its fab or gate-3 package, its renders, its copper or its silk freezes with it. A test
of a shared tool, rule, circuit study or process stays live even when a frozen
board is its sample input. `AFE_RUN_FROZEN=1` runs the frozen tests. The guard in
`test_tiers.py` reads the collected test ids and fails when an AFE-1 test, or an
AFE-2 test outside its short allow-list, is not frozen.

## Rules for a new test

| rule | why |
|---|---|
| Pick the tier by cost: over 1 s alone, or needing a container tool, is not `commit` | The commit tier's budget is shared by every test in it |
| Break the thing the test guards once, and watch it fail | A guard that cannot fail reports as protected what it does not watch (`CLAUDE.md`) |
| Never add a test for a frozen design | Its result decides nothing |
| A new test file needs a line in `tiers.json` | Collection refuses a test with no tier |
| A test that compares a tool with a saved golden is listed in `golden_inputs.json` | Otherwise it reruns on every commit for nothing |
| A `release` test names the artifact it pins | It is the one place a stale package is caught |

## Running

```sh
docker/pcb/run.sh -m 3G -t 300 -c 2 bash hardware/afe-proto/tests/run_tier.sh commit
```

The same script takes `push`, `release`, `frozen` and `event <path>`. The commit
run fails when it passes its tests but takes longer than `COMMIT_BUDGET_S`
(default 100), so a slow test fails the next commit. `AFE_RUN_FROZEN=1` runs the
frozen tests.
