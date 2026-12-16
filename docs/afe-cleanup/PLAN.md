# AFE documents: audit and cleanup plan (rev 5, owner-visible)

Revision 5 moves source decision redirects to step 6 and limits the interim L5 exception to the decision IDs in `PENDING` (§4 and §5).

Revision 4 follows the third and last review round. Step 0 is done: the merge is `6db52bbe` and the commit tier passed 873 tests. Step 1 may start: a read-only inventory, the draft ledger and the disposition table. Q9 is answered yes (§5, D39).

Audit at `2f89aa89` (`afe-j602-correction`). `origin/main` is `fbfeb87f`; this revision ran one `git fetch`, which moved the remote-tracking ref from `0894ed1a`. The working tree, branches, worktrees and stash are unchanged. A = `docs/afe.md`, V2 = `docs/afe-v2.md`, P = `docs/afe-plan.md`, W = `docs/design-workflow.md`, J = `hardware/afe-proto/docs/j602-correction-plan.md`, CP = `RULES-CONSOLIDATION-PLAN.md`, OR = `OWNER-2026-12-14-ALLYES.md` (the coordinator's record of the owner's replies).

The owner accepted Q1-Q8 of revision 2 as recommended (OR). Steps 2, 3, 4 and 6 each have a blocking condition, given in §5.

## 1. Inventory (unchanged from revision 2 except where noted)

| file | size | kinds | text readers | note |
|---|---|---|---|---|
| A | 389 lines; 98 requirement rows (median 363 chars, max 3,957); 33 D rows (max 6,720) | requirements, decisions, Due facts (§4), tests, process, provenance | gate-3 (`engine.py:309-314, 813-818, 858-861, 907`; `gate3_v1.py:28, 112-113, 164`; `gate3_v2.py:23, 62-63, 94`), `make_package.py:44`, about 300 citing files, x1 | |
| V2 | 189 lines | rules V2-1..9; amendments (§2-§5, V2:47-155); tests (V2:158-166); D-V2-1..18 (V2:170-189). D-V2-1 remains pending and D-V2-4 open. D15 and D19 decided D-V2-2 and D-V2-3 for both boards (D39) | `make_package.py:45`, 11 md files | |
| P, W, J | 242 / 201 / 312 lines | process; J holds the owner's rulings, the criteria and the no-order rule (J:8-60) | agents | J, `testing.md`, `events.json` and `tiers.json` are on this branch only |
| AFE-1/AFE-2 records, reports | — | history | frozen tests | not reworded; links only |
| hardware.md, CLAUDE.md, writing.md | — | facts, routing, style | all | CLAUDE.md:98-99 is stale |
| **x1** | `docs/sdr-requirements.md` (RX 13, TX 9, CO, CK, PR 2, LK 2 rows), `sdr-interface.md`, `hardware/sdr-design/**`, `hardware/sdr-acceptance/**` | x1's requirements, test contract, designs, reviews | x1 | binds 21 A ids (`sdr-requirements.md:20-21`); `sdr-design/{a,b}/architecture.md` and the reviews cite them and link `docs/afe.md`; x1's own PR-1 is at :59 |

Findings X1-X9 from revision 2 stand:
- **X6.** MC-1 already has no standoff (A:254), so x1's exception for it binds nothing.
- **X7.** A and x1 both define a PR-1.
- **X8, corrected.** `00d3dba9` renumbered sections. `d2e24b60` shifted the V2 test ids.

New in this revision:
- **X10.** Main differs from HEAD by 391 files (`fbfeb87f`).
- **X11.** Some V2 amendments rest on recommendations the owner has not decided (§2.3).

## 2. Target structure

### 2.1 Files

| file | holds |
|---|---|
| `docs/afe.md` | Every requirement row with its id unchanged, current values, V2 folded in. The LR rows are redirects (Q13 option A) |
| `docs/afe-rules.md` | Layout and construction rules under the LR ids: LR-1..14 defined here except checker-only LR-12 (Q13 option A), then LR-15 on. Also the constants table, "checker values, not rules" |
| `v3/RULES.md`, `v3b/RULES.md` | Board rules `LR3a-n`, `LR3b-n` |
| `docs/afe-decisions.md` | Append-only log of the why |
| `docs/afe-ids.txt` | Ledger of every id ever issued |
| `hardware/afe-proto/frozen/` | Byte snapshots of A and V2 at `2f89aa89`, sha256 pinned |
| P, `hardware.md` | Process and gates, including J's no-order rule and criteria. Due facts |

