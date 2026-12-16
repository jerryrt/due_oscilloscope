# Step 4 review | AFE ID ledger and document lint

Step 4 began at `2586b4b5` on `afe-j602-correction`. After the round-3
fixes and merge `8b38ff44`, the lint follows [x1’s request](records/X1-LINT-REQUEST-2026-12-16.md).
Both the default lint and the command below exited 0. The SDR documents,
AFE requirements, decisions and frozen inputs are unchanged by this lint update.

## Command for x1

Run from the repository root with Git history and the local `origin/main` ref available.

```sh
python3 hardware/afe-proto/tests/docs/test_afe_docs.py --sdr
```

`--sdr` includes SDR requirements, decisions, ledger, interface and links
alongside the AFE checks. Omit the flag for the default AFE run. Only the
AFE binding check reads SDR requirements by default. SDR enforcement remains
opt-in. Use the full command above for acceptance. Optional `--files` limits
L1–L4 and L8 to selected paths. Each finding makes the command exit nonzero.

The 21 bindings are MC-1, MC-3, MC-4, MC-5, MC-6, MC-9, MC-10, MC-12,
PW-1, PW-2, PW-4, PW-5, PW-6, LR-1, LR-2, LR-4, LR-9, LR-10, LR-11,
LR-13 and LR-14. L6 locates the unique “these rows of [afe.md]” text
in SY-9 or the former Board rules row. It checks “PW-2 where a rail is made”
and “MC-1's standoff requirement” against the resolved AFE text.
MC-1 already says “no standoff” here. After this branch reaches main,
x1 will delete the redundant SY-10 exception. Drop its L6 anchor check
and update the associated fixtures in that same step (X6).

### Opt-in SDR checks

- L1 reads SY, RX, TX, CO, CK, PR and LK in SDR requirement tables.
  Inside `docs/sdr-requirements.md`, `PR-n` always refers to the SDR requirement with that ID.
  Bench-test rows remain references. L2 caps the requirements at 11,000
  bytes and the interface at 17,000 bytes, following PLAN’s decimal units.
- L3 reads the one 11-column SDR decision table, checks its header,
  row widths and strictly ascending unique SD IDs, and compares them
  with the issued entries in [x1’s ledger](../sdr-ids.txt). L5 compares
  requirement IDs with the same ledger. RX-2 is withdrawn.
- L4 originally flagged SY-19 through SY-22. They assign approvals and
  escalation to the owner as a role. The SDR check allows that wording
  while retaining checks for personal names, historical attribution,
  quotations and dates. The AFE wording check is unchanged.
- L6 resolves SDR decision citations locally. L7 pairs SD supersessions
  with their reverse statuses. In SD-15, TX-1 describes the scope of
  the change to SD-2. L8 checks relative links and anchors as before.

## Ledger and staging

[The ledger](../afe-ids.txt) uses the draft's five fields and retains
historical source locations. Its 181 AFE IDs comprise 167 with definitions,
LR-12 (checker only) and 13 withdrawals. The 13 are SM-1, SM-2, SM-4, SM-5,
AW-9, MC-2, VT-9 and P2-1 through P2-6. D34 through D39 were issued in
`67c30af2`. The reserved families and AW-10 example remain comments.
The 21 SDR comments in the AFE ledger record the earlier inventory.
The separate SDR ledger now has 45 issued requirements and 27 decisions.
SDR PR-1 cannot satisfy an AFE reference or redirect. X18's gates, tiers,
board names, approval labels and simulation labels remain outside the ledger.

[The staging list](../../hardware/afe-proto/tests/docs/PENDING) contains
110 requirement IDs (98 in A, nine V2 rules and VT-20 through VT-22),
51 source decisions and nine file entries covering whole-file caps and
unmigrated sections. MIGRATED is the complement. New rows receive checks
immediately. Remove an ID on migration and a file entry when its remaining
sections and cap are ready. In step 6 replace each original decision with
a redirect and remove its ID together. L5 allows only its exact source/log
pair while listed. File entries confer no duplicate allowance.

The merge base with `origin/main` was `fbfeb87f`. It lacks the ledger, log
and staging list. The three readable copies in
`hardware/afe-proto/tests/docs/baseline/` matched their live files, so
this round needed no refresh. The lint requires equality in the working
tree and separately at HEAD. It checks growth of PENDING and changes
to earlier log or ledger bytes against HEAD and the merge base where
available. It checks every protected parent-to-child transition through HEAD. Refresh a copy
in the same diff as its live file. The host uses Git and the PCB image
uses libgit2 1.9. Missing Git access fails the check.

