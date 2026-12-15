> Historical record. Decision status is superseded by D39 in docs/afe-decisions.md.
# Step 1: inventory of the AFE document set, on HEAD 6db52bbe

Read-only. Taken on branch `afe-j602-correction` at `6db52bbe` (the step 0
merge), working tree clean. `origin/main` = merge-base = `fbfeb87f`. The plan's
audit commit was `2f89aa89`; between `2f89aa89` and `6db52bbe` none of A, V2,
P, J, CLAUDE.md, writing.md or hardware.md changed. Three files did:
`docs/design-workflow.md` (+4/-3), `docs/sdr-requirements.md` (+25/-13),
`docs/sdr-interface.md` (+14/-14), plus two new SDR review files.

Abbreviations as in the plan: A = `docs/afe.md`, V2 = `docs/afe-v2.md`,
P = `docs/afe-plan.md`, W = `docs/design-workflow.md`,
J = `hardware/afe-proto/docs/j602-correction-plan.md`, x1 = the SDR bench's files.

Method: rows were parsed by `^| <ID> |` with a script (kept beside this file in
`work/rows.py`, `work/hist.py`). Characters are Unicode characters of the raw
cell, markdown included; bytes are UTF-8. Sentence counts use a heuristic split
on `. ` + capital, with decimals, units, `e.g.`, `p.`, `Fig.`, `Rev.` and `Sec.`
not counted as boundaries. A bold lead-in ending in `.` counts as a sentence.

## 1. The table (plan section 1, refreshed)

| file | size at HEAD | kinds | text readers | note |
|---|---|---|---|---|
| A | 389 lines, 99,019 bytes. **98 requirement rows** (SM 4, SC 12, DF 4, AW 8, PA 9, PR 4, PW 7, CA 1, EN 1, MC 11, LR 13, VT 19, AN 5), 56,970 bytes with newlines; LR rows 11,972 of them. Requirement cell median 362.5 chars, max 3,946 (PA-3, A:211). **33 D rows** (D1-D33), 25,971 bytes, max 6,720 chars (D30, A:386) | requirements; decisions (section 16, A:351-389, 26,123 bytes); Due facts (section 4, A:61-116, about 7.2 KB); tests (section 12); analysis; process (sections 1, 14); scope (15) | gate-3: `pcbtools/gate3/engine.py:309-314` (`lr_texts`, regex `^\| (LR-\d+) \| (.*) \|`), `:811-818` (first sentence of each LR row, 230 chars), `:858-861` (D24 row and quote), `:907` (MC-1 pattern), `:995`; `pcbtools/boards/gate3_v1.py:28` (`RULE_DOC`), `:112-113` (D24 patterns), `:164` (MC1_PATTERN); `gate3_v2.py:23`, `:62-63`, `:94`; `v2/tasks/status-leds/make_package.py:44`. Cited by name in 117 files; about 422 files match an AFE id pattern, with false positives (SC-70 footprints, JPEG bytes) *(check)* | the regexes need one-line rows with `\| LR-n \|` cells; see X15 for MC1_PATTERN |
| V2 | 189 lines, 45,023 bytes. 94 table rows excluding separators, 39,106 bytes (38,824 without the header rows) | rules V2-1..9 (V2:17-25, restated as rows V2:51-57 for V2-1,2,3,4,5,8,9); amendments (sections 3.1-3.4, 4, 5: V2:59-154); tests (V2:158-166); D-V2-1..18 (V2:170-189). **D-V2-1..4 and D-V2-6 carry a recommendation and no decision** (the plan named 1..4; D-V2-6 is conditional, see DISPOSITION-V2.md) | `make_package.py:45`; cited by name in 19 files (11 of them .md) | |
| P | 242 lines, 17,466 bytes | process, gates G0-G5, traceability | agents | cites "VT-1 to VT-17" (P:112), a range over withdrawn VT-9; "LR-1 to LR-11" (P:100), a range over LR-12 |
| W | 202 lines, 12,451 bytes | process for PCB design by agents | agents, x1 | W:194 links A |
| J | 312 lines, 17,444 bytes | owner's rulings (J:5-6, 8-16), criteria 0-4 and the result-table rule (J:47-69), study of AFE-2 in place | agents | on this branch only (not on `origin/main`), with `hardware/afe-proto/docs/testing.md`, `tests/events.json`, `tests/tiers.json` |
| AFE-1/AFE-2 records | `hardware/afe-proto/kicad/**`, `v1/**`, `v2/**` (including `v2/parts.md`, `v2/sim/**`, `v2/layout/gate3/GATE3.md`), tag `afe-2-as-built` | history, frozen tests | frozen suites | not reworded. `v2/parts.md:430,457,466` cite V2's VT ids by their pre-renumbering meaning (X13) |
| `hardware.md`, CLAUDE.md, `writing.md` | 812 / 1,867 / 85 lines | facts, routing, style | all | CLAUDE.md:98-99 says the AFE PCB and simulation assets "are still to be created"; both exist (stale) |
| AFE-3a, AFE-3b designs | worktrees `../due_oscilloscope-wt/afe3-new/hardware/afe-proto/v3` (AFE-3a) and `../due_oscilloscope-wt/afe3b/hardware/afe-proto/v3b` (AFE-3b, not a git checkout) | designs; read here only for their BOMs | — | both implement V2's circuit: U101/U301 TPH2502 duals, U502 ADS1115 (C37593), back-termination R301 ∥ R302 = 2 × 100 Ω 1% 1206 (C17901), R305 150 Ω, R306 3 kΩ, C101 18 pF, C102 47 pF (`v3/fab/out/COPPIA-AFE-3a-REVA-bom.csv`, `v3b/BOM.csv`). No `RULES.md` exists yet for either |
| **x1** | `docs/sdr-requirements.md` 112 lines, 9,755 bytes; `docs/sdr-interface.md` 218 lines, 16,264 bytes; `hardware/sdr-design/**` and `hardware/sdr-acceptance/**`, 373 files | x1's requirements, test contract, designs, reviews | x1 | see section 2 |