**Rule (added to writing.md, and a review item at every step):** a requirement row states the current rule. The log states only why, who and when, and never restates the rule.

### 2.2 Schemas

**Requirement:** `| id | requirement | source | status |`.

| status | meaning |
|---|---|
| `live` | the rule applies |
| `pending <D>` | **New.** The base limit stays live as written; the amendment is shown beneath it as pending and does not apply until `<D>` is decided |
| `superseded in part by <D>` | |
| `superseded by <id> (<D>)` | |
| `moved to <file>#<id>` | a redirect, not a definition |
| `withdrawn (<D or commit>)` | |
| `umbrella: <ids>` | a split row keeps its id; the umbrella covers every part (Q7) |

**Decision:** existing rows move verbatim. The added fields are date, by, kind, supersedes and status (Q8). New rows also carry question, decision, reason, owner's words and affects.

- Owner's words are quoted verbatim, or written `not recorded`. Nothing is paraphrased into quotes.
- D-V2-1 remains pending (open). D-V2-4 remains open and unneeded. D15 and D19 decided D-V2-2 and D-V2-3 for both boards. D19 supersedes the 44 dB clause. See D39 for Q-A through Q-G.

**Ledger seeds:**

| id | ledger status |
|---|---|
| VT-20..22 | issued (V2:160-162) |
| VT-9, P2-1..6 | withdrawn (`00d3dba9`) |
| AW-9 | withdrawn (`b178fe74`) |
| **LR-12** | issued: the checker id for LR-4's supply-pin decoupling (`DECOUP_MAX`, `rules.py:187-192`), with no row of its own. It is used with this meaning throughout |

The ledger records the test id shift at `d2e24b60`. To retire an issued id, append another five-field line with that id, `withdrawn`, the withdrawal authority, date and reason. Keep the original issuance. A withdrawal can happen only once and never frees the number for reuse.

**Caps:**
- Per row: soft, 400 characters and 3 sentences, with reviewed `cap-exception`s (Q5).
- Per file: `afe.md` at most 60 KB, `afe-rules.md` at most 25 KB.

  **Trial fit, measured at `2f89aa89`:**
  - The requirement rows total 56,970 bytes; the LR rows are 11,972 of them. V2's table rows total 39,106 bytes.
  - With every row cut to 460 bytes (400 of text plus cells), the 98 rows total 32,226 bytes. 40 rows are over 460 today.
  - Under Q13 option A the LR rows leave, which gives roughly 26 KB. Folding V2 and about 25 split rows adds roughly 12-16 KB *(check)*, so the estimate is 40-50 KB including the PW-6 exception.

  Step 1 repeats this trial on the drafted rows. The cap is enforced only once that trial and the migrated text both fit.
- Every other AFE doc is ratcheted: it may not grow past its size at the merge-base without an exception.
- The log has no cap; it only grows.

### 2.3 V2 disposition (step 1b resolved in D39)

Folding V2 into A must not enact a recommendation. Step 1b produced a disposition table covering every amendment in V2 §2-§6 (rules, §3.1-3.4 ranges, the §4 passives table, §5 layout, §6 tests). It is written for **both** AFE-3a and AFE-3b, since both rest on V2 (CP Q2a/b, OR). Each line gets one of these dispositions:

| disposition | goes to |
|---|---|
| decided | `live` |
| rests on an open D | `pending <D>`, base limit live |
| conflicts with a later D | `superseded by` that D |
| a derivation | the decision's reason |

Decisions for both boards (D39)

