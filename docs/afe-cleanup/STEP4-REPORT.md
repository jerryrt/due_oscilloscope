# Step 4 review | AFE ID ledger and document lint

The starting commit was `2586b4b5` on `afe-j602-correction`. The default
lint and the x1 command below both exited 0 without findings. No requirements,
decision rows, frozen files, design inputs or SDR files changed.

## Command for x1

Run from the repository root with Git history and the local `origin/main` ref available.

```sh
python3 hardware/afe-proto/tests/docs/test_afe_docs.py --files docs/sdr-requirements.md docs/afe.md docs/afe-v2.md docs/afe-decisions.md
```

Omit `--files` to check all configured files. Selection scopes L1–L4 and L8.
Global checks always read the dependencies, including the Board rules row.
Each finding occupies one line and makes the command exit nonzero.

The 21 bindings are MC-1, MC-3, MC-4, MC-5, MC-6, MC-9, MC-10, MC-12,
PW-1, PW-2, PW-4, PW-5, PW-6, LR-1, LR-2, LR-4, LR-9, LR-10, LR-11,
LR-13 and LR-14. L6 finds “these rows of [afe.md]” by text. It checks
“PW-2 where a rail is made” and “MC-1's standoff requirement” against
the resolved AFE text. MC-1 says “no standoff”. The text anchor passes.
The meaning of the exception remains open for x1 at step 5 (X6).

Only the optional `--sdr` preview enables the other SDR checks. On this
checkout it exited 1 with 22 L1 findings (the two-column header and 21 rows),
one L2 finding at `docs/sdr-interface.md` line 188 and eight L8 findings in
`hardware/sdr-design/b/architecture.md`. Those links use paths that fail
relative to the citing file. The preview leaves the acceptance decision with
x1. No SDR exception or acceptance is assumed.

## Ledger and staging

[The ledger](../afe-ids.txt) uses the draft's five fields and retains
historical source locations. Its 181 AFE IDs comprise 167 with definitions,
LR-12 (checker only) and 13 withdrawals. The 13 are SM-1, SM-2, SM-4, SM-5,
AW-9, MC-2, VT-9 and P2-1 through P2-6. D34 through D39 were issued in
`67c30af2`. The reserved families and AW-10 example remain comments.
The deferred SDR namespace lists the 21 local definitions from INVENTORY §2
separately, so its PR-1 cannot satisfy an AFE reference. X18's gates, tiers,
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
and staging list, so the readable copies in `hardware/afe-proto/tests/docs/baseline/`
apply. All three matched byte for byte. The lint also checks committed HEAD
content and the preceding fallback copies during a refresh. Refresh copies
in the reviewed migration diff per PLAN §4. The host uses Git. The pinned
PCB image has no Git executable, so it reads the same repository and blobs
through its installed libgit2 1.9. Missing Git access fails the check.

## Permanent break results

The document event passed all 78 tests. Each of the 67 cases below first
passed on a small clean input, then produced its expected check and diagnostic
on an isolated copy. The fixture compiles the package from bytes and discards
its temporary Python cache. Four further L5 breaks rejected a third definition,
a wrong source, early removal from PENDING and a missing redirect. A valid
redirect passed. The missing-Git fixture also failed as intended.

| Check | What it checks | Deliberate breaks detected |
|---|---|---|
| L1 | Four nonempty cells, ID and status grammar, table header | 6 — header, count, empty cell, escaped pipe, bad ID, bad status |
| L2 | 400 Unicode characters and three sentences per requirement, 60,000 bytes for A, 25,000 for common rules, other file sizes against the merge base | 5 — text, sentences, each file cap and ratchet |
| L3 | Decision heading, original or new table format, fields, date, attribution, kind, status and quotation form | 19 — ID, question, affects, by, kind, date, words, status and each of 11 missing fields |
| L4 | Dates, quotations and owner references in requirement text | 3 — name, quote and date. The clean PW-6 exception in the same input exempts none of them |
| L5 | Ascending numbers within ledger prefixes, unique definitions, issuance, withdrawals, append-only history and shrinking staging set | 9 — checker misuse, missing list, duplicate, unlisted, order, altered ledger, missing ledger, reopened ID and withdrawn reuse |
| L6 | Local-first citations, ranges, redirect chains and binding anchors | 11 — missing range interior, bad decision, absent redirect file or ID, cycle, binding set, row anchor, both target phrases and both SDR qualifications |
| L7 | Both directions of supersession and an open decision for each pending amendment | 3 — decided target, missing reverse reference and missing status |
| L8 | Relative Markdown links and heading or HTML anchors, excluding stored SDR reviews | 2 — missing file and missing fragment |
| L9 | Existing PINNED digests, checksum manifest, both RULE_DOC assignments and both LED package sources | 6 — either snapshot, manifest, either gate and package |
| L10 | Existing log bytes remain an exact prefix, including adjacent fields | 3 — altered decision, altered field and missing log |

## Interpretations for review

- X8 follows the inventory. `00d3dba9` renumbered sections. `d2e24b60`
  shifted the V2 test IDs. L6 resolves IDs but cannot disambiguate the old
  VT meanings in historical design records (X13).
- X14 treats V2's rule table as authoritative, its seven section 2 repetitions
  as summaries and its four amendments to existing VT rows as references.
  X16 treats the SDR bench table as references.
- X12 skips withdrawals inside ranges. Explicit historical SM-5 drop notes
  resolve to the withdrawal. LR-12 resolves to the checker entry. D39's
  LR-15 reservation and J's CH1 diode D101 are historical context.
- L7 permits the documented D30 to LR-11 reverse reference while LR-11
  lacks a status cell in PENDING. The exception ends on migration.
- PLAN gives no exhaustive vocabulary for decision attribution or kind.
  L3 uses the reviewed log's values. Quotation provenance and sentence
  meaning still need review. L2 follows the inventory sentence heuristic.
  Files absent at the merge base have no size ratchet there.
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
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" event docs/afe-ids.txt
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" commit "$t/docs/test_afe_docs.py"
```

The commit tier exited 0 in 53 s against its 100 s budget. Pytest reported
936 passed, 170 skipped, 347 deselected, nine expected failures and one
warning. The event exited 0 with 78 passes. The following additional
checks passed, 28 in the PCB image and four on the host.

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
