# AFE-3 family rules: audit and consolidation plan (revision 2)

Audit at `2f89aa89`; the repository is unchanged. "AFE-3" here means the family: AFE-3a is `v3/` (branch `afe3-new`) and AFE-3b is `v3b/` (worktree `afe3b`). A = `docs/afe.md`, V2 = `docs/afe-v2.md`, J = `hardware/afe-proto/docs/j602-correction-plan.md`.

## 1. Inventory

Requirement rows, LR-10, LR-13, LR-14, D13, D14, D29, D30, D31 and D32 are live, and CH1=A0 is consistent (A:81, 153; the memory note saying otherwise is stale). Listed below: rows with a finding.

| id | meaning | source | status for AFE-3 |
|---|---|---|---|
| V2-1..9, D-V2-1..18 (V2:17-25, 172-189) | the version 2 differences | owner 2026-11-11..13 | AFE-3 uses the v2 circuit; D-V2-17 binds AFE-3a (owner 2026-12-14, scratch only); not stated for AFE-3b |
| MC-1 (A:254) | outline, silk-only bands, no mounting hole | 2026-11-11..12-13 | live; quotes AFE-2's 4.5 mm band depth |
| LR-1 (A:276) | plane; hops ≤10 mm, merge 1.0 mm, neck 0.5 mm; no bridges | D12, D33 | live (D33 is already inside §11.1) |
| LR-2 (A:277) | one-way zones, "with nothing crossing" each channel line | 2026-11-12 | live |
| LR-6 (A:281) | supply star with load-end filters | 2026-11-12 | live; its values are first-round (C4) |
| LR-11 (A:286) | blocks, designators, test points, silk content | owner 11-12..11-14 | live; contradicts itself (C5) |
| D3 (A:359) | 8 MHz on ±5 V, 7 MHz on ±1.25 V | 2026-11-11 | ±1.25 V clause superseded by D18 |
| D12 (A:368) | every layout meets LR-1..10; 2 layers | 2026-11-12 | partly superseded by D33 (frozen boards) |
| D33 (A:389) | no bridges, 10 mm hops, five widths; frozen boards keep their own rules | owner 2026-12-14 | live; checker follow-up not done (C7) |
| CH1=A0, CH2=A1; J602 shift; strict LR-9 for I2C ("no bridge, no crossing, no via") | J:16-19, A:81 | owner 2026-12-13 | live; the I2C reading is in a working plan only |
| Selection criteria 0-4 (T0, cost, validation, tidiness, performance) | J:48-60 | owner 2026-12-13 | live, owner-ranked; T0's list is written here |
| T1-T5 layering | `COMMON.md:9` (brief) | "owner rulings" per the brief | **no `docs/` source** |
| copper-to-edge 0.45 mm | `boards/v2_layout.py:99-102`, `gate3_v2.py:98-99` (DEV_EDGE), `kicad/gate3/notes.md` item 9 | spec team ruling, 2026-11-13 | live in board setups; not an owner ruling |
| ALLYES (1)-(7); three 22 Ω parts on AFE-3a's negative rail | `OWNER-2026-12-14-ALLYES.md` | owner 2026-12-14 | live per board, scratch only; (1) is a conditional trial, (4) not accepted |

## 2. Conflicts and resolutions