| amendment | conflict | disposition |
|---|---|---|
| DF-3 before calibration and SM-6 hardware differential mode (V2:130) | D15 and D19 decided D-V2-2 (Q-B) | Live at 25 dB DC and 18 dB at 10 kHz |
| DF-3 after calibration (V2:130, 173) | D19 supersedes 44 dB (Q-A) | 42 dB for up to 10 K |
| EN-1 uncalibrated drift (V2:131) | D15 and D19 decided D-V2-3 (Q-C(a)) | Live at 0.34% over 20 K |
| SC-7 recalibration threshold (V2:132) | D-V2-3 decided by D15 and D19 (Q-C(b)) | VT-12 tightens the threshold if needed to preserve SC-7 |
| D-V2-6, ADS1115 (V2:177) | D15 decided the part for both boards (Q-D) | Live. The owner confirmed the choice without specifying evidence for the original conditions |
| AW-4 at 51 Ω (V2:133) | D-V2-4 remains open and unneeded (Q-E) | 50 Ω ±1% stays live |
| AW-3 "at least SM-3's 8 MHz" (V2:93) | D31 (2026-12-13) set 7 MHz | superseded. D31's added metadata reads `supersedes: D3 for AW-3; V2:93's 8 MHz` |
| Cost target | D-V2-1 remains pending (Q-F) | `pending D-V2-1` with MC-12's accepted figures live |
| AW-8 through reset and boot (V2:90) | Q-G replaces ±2.1 V | Within AFE rails, about −2.02 to +3.41 V |

D39 records all step 1b answers. Use those dispositions when folding the rows. V2 becomes a redirect file in step 6b after its last row has been folded. Its snapshot keeps `make_package.py` byte-stable.

### 2.4 Where x1's 21 ids live

| ids | location after cleanup | text |
|---|---|---|
| MC-1, 3, 4, 5, 6, 9, 10, 12 | `afe.md`, same ids | MC-12 becomes an umbrella. MC-1's "standoff" exception (X6) is settled with x1 |
| PW-1, 2, 4, 5, 6 | `afe.md`, same ids | PW-2's "where a rail is made" is preserved; PW-6 is verbatim (Q6) |
| LR-1, 2, 4, 9, 10, 11, 13, 14 | `afe-rules.md`, same ids. `afe.md` keeps a redirect row for each, so "afe.md LR-n" still resolves | LR-1 and LR-11 become umbrellas |

The owner chose Q13 option A. **Step 8 still requires x1’s written acceptance of the redirects at step 5.**

### 2.5 Mapping

- §4's Due facts go to hardware.md.
- A:81, the channel allocation, becomes a requirement row, source D35.
- §14-15 become rows.
- The other prefixes stay in `afe.md` under the same ids, folded per §2.3; LR is handled by §2.4 and Q13.
- D rows move to the log verbatim, with fields added.
- J's rulings, criteria and no-order rule go to D35 and P. J itself is kept while Q4 is deferred.

### 2.6 The new D entries

Owner's words are quoted where recorded; the substance is the accepted recommendation, cited.

| id | rulings | owner's words | source |
|---|---|---|---|
| D34 | AFE-3a/3b board rulings (1)-(7); three 22 Ω parts on the negative rail; positive rail two; scope branch unchanged | "all yes" (twice) | OR:1-5; CP §4 commit 1 (Q0 scope) |
| D35 | AFE-1 and AFE-2 failed. No PCB is ordered until the plan is complete (J:5-6, owner 2026-12-11). Criteria 0-4 and the result-table rule, kept whole (J:48-69). CH1=A0, CH2=A1 | as in J | J:5-6, 8-69; A:81 |
| D36 | No reconstruction filter on the AWG (2026-11-10), with D4 | `not recorded` | `b178fe74`; D4 (A:360) |
| D37 | Consolidation Q1-Q7. Includes: LR-9 read strictly (no bridge, crossing or via under SCL/SDA); LR-2 does not bar hops under A0/A1; no hop under VREF/TAP; T1-T5 and 0.45 mm copper-to-edge promoted; D30(1c)'s 0.15 mm governs designators; V2 in both boards' base | "all recommended" | OR:6; CP §5 |
| D38 | Hop model Q1-Q10 (Q4, Q8 and Q10 answered no; Q5 unresolved hops go to placement review) | "all recommended" | OR:6; `HOP-VIA-MODEL-PLAN.md` |
| D39 | Docs cleanup Q1-Q8, Q10 (yes for step 2 only), Q13 (A) and step 1b answers Q-A through Q-G. Also Q9: all design paused, x1's SDR rounds included; resumption needs both benches to confirm and the owner's word. This closes Q12 | "recommendations, all accepted"; "all design, pause them. am I not clear enough?" | OR:7-17 |

**Marking "superseded in part".** CP had the owner approve marking D12, D3 and LR-11. None of those is superseded by D34. The `supersedes` field goes on the deciding entry, added beside its verbatim text in step 3 (Q8 permits added fields):

| deciding entry | its supersedes field |
|---|---|
| D33 | `D12 (in part)` |
| D18 | `D3 (the ±1.25 V clause)` and D1 |
| D30 | `LR-11 (the arrow clause)` |

D34's field is empty. L7 uses the log status for D12 and D3. While LR-11 remains in PENDING without a status column, L7 allows D30’s arrow clause. Migration must add LR-11’s matching partial supersession status. The frozen gate-3 excerpts read the snapshot and need nothing.

**Numbering.** D34-D39 continue the D series. The Due's pin names D0-D53 and the BOM diode designators (for example D16, D39) overlap every D id, including the existing D1-D33. Ids are never renumbered. The lint reads D ids only in the fields and prose listed in §4.

## 3. Wording

Revision 2's five rules stand. Examples:

**AW-3** is split under an umbrella. AW-3 itself is 222 characters; the new row (the next unused AW id) is 297.

> **AW-3** The DAC output reaches the AWG output with no reconstruction filter, through a stage of at least 7 MHz bandwidth, so the 1.6 Msym/s test patterns are not shaped. Gain error across the band is corrected by host calibration. | D36, D31 | umbrella: AW-n
>
> **AW-n** The stage slews at least as fast as the DAC pin's edge (about 6 V/µs *(check)*) times its gain; a full-scale 10 MHz sine's slew is not required. Images are not attenuated (the first at about 19 dB down for 100 kHz at 1 Msps, derived); the host reduces them by oversampling, up to 1.39 M updates/s. | D13, D36 | live

**PW-6.** Under Q6 the row moves verbatim, with a cap exception, until the owner rules on 4.40-4.50 V. The shortened text for after that ruling keeps every duty and condition:
- 4.50 to 5.25 V;
- 4.50 = 3.20 V plus the regulator's worst-case dropout;
- lowered only on a 3.20 V reading;
- SC-2 not relaxed for a low 5V pin;
- the drop from a USB port to the 5V pin computed at the budgeted current;
- the minimum computed from the regulator's dropout at the Due's load;
- barrel-jack ripple under PW-2;
- below 4.4 V, limits may be missed.

PR-2's own text already covers every supply state, so citing it carries the old "keeps PR-2" clause.

**D31** moves verbatim, with fields added. It keeps "a floor, not a target" and the D13 trace.

**The guard.** Two parts:

1. **A script.** It checks that every number, unit, id and *(check)* in the old row survives somewhere.
2. **A clause table, per row, in the commit body.** It has one line for every clause of the old row, of these kinds:
   - a condition;
   - an obligation (shall, may, keeps, is computed);
   - an explicit non-requirement ("is not required", "not shaped");
   - a derived figure.

   Each line names the clause's destination: the new row, a decision reason, or hardware.md.

The reviewer checks that every clause line has a destination and that its meaning is unchanged. Revision 3's AW-3 example lost three clauses; that example is what this table is built to catch. A number match cannot see a dropped "not required".

## 4. The lint test

`hardware/afe-proto/tests/docs/test_afe_docs.py`, tier `commit`. It is configured by a sections list, `LINT_SETS`, that maps each file glob to the checks it receives. Its events in `hardware/afe-proto/tests/events.json` cover:
- the AFE and SDR docs;
- `afe-ids.txt` and the decision log;
- `frozen/*`;
- `pcbtools/boards/gate3_v*.py`;
- `make_package.py`;
- `v3*/RULES.md`.

| # | check |
|---|---|
| L1 | Cell structure: count, id syntax, status grammar, no empty cell, no stray `\|` |
| L2 | Per-row cap and sentence count (decimals, units and `e.g.` are not boundaries); per-file caps and ratchet |
| L3 | Decision fields: sets, and the full schema on new rows; owner's words may be `not recorded` |
| L4 | No date, quote or owner name in requirement text |
| L5 | Ledger: one definition per id among definition rows (redirects excluded), subject only to the temporary `PENDING` exception below; every id is in the ledger; prefixes ascend; the ledger only grows |
| L6 | Citations resolve; ranges expanded; the citing file's own table first. **Redirects are followed:** an `afe.md` row marked `moved to afe-rules.md#LR-n` must reach a live definition. A redirect whose target is missing fails, and has its own fixture |
| L7 | Status and the log's `supersedes` field agree both ways; every `pending <D>` names an `open` D |
| L8 | Relative links and anchors resolve. `hardware/sdr-design/reviews/` and `sdr-acceptance/**/reviews` are exempt as stored outputs |
| L9 | Snapshot hashes; `RULE_DOC` and `make_package.py` point at the snapshots |
| L10 | Log rows in the baseline are byte-unchanged |