Land by merge commit only. Never rebase or squash this branch. The lint
fails if `START` is unreachable. If history is rewritten, follow PLAN §4
and re-point `START` to the verified rewrite of `80f9ef8a`. Review every
change to `START` because it removes protection for the old history and
changes the cutoff for historical log citations.

## PLAN §4 amendments for explicit review

| Topic | `a627ddba` | This round |
|---|---|---|
| D-ID scope | Scanned prose and four named table fields | Scan all AFE table cells, including decision text and log metadata. Exempt only individual designators in their original contexts. L5 rejects stray decision headings and rows outside the log, preserving staged originals and redirects. |
| Baselines | Require each copy to match the working file and separately the committed file at HEAD | Keep both comparisons and the merge-base check. |
| Withdrawal | §2 defines the L5 mechanism. Append one withdrawal and retain issuance. | §4 allows historical citations in frozen decision rows and log table rows present at `START`. Live requirement citations still fail. |
| History | Checked HEAD against its first parent | Check every protected edge through HEAD, including merges. The log arrived at `67c30af2` and was corrected at `2586b4b5`. Enforcement starts at `80f9ef8a`, the first commit with all three files. |

## Review fixes and permanent tests

The container document event passed **180 tests**. The 38 added tests
use synthetic SDR rows for deliberate breaks, check both byte boundaries,
exercise missing inputs and verify default scope. The table below counts
the original 84 parameterized single mutations. Other tests cover migration, real inputs,
history, withdrawals, stray decisions and review reproductions.

- L5 compares each of the 51 pending decision rows in both the source and
  the log with the pinned original, including whitespace. Cases change
  A, V2 and log bytes, substitute a stub, add a compact `|D1|` table and
  insert new three-column VT-6 and VT-12 rows. Migration cases reject a
  third definition, wrong source, early removal and missing redirect.
  L5 also rejects D1 headings at all six levels and tables without outer
  pipes in requirement, process and links files.
  A paired redirect and removal passes. Reinstating that removed D1 fails.
- History tests cover all three files with a stale HEAD copy and with a
  simultaneous refresh hiding a change from the parent. Temporary Git repositories
  exercise a removal and re-addition separated and followed by one or two
  unrelated commits, and synchronized log or ledger edits followed by one
  or two unrelated commits. Each test checks the offending commit pair.
- To withdraw an issued ID, append a five-field ledger line for the same
  ID with state `withdrawn`, authority, date and reason. Remove the live
  definition. The fixture accepts that transition and rejects a second
  withdrawal. A separate case retains the definition and fails.
- L6 checks each redirect and rejects ambiguous rows. It scans the five
  AFE files classified as `links` (N3), with a missing citation in
  `docs/hardware.md` as the break. LR-1 and the Decision, Why, Need and
  Owner’s words cells reject D999. V2:72 passes with both pin numbers
  changed and rejects a dangling decision alongside the pins. VT-21 can
  be withdrawn while D-V2-14 and its original log fields still cite it.
  An appended log row citing VT-21 fails, as does a live LR-1 citation
  after a drop note. The J602 diode and the V2 ratio switch pin each
  leave a second citation on the same line subject to L6. Neither “pin
  D999” in A nor the free-pin phrase elsewhere in V2 earns an exception.
- L7 takes status from the log in either input order. It reads targets
  beyond “for” and distinguishes D31’s AW-3 scope and D19’s D39 evidence
  from targets. PLAN now records the D39 answers. Four historical drafts
  carry a supersession notice.