## 2. x1: what it defines and what it cites

**Definitions at HEAD** (requirement table, sdr-requirements.md:38-60): RX-1,
RX-3..RX-10 (9; there is no RX-2), TX-1..TX-8 (8), CO-1, CK-1, PR-1 (:59),
LK-1: **21 definition rows**. The plan's "RX 13, TX 9, PR 2, LK 2" counts
mentions, not definitions. The bench-test table repeats two ids as first cells,
`| RX-4 |` (:109) and `| LK-1 |` (:112), and others in compound cells
(`| RX-6 tones ... |`, `| PR-1 above 0 dBm, TX-4, CK-1 |`). An L1/L5 parser
keyed on the first cell will read :109 and :112 as second definitions (X16).

**The binding row** (sdr-requirements.md:20, anchor "these rows of [afe.md]"):
MC-1, MC-3, MC-4, MC-5, MC-6, MC-9, MC-10, MC-12; PW-1, PW-2 ("where a rail is
made"), PW-4, PW-5, PW-6; LR-1, LR-2, LR-4, LR-9, LR-10, LR-11, LR-13, LR-14.
**21 ids**, expanded from "MC-3 to MC-6", "PW-4 to PW-6", "LR-9 to LR-11".
Row :21 (Mounting): "MC-1's standoff requirement does not apply"; MC-1
(A:254) already says "no mounting hole and no standoff" (X6 stands).

**Every AFE id cited in x1's files at HEAD** (pattern
`(SM|SC|DF|AW|PA|PW|CA|EN|MC|LR|VT|AN)-n`, `V2-n`, `D-V2-n`; PR and bare `Dn`
excluded because x1 defines its own PR-1 and `Dn` collides with Due pins):

| file:line | AFE ids |
|---|---|
| docs/sdr-requirements.md:20 | the 21 above (ranges written "MC-3 to MC-6", "PW-4 to PW-6", "LR-9 to LR-11") |
| docs/sdr-requirements.md:21 | MC-1 |
| hardware/sdr-design/README.md:17 | PW-1 |
| hardware/sdr-design/a/architecture.md:90, 101, 108, 110 | MC-1; PW-4; PW-4; LR-9, MC-12 |
| hardware/sdr-design/b/architecture.md:41, 58, 90, 113, 115 | MC-12; **`MC-1, MC-3–6/9/10/12, LR-1/2/4/9–11/13/14`** (en-dash ranges and slash lists); LR-9; PW-1, PW-4, PW-6; PW-2 |
| hardware/sdr-design/reviews/round1-claude.md:15, 16, 20 | PW-6; PW-2; MC-1, PW-1, LR-9, MC-12 |
| hardware/sdr-design/reviews/round1-codex.md:15, 17, 19, 28 | MC-12; PW-1 (and "PW-1/2/4–6" shorthand); MC-1; MC-3, LR-1 |
| hardware/sdr-design/reviews/round3-claude.md:10 | MC-1 |
| hardware/sdr-design/reviews/round3-codex.md:10, 27 | MC-12; PW-1, PW-4 |
| `hardware/sdr-acceptance/**` | none |

Links to A from x1: sdr-requirements.md:20 (`[afe.md](afe.md)`),
round1-codex.md:17 (`[House](docs/afe.md)`, a path that resolves only from the
repo root, not from the review's folder; reviews are L8-exempt as stored
outputs). W:194 links A.

## 3. Findings

X1-X9 of revision 2 stand except X8, which is corrected here.