**L6 for x1.** It checks the exact set of the 21 ids expanded from the "Board rules" row. That row is found by its text anchor "these rows of [afe.md]", never by line number. It also checks both partial qualifications by anchor: "PW-2 where a rail is made" needs PW-2 to mention a made rail; "MC-1's standoff requirement" needs MC-1 to mention a standoff. The second currently resolves only to "no standoff", which is X6, and is settled with x1. The floor is 21.

**D-id scanning.** L6 reads decision citations in AFE prose and every table cell, including log fields. It exempts individual pin and component references in V2’s bus, SC-11 and ratio switch rows and the J602 plan’s “CH1's D101”. Other occurrences on the same line still count. BOMs, schematics and SDR docs remain outside this decision scan.

Inside `docs/sdr-requirements.md`, `PR-n` always refers to the SDR requirement with that ID.

**Withdrawal (§2).** Keep the issuance and append the withdrawal once. L6 allows historical citations of withdrawn IDs in log table rows present at `START` and in exact frozen source decision rows. Later log rows and live requirements may not cite a withdrawn ID. The existing range rules still apply. An explicit drop note in a requirement exempts only the historical mention.

**Staging (rev 5, owner-visible, blocking before step 4).**

The decision IDs in `PENDING` start with D1–D33 and D-V2-1–18. Until
step 6 redirects each source row, its ID has two definitions, one in
A or V2 and one in the log. Both must match the frozen row byte for byte. L5 allows only that pair for an explicitly
listed ID. A pending file or section alone grants no L5 exception.
Outside the log and snapshots, L5 rejects decision sections and decision
tables except for these exact source rows and their migration redirects.
`PENDING` may only shrink against the baseline.