| Check | What it checks | Deliberate breaks detected |
|---|---|---|
| L1 | Four nonempty cells, ID and status grammar, table header | 7 — first and second header cells, count, empty cell, escaped pipe, bad ID, bad status |
| L2 | 400 Unicode characters and three sentences per requirement, 60,000 bytes for A, 25,000 for common rules, other file sizes against the merge base | 6 — text, uppercase and lowercase sentences, each file cap and ratchet |
| L3 | Decision heading, original or new table format, fields, date, attribution, kind, status and quotation form | 20 — ID, question, affects, by, kind, date and trailing garbage, words, status and each of 11 missing fields |
| L4 | Dates, quotations and owner references in requirement text | 5 — name, quote, numeric date and two month-name formats. The clean PW-6 exception in the same input exempts none of them |
| L5 | Ascending numbers within ledger prefixes, unique definitions, issuance, withdrawals, append-only history and shrinking staging set | 11 — stray decision heading, compact duplicate log row, checker misuse, missing list, duplicate, unlisted, order, altered ledger, missing ledger, withdrawn state and appended withdrawal with a live definition |
| L6 | Local-first citations, ranges, redirect chains and binding anchors | 19 — dangling decisions in five table cells, shadowed and duplicate redirects, bad source decision, missing range interior, bad decision, absent redirect file or ID, cycle, binding set, row anchor, both target phrases and both SDR qualifications |
| L7 | Both directions of supersession and an open decision for each pending amendment | 4 — later target after “for”, decided target, missing reverse reference and missing status |
| L8 | Relative Markdown links and heading or HTML anchors, excluding stored SDR reviews | 3 — missing file, missing fragment and heading inside a code fence |
| L9 | Existing PINNED digests, checksum manifest, both RULE_DOC assignments and both LED package sources | 6 — either snapshot, manifest, either gate and package |
| L10 | Existing log bytes remain an exact prefix, including adjacent fields | 3 — altered decision, altered field and missing log |

## Interpretations for review

- X8 follows the inventory. `00d3dba9` renumbered sections. `d2e24b60`
  shifted the V2 test IDs. L6 resolves IDs but cannot disambiguate the old
  VT meanings in historical design records (X13).
- X14 treats V2's rule table as authoritative, its seven section 2 repetitions
  as summaries and its four amendments to existing VT rows as references.
  Each exemption permits one exact line from the pinned V2 snapshot.
  X16 treats the SDR bench table as references.
- X12 skips withdrawals inside ranges. Explicit historical SM-5 drop notes
  resolve to the withdrawal. LR-12 resolves to the checker entry. D39's
  LR-15 reservation and J's CH1 diode D101 are historical context.
- L7 permits the documented D30 to LR-11 reverse reference while LR-11
  lacks a status cell in PENDING. The exception ends on migration.
- PLAN gives no exhaustive vocabulary for decision attribution or kind.
  L3 uses the reviewed log's values. Quotation provenance and sentence
  meaning still need review. L2 counts lowercase sentence starts too.
- N4 remains staged under PLAN §4. All nine existing non-log AFE files
  have file entries in PENDING. Enforcing their caps now would precede
  migration and the fit review. Removing each entry activates its cap
  or merge-base ratchet. The ratchet fixture removes the entry before
  growing V2. Files absent from the merge base have no prior size.
- Only PW-6 has the ledger exception for L2 and L4 until Q6. The old
  requirements remain in place. The clause-preservation review belongs
  to migration.

## Reproduction

The existing `docs/test_afe_docs.py` commit registration covers the new
cases. Events now also cover the lint directory and supporting documents.
The commit runner accepts pytest paths. The event runner accepts changed
document paths.

```sh
t=hardware/afe-proto/tests
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" event \
  "$t/docs/doc_lint.py" "$t/docs/doc_history.py" "$t/docs/doc_cases.py" "$t/docs/test_afe_docs.py" \
  docs/afe-cleanup/PLAN.md docs/afe-cleanup/STEP4-REPORT.md
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" commit
```

The document event exited 0 with 180 passes.
At `a627ddba`, the full commit tier exited 0 in 56 s against its 100 s budget. Pytest
reported 965 passed, 170 skipped, 347 deselected, nine expected failures
and one Pillow deprecation warning.

The original step 4 run at `80f9ef8a` also passed the following checks,
28 in the PCB image and four on the host.

```sh
t=hardware/afe-proto/tests
docker/pcb/run.sh -m 3G -t 600 -c 2 env AFE_RUN_FROZEN=1 AFE_GOLDEN_FORCE=1 \
  python3 -B -m pytest -p no:cacheprovider -c "$t/pytest.ini" --require-tool=pcbnew -q \
  "$t/pcbtools/test_gate3_equivalence_v1.py::test_v1_package_is_reproduced_byte_for_byte" \
  "$t/pcbtools/test_gate3_equivalence.py::test_v2_package_is_reproduced_byte_for_byte" \
  "$t/test_led_task_package.py" "$t/pcbtools/test_gate3_pieces.py" \
  "$t/pcbtools/test_gate3_table.py" "$t/pcbtools/test_tiers.py"
.venv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_report.py
```