| # | finding | resolution |
|---|---|---|
| C1 | LR-2 says "nothing crossing" a channel line (A:277); LR-4 allows LR-1 hops on the ADC path (A:279) | Q4; interim rule follows LR-4/D33, VT-19 judging |
| C2 | D12 ("first round's included") vs D33 and `testing.md:59` | D34 marks D12 superseded in part |
| C3 | SM-3 and D3 carry the dropped ±1.25 V; 8 MHz (scope) and 7 MHz (AWG, D31) are otherwise consistent | No limit change; mark the clause; the master cites SM-3 and AW-3 by id |
| C4 | LR-6 names the first round's filters. AFE-3a has three 22 Ω parts on the negative rail and one shared branch at U101 | The master keeps the topology. AFE-3a's RULES.md points at its schematic/BOM and the D34 row |
| C5 | LR-11 asks for an arrow, then bans arrows | Closed by D30 (A:386). D34 marks the clause superseded in part |
| C7 | D33 checker gap: AFE-3a `gates.py:33` has `HOP_MAX=3.`; pcbkit has no merge or neck test; `table3a.py:27` still accepts bridges | This is the D33 follow-up, a separate plan (§4, commit 5) |
| C8 | Checker values. **Owned by rows:** KEEPOUT 10 (LR-5), POUR_KEEP_BACK 0.5 (LR-4), TRACK_MIN_LEG 0.6 (LR-13); D32(2) fixes LR-4's measurement method and calls INV_MAX 5.0 a checker constant no row names. DECOUP_MAX 3.0 is loosely LR-4's "a few millimetres" (labelled LR-12). **Gap:** pcbkit `READ_MARGIN` 0.15 is D30(1c)'s rule; `silkread.py:34` keeps `OWN_MARGIN` 0.25 from superseded D30(1), and the placer uses it as a search preference (`placer.py:338-342`). Unowned: FB_MAX 14.0, GND_VIA_REACH 3.0, other LR-13 tunables | Constants table, **"checker values, not rules"** (closed, §5); 0.15/0.25 is Q7 |
| C9 | "AFE-3" in J and `v3/gates.py:1` | Write "AFE-3 family" or "AFE-3a"; rename nothing (closed, §5) |
| C11 | The family's requirement base is not stated | Q2a, Q2b |
| C13 | The briefs still prescribe VREF bridges | Closed by D33(1); briefs cite the master |
| C14 | Frozen packages read the live `afe.md` (`engine.py:309, 813, 858-860`). They are frozen by convention only | A guard (§4, commit 1) |

## 3. Proposed structure

- **Master: `docs/afe-rules.md`.** Ids are `AR-n`, never reused. Columns: id, rule, source (a D row or a dated owner ruling, never scratch), status (live, or superseded by AR-m).
  Sections run from applicability and requirement base to selection criteria (J:48-60), plus the constants table, "checker values, not rules".
- **Per board:** `v3/RULES.md` (`AR3a-n`) and `v3b/RULES.md` (`AR3b-n`). A board rule sets a parameter left to the board, records an owner-sourced exception (naming the AR row and the config entry), or records a board-only ruling with its conditions as given. Values stay in the schematic/BOM.
- **Decisions:** a rule says what; a D row says who, when, why, and need/floor/margin.
- **Changing a rule:** a wording fix keeps the id. A change of meaning gets a new id and a D row, and the old row is marked "superseded by AR-m (Dn)". Nothing is deleted.
- **AFE-1/AFE-2:** `afe.md` §11.1 and D24 are their frozen report inputs (first sentences, D24 quote, MC-1 match: pinned by the guard). As requirements, §11.1 already contains D33 (A:276, 285) and is historical; superseded text is marked, never deleted.

**Mapping (old → new, one to many where noted):** LR-1 → AR-2 plane, AR-3 hops, AR-4 no bridges, AR-5 stitching; LR-2..LR-5 → AR-6..AR-9; LR-6 → AR-10 (topology) and AR3a-n/AR3b-n (values); LR-7, LR-8 → AR-11, AR-12; LR-9 and D14 → AR-13; J's strict I2C reading → AR-14, **written only after Q3**; LR-10 → AR-15 (board house), AR-16 (widths); LR-13, LR-14 → AR-17, AR-18; LR-11 and D30 → AR-19 (blocks), AR-20 (silk); D29 and D-V2-18 → AR-21; MC-4, MC-9 and J's allocation → AR-22; MC-1 → AR-23 (cites it); J's criteria 0-4 → AR-24; T1-T5 and 0.45 mm → only after Q6; D32(3)-(5) and ALLYES (5)-(7) → AR3b-n; ALLYES (1)-(4), D-V2-17 binding and the filters → AR3a-n.

## 4. Migration

**What reads `afe.md` today.** All of it is gate-3:

`lr_texts` (`engine.py:309`, `^\| (LR-\d+) \|`), looked up by LR id through `LR_DOC_ROWS` (`engine.py:813`); D24 via `D24_ROW_PATTERN` and `D24_QUOTE_PATTERN` (`engine.py:858-860`); `MC1_PATTERN` (`gate3_v1.py:164`, `gate3_v2.py:94`; per board, through each board's `OVERHANG`); and AFE-3a's `table3a.py` through `from gate3_v2 import *`.

Bridge, `D24_*` and `MC1_*` fields are required (`gate3/table.py:18-39`) and always consumed (`engine.py:844-874`).

**Both MC-1 patterns match nothing today** (checked at 4.5 and 5 mm), so both committed `GATE3.md` files carry `MC1_MISSING`; that outcome is what must stay.

**Tests:** both frozen equivalence tests (`test_gate3_equivalence.py` for v2, `_v1.py`; `tiers.json:26-27`) demand `GATE3.md` and every data file byte for byte. The golden cache does not protect them: `conftest.py:_golden_skip` (line 296) never caches a frozen item, so `golden_inputs.json` entries for them do nothing. `events.json:18` maps `afe.md` to `test_gate3_pieces` and `test_gate3_table` (commit tier).

**So** a regex change cannot reach AR rows. The engine needs a rule-text source parsed separately from the decision lookups, an explicit per-board map from checker row to rule ids (one to many, e.g. `LR-1 → AR-2..AR-5`), and the bridge and D24 fields made optional under D33. The D24 and MC-1 lookups keep matching `afe.md` for v1, v2 and AFE-3a.

**Commits.** Each one is reviewed before it lands, and each runs the commit and push tiers plus both frozen suites (`AFE_RUN_FROZEN=1`, PCB tooling required).

1. **`doc` + guard: D34 and the frozen-input guard.**
   **D34 (wording approved by the owner first, Q0)** records only the 2026-12-14 owner rulings and keeps their distinctions:
   - ALLYES (2): D-V2-17's swing guarantee binds AFE-3a unconditionally; the loaded simulation decides only whether the shortfall is escalated;
   - the later authorization of three 22 Ω parts on the negative AWG rail;
   - (1) the six filter positions as a conditional trial, (3) the shared U101 branch, (5)-(7) AFE-3b's round-3 permissions;
   - outstanding, not accepted: (4) BNC label readability; Slot/BR512 pending the render; every placement awaiting the owner's eye;
   - D33's follow-ups as named in D33.

   It marks D12, D3's ±1.25 V clause and LR-11's arrow clause "superseded in part", after each row's first sentence. `\| D34 \|` does not match `\| D24 \|` (verified). The consolidation gets its own D row only after Q1.

   **Guard (commit tier, registered on the `docs/afe.md` row of `events.json`):** for both tables it calls `engine.lr_texts` and the steps at `engine.py:817-818` (strip `**`, split on `. `, truncate to 230) over `LR_DOC_ROWS`, and hashes the rendered excerpts, not the whole rows; it checks each table's D24 match and pins each table's `MC1_PATTERN` (own `OVERHANG`) to **no match**. Broken once on purpose; both frozen suites then run with `--require-tool=pcbnew`. 0.5-1 day.
2. **`doc`: `docs/afe-rules.md`** after the owner answers, without AR-14 until Q3, plus a CLAUDE.md routing row. 1 day.
3. **`tools`: engine changes.**
   Rule-source field, id map, optional bridge fields, a doc-parity test for the constants table; done when both frozen packages stay byte-identical. 1.5-2 days *(check)*.
4. **Per board: `RULES.md` plus constant imports only.** 0.5 day each.
5. **The D33 follow-up, its own reviewed plan.** It covers:
   the hop checker (via-centre span, exactly two vias, opening merge, neck, crossing restrictions, widths, bridge count 0, pad-edge measurement per D32(2)), the hop-inductance model, and the rerouting and BOM changes. Plan: `/tmp/claude-1000/s/564502138271/scratchpad/codex/HOP-VIA-MODEL-PLAN.md`, not repeated here. Effort is per that plan; the rerouting is several routing rounds per board, not days *(check)*.
6. **`doc`:** fold J's allocation and (after Q3) the I2C reading into the master; the briefs cite the master.

## 5. Owner questions (yes or no)

Questions that decide direction come first.

| Q | question | marking | recommendation |
|---|---|---|---|
| Q0 | Write D34 with the scope and wording above (2026-12-14 rulings only)? | changes the outcome | yes |
| Q1 | One master `docs/afe-rules.md` plus a `RULES.md` per board, with `afe.md` §11.1 kept as the frozen AFE-1/AFE-2 input? | changes the outcome | yes |
| Q2a | Is `afe-v2.md` part of AFE-3a's requirement base (beyond D-V2-17)? | changes the outcome | yes |
| Q2b | And of AFE-3b's, so D-V2-17 binds it too? | changes the outcome | yes |
| Q3 | Does J's reading of LR-9 ("no bridge, no crossing, no via" for SCL/SDA) bind AFE-3a and AFE-3b as a whole? | changes the outcome | yes |
| Q4 | Does LR-2 ("nothing crossing" a channel line) bar hops under A0/A1? | changes the outcome | **no**: LR-4 (A:279) puts the ADC path "over solid plane except at LR-1 hops (D33)", and D24 accepted 9 bridges over ADC or reference lines on v2 (A:380), so LR-2 was never read to bar crossings. Interim rule follows LR-4/D33, with VT-19 as judge |
| Q5 | May VREF and TAP lines be crossed by a hop under them (the brief's tier T2, `COMMON.md:9`, says no bottom copper under them)? | changes the outcome | no |
| Q6a | Promote T1-T5 from the brief to a master rule? | changes the outcome | yes |
| Q6b | Promote copper-to-edge 0.45 mm (spec team ruling, `boards/v2_layout.py:99-100`; `kicad/gate3/notes.md` item 9) to a master rule? | changes the outcome | yes |
| Q7 | Does D30(1c)'s two-way 0.15 mm (`READ_MARGIN`) govern designator placement, retiring `OWN_MARGIN` 0.25? | changes the outcome | yes |

**Closed** (each can be overruled):

- LR-11's arrow clause, by D30 (A:386: "no arrows, arrowheads or leader lines").
- The ±1.25 V clauses in SM-3 and D3, by D18 (A:374).
- The briefs' bridge rules and AFE-3a's `HOP_MAX` 3.0, by D33(1) and (2) (A:389).
- Constants table: closed, because it is labelled "checker values, not rules" and changes no value, so neither answer changes the outcome.
- "AFE-3" in J: closed, because J:48-52 names the two designs as AFE-3 in `v3` and `v3b`, so it means the family.

**Style example (final wording):**

> | AR-4 | No bridge part. Where a crossing is unavoidable after the lane and part-orientation options, it is a bottom hop with two vias (AR-3), with the plane kept whole as far as the layout allows. No hop runs under AR-7's high-impedance copper or under an inverting node. Each hop is listed in the layout table with its length, what it crosses, why it is unavoidable and its smallest neck. A 0 Ω part with a circuit function is not a bridge. | D33(1), (2) | live |
>
> | AR-16 | Tracks use five widths: 0.15 mm (floor, fine-pitch breakouts, necks), 0.20 (default signal), 0.30 (supply branches), 0.40 (supply trunks, charge-pump loop), 0.60 (ground-pin connections, widest runs); a pour where wider fits. High-impedance +IN and inverting nodes use 0.15 or 0.20. A track meets a narrower pad by necking to the largest permitted width no wider than the pad's narrow side, never below 0.15 mm. | D33(3) | live |
>
> | AR3a-2 | Three 22 Ω parts in parallel on the negative AWG rail, as drawn in the AFE-3a schematic and BOM (D34), are this board's values for the supply-filter rule (AR-10). Whether LR-6 is met is not ruled. | D34 | live |

## Response to review (round 1)

All round-1 findings were verified and taken: §4 rewritten (engine id map, optional bridge fields, frozen byte-identity); the D33 follow-up split out to HOP-VIA-MODEL-PLAN.md; scratch rulings recorded in D34 first; C8 corrected; examples made faithful; LR-2 and J's criteria added; questions split and closed as asked.

## Response to round 2

| finding | response |
|---|---|
| MC-1 no match; guard must call the engine; golden fix ineffective | Verified (4.5/5 mm; `conftest.py:296`; `tiers.json:26-27`); guard rewritten, golden claim dropped |
| D34 scope | Only 2026-12-14 rulings, distinctions kept; owner approves scope (Q0); consolidation D row after Q1 |
| Q4, Q6b, Q8, Q9 | Q4 now no (A:279, 380); 0.45 mm traced to the spec team; Q8, Q9 closed with reasons |
| C8; AR3a-2 | TRACK_MIN_LEG, D32(2), placer preference added; AR3a-2 leaves LR-6 unruled |