| stage | active checks | invariant |
|---|---|---|
| step 4 lands (ledger and log exist; A and V2 not yet migrated) | L5-L10 on every listed file; L1-L4 only on files not in `PENDING` | L5 permits only the listed source/log pairs above |
| step 6 | as above | each source redirect and removal of its decision ID from `PENDING` land together. All 51 redirects are complete by the end of step 6 |
| steps 7-9 | as above; `PENDING` shrinks | `PENDING` may only lose entries, checked against the baseline copy |
| step 11 | everything | `PENDING` is empty |

**SDR enforcement is deferred.** Step 4 lands before x1 accepts anything at step 5. Until x1 accepts, the SDR `LINT_SETS` entries are present but disabled, with one exception: L6's x1 check runs from step 4 on. That check guards the AFE side only, i.e. that x1's 21 ids and both anchors still resolve, so it constrains nothing x1 owns. The SDR entries are switched on by the commit that records x1's acceptance.

**Scoped exceptions.** PW-6 moves verbatim (Q6), so it carries dates and sentences that L2 and L4 forbid. The ledger records the exception against that id only: `exception: PW-6 L2,L4 until Q6`. Each exception names its checks and its end condition, and a fixture shows that an exception for PW-6 does not exempt any other row.

**Baseline handling:**
- A missing ledger or log is a failure, never a skip. Git unavailable is a failure.
- A hash alone cannot show history, so baseline content is kept where it can be read back:
  - the merge-base with `origin/main` when the files exist there;
  - committed copies in `hardware/afe-proto/tests/docs/baseline/` for the ledger, log and `PENDING`. Each copy matches its live file in the working tree and at HEAD. Refresh both together. Compare live content against HEAD and the merge base where available.