- **X6** stands: MC-1 has no standoff (A:254); x1's :21 exception binds nothing.
- **X7** stands: A (A:235) and x1 (sdr-requirements.md:59) both define PR-1.
- **X8, corrected.** `00d3dba9` (2026-11-10) renumbered **sections** (A's section 9
  "Phase 2" removed, 10-19 became 9-18), **not ids**: VT-10..VT-17 and D1..D11
  keep their numbers across it and VT-9 is left as a gap. The one id
  renumbering in the history is in V2 at `d2e24b60` (2026-11-12): V2's VT-19,
  VT-20, VT-21 became VT-20, VT-21, VT-22 when A issued VT-19 (Layout) in the
  same commit. Two ids changed meaning:
  - VT-19: V2's shared-rail coupling test (`82096d0b` to `d2e24b60`), then A's
    Layout test.
  - VT-20: V2's direct-sense-input test, then (after the shift) the shared-rail
    test. VT-21 inherited "direct sense input" and was rewritten to "the
    jumper ratio measurement" at `5352eea7` (D-V2-5).
- **X10, refreshed.** HEAD differs from `origin/main` by 50 files (+1,889/-507).
  Among the AFE docs: A (+27 lines: CH1=A0, D31-D33 and their row edits), P (4
  lines), CLAUDE.md (+57), J (new on this branch). The plan's 391 counted the
  pre-merge state.
- **X11** stands, widened: D-V2-6 also rests on an undecided recommendation
  (DISPOSITION-V2.md).
- **X12 (new). Ranges over withdrawn or missing ids.** "VT-1 to VT-17" (P:112)
  spans withdrawn VT-9; "LR-1 to LR-11" (A:323 VT-19, P:100) spans LR-12,
  which has no row; "MC-1 to MC-12" (A:318 VT-14) spans withdrawn MC-2;
  "LR-1 to LR-10" (A:368 D12, V2:140). L6's range expansion has to treat a
  withdrawn or row-less id inside a range as a skip, not a failure, or these all fail.
- **X13 (new). Stale citations of reused ids.** `v2/parts.md:430` and `:466`
  cite "VT-20" for the direct-sense-input evidence (now VT-20 is the
  shared-rail test, and the direct sense input no longer exists, D-V2-5);
  `v2/parts.md:457` cites "VT-19" for the rails' transient response (now VT-19
  is A's Layout test; the shared-rail test is VT-20). L6 will resolve all three
  to the wrong row and pass.
- **X14 (new). Double definitions inside V2.** V2-1, V2-2, V2-3, V2-4, V2-5,
  V2-8 and V2-9 are each a row twice (rule table V2:17-25 and section 2
  V2:51-57). VT-6 and VT-12 (V2:163-164) and "VT-10 (addition)", "VT-23
  (addition)" (V2:165-166) re-use A's ids as amendment rows. L5's "one
  definition per id" needs V2 in `PENDING` (as the plan's staging has it) or
  a rule that the rule table is an index.
- **X15 (new). A gate-3 pattern already misses.** `gate3_v1.py:164` and
  `gate3_v2.py:94` look for "Amended by the owner, 2026-11-13 ... overhangs
  the Due by %g mm on each long edge"; A:254 now reads "The outline extends
  past the Due by one band on each long edge", so the packages take the
  `MC1_MISSING` branch. The frozen snapshots in step 2 preserve that output
  as it is; it is not a step-2 regression.
- **X16 (new). x1's bench table repeats ids as first cells** (section 2).
- **X17 (new). Self-contradictions inside live A rows**, which step 6 will meet:
  - VT-15 (A:319) begins "On the ±5 V range (D18)" and then says "on the
    ±1.25 V range";
  - SM-3 (A:130), DF-2 (A:177), DF-3 (A:178), DF-4 (A:179) keep ±1.25 V
    clauses that D18 removed;
  - LR-11 (A:286) asks for 0.25 mm and cluster keys, while D30(1c) (A:386) and
    the owner's consolidation Q7 (OR:6) set 0.15 mm both ways and no keys;
  - AW-7 (A:192) takes the AWG offset from the 3.3 V rail, while D-V2-12
    (V2:183) and V2:87 take it from the REF3030E;
  - MC-12 (A:264) keeps the two scope amplifiers in separate packages, while
    D16 (A:372) and V2-2/D-V2-11 share one dual;
  - D15 (A:371) says "three measured ladder taps", while D-V2-14 (V2:185,
    later the same day) leaves two;
  - SC-9 (A:166) lacks a full stop before "The full-scale input".
- **X18 (new). Other id families exist that the ledger does not cover:** the
  gates G0-G5 (P), the tiers T0-T5 (J and the owner's AFE-3 brief), criteria
  0-4 (J:52-58), board names AFE-1, AFE-2, AFE-3a, AFE-3b, sim-check ids such
  as `PA-9/ads`, `SC-9/DC`, `HDR/detect` (`v2/sim/powercal/report.md`) and
  approval ids M-3, M-7, M-10, R2 (`sim/powercal/report.py:19`). Whether L5
  covers any of them is a reviewer question; the draft ledger lists them
  under "outside the ledger".