- Check every parent-to-child transition from `80f9ef8a` through HEAD, including each side of a merge descended from that commit. This is the first commit with the log, ledger and `PENDING` together. The ledger and log must retain their previous bytes as a prefix and `PENDING` may only lose entries. Missing history or a missing protected file fails the check.
- Land this branch by merge commit only. Never rebase or squash it. The lint requires `START` in `doc_history.py` to be an ancestor of HEAD and fails if that commit is missing or unreachable. If history is rewritten, verify the equivalent snapshot and re-point `START` to the rewritten `80f9ef8a`. Every change to `START` requires review because it removes protection for the old history and changes which log rows qualify as historical. A squash discards intermediate transitions that the lint cannot recover.
- L5 checks that every baseline ledger line is still present. L10 checks that every baseline log row is unchanged byte for byte. Both read the content itself.

**Deliberate breaks are permanent tests.** Each check has at least one parametrised fixture, kept in the suite, with L3 and L4 separate. Every failure case named in this section and in §2 has its own fixture. `__pycache__` is cleared around the fixtures.

**Must not break:** both frozen equivalence tests, the LED package test (`AFE_RUN_FROZEN=1`, pcbnew), `test_gate3_pieces`, `test_gate3_table`, `test_tiers`, `tests/test_report.py`, x1's suites.

## 5. Migration

**The pause (owner, Q9: "all design, pause them. am I not clear enough?").** All design stops, AFE and x1's SDR design rounds alike. That includes:
- the approved AFE-3a 22 Ω build;
- AFE-3b round 3;
- all routing, checker and gate-3 work.

x1 does its documentation part with this session. Design resumes only after both benches confirm their documents are ready and the owner says so. Q12, whether the pause stops x1's SDR design, is closed: yes.

Every step is reviewed before it lands. Any substantive change made at the approval stage is reviewed again.

| step | work | gate | effort |
|---|---|---|---|
| 0 | **Done**: local merge `6db52bbe`, commit tier 873 passed | — | — |
| 1 | Read-only inventory; draft ledger; trial fit of the caps | review | 0.5 d |
| 1b | Both boards’ V2 dispositions are recorded in D39, including Q-A through Q-G (§2.3) | Resolved before step 3 | 1 d |
| 2 | **Q10 approved for step 2 only.** Snapshots; repoint `RULE_DOC` (`pcbtools/boards/gate3_v1.py`, `gate3_v2.py`) and `make_package.py`; events | frozen suites byte-identical | 0.5-1 d |
| 3 | **rev 5, owner-visible**. Copy rows verbatim to the log with fields (supersedes on D33, D18, D30). Add D34-D39. Keep source definitions until step 6 redirects them under §4 staging | L-checks by hand (the lint lands next) | 1-1.5 d |
| 4 | Ledger, lint, permanent fixtures, `PENDING` = all sections plus the 51 original decision IDs | every fixture fails alone; staging table holds | 1.5-2 d |
| 5 | Send x1 the 21 rows' proposed text, the §2.4 locations, X6 and L6's anchors; **wait for acceptance** | x1's written yes | x1's time |
| 6 | Redirect original D and D-V2 rows to the log and remove their IDs from `PENDING`. Migrate A by section group, folding V2 per §2.3, with a condition/obligation table per commit. 6b: V2 becomes the redirect file | L1-L10; reviewer | 3-5 d |
| 7 | §4 to hardware.md | L8 | 0.5 d |
| 8 | Implement Q13 option A. Define LR rows in `afe-rules.md`, redirect from A, assign LR-15+ to CP’s split rules and add board RULES.md files. **Held until x1 accepts at step 5** | L5-L7 | 1.5-2 d |
| 9 | P (J's rule and criteria), W, README, CLAUDE.md, writing.md | L8 | 1 d |
| 10 | Independent review of the whole set | verdict | 0.5-1 d |
| 11 | **The owner explicitly approves** the requirements and rules; `PENDING` is empty. **The pause ends** | owner | — |

Step sums, 1 to 10: 0.5 + 1 + 0.5-1 + 1-1.5 + 1.5-2 + 3-5 + 0.5 + 1.5-2 + 1 + 0.5-1 = **11-16 agent-days** *(check)*. That **excludes** review rounds, x1's turnaround and owner waits, which can each add days.

**Shared tooling (Q10).** OR:10 authorizes only the step 2 snapshot changes to the two gate tables and the LED package. Further shared tooling edits need separate approval.

The engine change that follows the pause (CP commit 3) must preserve:
- CP's checker-to-split-rule mapping, re-keyed to LR ids;
- the constants-table parity test;
- optional D24 and bridge fields;
- AFE-3a's `table3a.py` import of `gate3_v2`.

**Excerpts for umbrella rows.** Each board config maps every checker row to its rule ids, e.g. checker `LR-1` → LR-1 plus its LR-15+ parts. The table prints the first sentence of each part, so an umbrella sentence is never the only excerpt. Live gate-3 stays blocked until then.

**After the pause, in order:**
1. CP commit 3;
2. the D33 follow-up (`HOP-VIA-MODEL-PLAN.md`, now D38);
3. AFE-3a, then AFE-3b.

J's no-order rule holds throughout. The `rules-c1 partial` stash stays untouched.

## 6. The SDR documents

| file | under the lint? | checks |
|---|---|---|
| `docs/sdr-requirements.md` (RX, TX, CO, CK, PR, LK) | **yes**, as a `LINT_SETS` entry | L1-L8 with x1's own ledger section. Its PR-1 is namespaced to that file |
| `docs/sdr-decisions.md` (new, x1's) | yes | same entry format as the AFE log; backfilled from git by x1 |
| `docs/sdr-interface.md` (a test contract) | yes, partly | file cap and cell cap with exceptions; L8; no ledger |
| `hardware/sdr-design/**`, `sdr-acceptance/**`, READMEs, coverage | yes, partly | file cap and L8 only; stored reviews exempt from L8 |

x1 owns its files and their contents. The plan supplies only the checks, and it does so after x1 agrees (step 5).

## 7. Owner decisions

| Q | question | scope | answer |
|---|---|---|---|
| Q9 | Does the pause halt the AFE-3a 22 Ω build and AFE-3b round 3? | — | **answered yes** (D39); Q12 closed |
| Q13 | Where do the canonical LR rows live? | Layout rules | **A**, defined in `afe-rules.md` with redirects in `afe.md` |
| Q10 | May the two gate tables and status LED package read frozen copies? | Step 2 only | **Yes**, keeping frozen outputs byte-identical |
| Q-A through Q-G | V2 limits and component choice | Both boards | Answered in D39, summarized in §2.3 |

The eight LR bindings follow redirects under Q13 option A. L6 checks their targets. Step 8 waits for x1’s written acceptance at step 5.

## 8. CP under LR ids

Done, as answered in Q2:
- AR-n is dropped, not kept as a view;
- CP's split targets become LR-15 onward, with an umbrella for each split row;
- board ids are `LR3a-n` and `LR3b-n`;
- CP commit 1's guard is replaced by L9 and the snapshots;
- the deciding entries and the status column record partial supersession (§2.6);
- CP commit 3 needs the rule-source field, the checker-to-rule map and optional D24, and no AR map.

## Response to round 2

All nine round-2 findings were taken in revision 3:
- the V2 disposition;
- PW-6 and AW-3;
- the supersedes marking;
- the D34-D39 entries;
- Q9;
- lint staging;
- shared tooling (Q10);
- the step 0 corrections;
- the SDR section.

Round 3 corrected the parts of those responses listed in the next table.

## Response to round 3

| # | finding | response |
|---|---|---|
| 1 | decision dependency | D15 and D19 decided D-V2-2 and D-V2-3. D19 supersedes the 44 dB clause. D15 decided D-V2-6 for both boards. D39 records Q-A through Q-G (§2.3) |
| 2 | wrong supersedes placement | The supersedes field now sits on D33, D18 and D30, and D34's is empty. D35 cites J:5-6 and keeps J:48-69 whole. The overlap of D ids with pin names and diodes is handled by the lint's scope, not by renumbering |
| 3 | Q9 answered | Recorded in OR (appended) and in D39. §5 now says all design is paused, x1 included, until both benches confirm and the owner says so. Q12 is closed |
| 4 | lint | SDR enforcement deferred until x1 accepts; L6's x1 check stays active. PW-6 gets a scoped exception. Baseline content is kept where it can be read back. L6 follows redirects, with a missing-target fixture. Caps trial-fitted (56,970 / 11,972 / 39,106 bytes) and enforced only once they fit |
| 5 | AW-3 losses | Restored, as an umbrella plus one row. The clause table now lists non-requirements and derived figures, so losses of this kind are caught |
| 6 | LR placement | The owner chose Q13 option A |
| 7 | effort | 11-16 agent-days *(check)*, waits excluded, with the step sums shown |
