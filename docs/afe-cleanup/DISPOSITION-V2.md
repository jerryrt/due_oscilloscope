> Historical record. Decision status is superseded by D39 in docs/afe-decisions.md.
# Step 1b: disposition of every V2 amendment, for AFE-3a and AFE-3b

Read-only, on HEAD `6db52bbe`. Plan 2.3: folding V2 into A must not enact a
recommendation. Each line below is one amendment in V2 sections 2-6 (and the
rule table it restates), with the decision it rests on, that decision's state,
how it applies to each board, its conflicts with live rows, and a proposed
status. **Proposed** means the author's proposal for the reviewers; nothing
here is decided by this file.

## How V2 reaches the two boards

- **V2 is in both boards' requirement base**: the owner's consolidation Q2a and
  Q2b, "afe-v2.md is in both boards' requirement base so D-V2-17 binds both"
  (OR:6, 2026-12-14, "all recommended"). OR:2 item (2) separately binds D-V2-17's
  ±1.5 V swing to AFE-3a, and OR:5 sets AFE-3a's negative AWG rail filter to
  three 22 Ω in parallel to meet it.
- **Both boards implement V2's circuit**, read from their BOMs
  (`due_oscilloscope-wt/afe3-new/hardware/afe-proto/v3/fab/out/COPPIA-AFE-3a-REVA-bom.csv`
  and `due_oscilloscope-wt/afe3b/hardware/afe-proto/v3b/BOM.csv`): TPH2502
  duals U101 and U301 on both, ADS1115 U502 (C37593), back-termination R301 ∥ R302 = 2 × 100 Ω
  1% 1206 (C17901), Rvr R305 150 Ω, Rbin R306 3 kΩ, C101 18 pF, C102 47 pF,
  scope dividers 470k/300k/330k. AFE-3a's exported BOM is dated 2026-12-14 00:27
  and predates OR:5's third 22 Ω part. So, unless a line says otherwise, an
  amendment applies **to both boards identically**, and "AFE-3a / AFE-3b"
  reads "both".
- **D15** (A:371, 2026-11-12, "the owner took both", `916e8bf1`) gave version 1
  V2's precision ADC and passives "with afe-v2.md section 4's consequences
  applying to version 1 as written", and **D19** (A:375, `d4fc6daa`, an hour
  later) then set version 1's 1% figures. D19 decided, for version 1, the
  figures that D-V2-2 and D-V2-3 asked for.

Decision states: **decided** (a D or D-V2 row says "Decided", or an owner rule
of V2's header, or a written OR ruling); **open** (a recommendation only);
**conditional** (a recommendation with a condition, not recorded as met).

Proposed statuses use plan 2.2: `live`; `pending <D>` (base limit live, the
amendment shown beneath); `superseded by <D>`; `superseded in part by <D>`;
`reason` (a derivation, which goes to the deciding entry's reason); `record`
(history, to the log or the AFE-1/AFE-2 records).

## 1. Section 2: the rules (V2:17-25 and V2:47-57)

| # | amendment | V2: | target row(s) in A | rests on | state | AFE-3a / AFE-3b | conflicts with live rows | proposed status |
|---|---|---|---|---|---|---|---|---|
| R1 | V2-1: one negative rail, shared by scope and AWG; PR-2 at A0, A1 and the DAC pin in every state, including a stage at the negative rail; coupling through the rail counts against SC-9 and AW-6; PW-1, PW-2, PW-7 apply with both loads | 17, 51 | PW (new row PW-8, or into PW-2), SC-9, AW-6 | owner rule 2026-11-11 (V2:13) | decided | both. AFE-3a's negative-rail AWG filter is three 22 Ω (OR:5) | MC-12 (A:264) "the two channels' mid-rail buffers may share one dual": no mid-rail buffers remain (D-V2-10) | live; MC-12's mid-rail clause superseded in part by D-V2-10 |
| R2 | V2-2: dual op-amps only, at most two types; spare halves stated; SC-9 not relaxed; AWG one dual; supply inside the **recommended** operating rating at both rails' worst case | 18, 52 | MC-12 (package part), SC-9 | owner rule 2026-11-11; sharing by D-V2-11 and D16 | decided | both | MC-12 (A:264) "two scope amplifiers in separate packages (SC-9)" against D16 (A:372) and D-V2-11 (X17) | live; MC-12's package clause superseded by V2-2/D16 |
| R3 | V2-3: every passive a JLC Basic part, no Extended passive; values built from Basic values; listed with LCSC number and Basic status from the board house's page, dated; 0.1% requirements recomputed | 19, 53 | MC-12 (passive part); every row naming 0.1% | owner rule 2026-11-11; D15 extends it to version 1 | decided | both | MC-12 "precision parts ... the input-network resistors ... exceptions"; PA-9 "249 Ω 0.1%"; DF-3 "0.1% tolerance at 25 ppm/K"; D11 "0.1%" | live; those clauses superseded by V2-3 (D15) |
| R4 | V2-4: cost reported at 20 and 100 per block; the target is D-V2-1's | 20, 54 | MC-12 (cost part) | owner rule (reporting); target open | decided / **open** | both | none (MC-12's accepted v1 figures are the live limit) | reporting live; target **pending D-V2-1** |
| R5 | V2-5: calibration-only connections by jumper wire on pass-through pins; labelled; verified by measurement; nothing in normal use depends on one | 21, 55 | MC-10, MC-11 (and V2 4's row) | owner rule 2026-11-11; D-V2-5 | decided | both | MC-10 "nothing is wired to the Due's headers", MC-11 "never a jumper" | live; MC-10, MC-11 superseded in part (calibration only) |
| R6 | V2-6: one scope range ±5 V (to ±6 V); AWG guaranteed ±1.5 V into high impedance (±0.75 V into 50 Ω) | 22 | SC-2, SC-11, AW-1 | owner rule, amended by D-V2-7 and D-V2-17 (owner, 2026-11-13) | decided | both (OR Q2a/b; AFE-3a also OR:2(2)) | AW-1 ±1.0 V (A:186) | live; AW-1 superseded by D-V2-17 |
| R7 | V2-7: no TMUX1119 and no analog switch | 23 | PA-4, SC-11, MC-11 | owner rule 2026-11-11 | decided | both | MC-11 allows "a Due-pin-controlled switch" for an undecided choice *(check: an analog switch there would now be barred)*; PA-4's switch already removed by D25 | live; MC-11 superseded in part |
| R8 | V2-8: cheap DC precision ADC, ratiometric to the REF3030E; 15 bits single-ended budget; supplied from +3.3 V analog; I²C or a software bus on edge pins; candidate ADS1115 (SGM58031 second source *(check)*) | 24, 56 | PA-1, PA-2, PA-3 | owner rule (V2-8); the part choice rests on **D-V2-6** (conditional) and **D15** (decided) | decided (rule); part: see Q-D | both carry U502 ADS1115 | PA-1 "16 bits noise-free" (already amended by D15) | live; part choice per Q-D |
| R9 | V2-9: 10 MHz ceiling, no over-design (= D13) | 25, 57 | SM-3, SC-9, AW-3 | D13, owner 2026-11-12 | decided | both | none; its "SM-3's bandwidth stays at least 8 MHz" is SM-3's scope floor, not the AWG's (D31) | reason (D13 restated); no row |

## 2. Section 3.1: scope (V2:59-81)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| S1 | offset centre 0 V at the input (1.63 V at the node), set from the REF3030E through the input resistors; v1 values in v2 positions (0R in R106/R206); compensation 18 pF / 47 pF | 63-66 | SC-2, SC-3 | D-V2-10, D-V2-17 | decided | both (C101 18 pF, C102 47 pF on both BOMs) | PW-1 (A:239) "may be sensed for centring (SC-2, AW-7)" and AN-4 (A:334) assume centring from 3.3 V *(check)* | live; PW-1's centring clause superseded in part by D-V2-10 |
| S2 | SC-2 held, figures recomputed for 1% parts (170.5 / 127.7 mV margins); TPH2502 common-mode margin +76 mV | 70 | SC-2 | V2-3; D-V2-17 | decided | both | none | live (SC-2 unchanged); figures → reason |
| S3 | SC-4 held; 3.51 mV per code; 70.62 to 72.63% | 71 | SC-4 | — | decided (no change) | both | none | live; figures → reason |
| S4 | SC-11 removed; D38 and D39 free (Due pins) | 72 | SC-11 | D18 (A:374) | decided | both | consistent with D18 | `withdrawn (D18)` for SC-11; note is a record |
| S5 | SC-8 held at 3%; relaxed to the design's worst case only if 1% parts cannot meet it | 73 | SC-8 | V2's own condition; **D19** set 5.5% (owner, 2026-11-12) | decided by D19 | both | SC-8 (A:165) carries both 5.5% and the stale 3% | superseded by D19 (5.5% live). V2's condition is what D19 enacted (`d4fc6daa`: 1% parts failed the figures) |
| S6 | DF-2: two difference ranges, about ±3.4 V and ±6.9 V | 74 | DF-2 | derived for V2's **earlier** divider (−1.5 to +3.5 V range); the row itself says "(check: not recomputed for the divider's new ratio)" | stale after D-V2-17 | both use version 1's divider (D-V2-17) | DF-2 (A:177) ±5 V and ±10 V | superseded by D-V2-17: A's DF-2 figures live, minus its ±1.25 V clauses (D18) *(check: no recomputation on record)* |
| S7 | DF-4: one figure, ±0.5% ±1 code | 75 | DF-4 | D18 | decided | both | DF-4's ±1.25 V clause | live; the ±1.25 V clause withdrawn (D18) |
| S8 | PR-1 held; clamp shown; diode current 0.82 / 0.91 mA | 76 | PR-1 | D-V2-17 (values) | decided | both | none | live; figures → reason |
| S9 | SC-3: 1 MΩ within 1% from Basic values, spread on top; 22.0 pF; compensated step ±7.2% | 77 | SC-3 | D-V2-9 (owner), D-V2-17 | decided | both | SC-3 (A:160) "1 MΩ" with no tolerance | live (SC-3 amended) |
| S10 | offset centre from the REF3030E: no buffer, no divider off +3.3 V; the reference has three roles; sink rating and SC-7 budget shown | 78 | new SC row | D-V2-10 (owner) | decided | both | as S1 | live |
| S11 | SC-9 up to 10 MHz; channels share one dual (1.28 LSB); AWG-into-scope 1.52 LSB, VT-10 decides | 79 | SC-9 | V2-9, D-V2-11, D-V2-15, D-V2-17 | decided | both | SC-9 (A:166) already capped at 10 MHz (D13) and sharing (D16) | live; figures → reason |
| S12 | section 5's PAM table for ±5 V applies; AWG ±1.5 V spans about 880 codes | 80 | A section 5 table | D-V2-17 | decided | both | A's ±1.25 V sentence after the table (A:139-140) | reason; A's ±1.25 V sentence withdrawn (D18) |
| S13 | VT-15 on the one range | 81 | VT-15 | D18 | decided | both | VT-15 (A:319) self-contradictory (X17) | live (fixes VT-15) |

## 3. Section 3.2: AWG (V2:83-95)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| W1 | AW-1: ±1.5 V into high impedance, ±0.75 V into 50 Ω, guaranteed by hardware over AW-7's tolerances and AREF 3.20-3.30 V, 86.9% of the window; the top end set by the indefinite short and measured per board | 87 | AW-1 | D-V2-7, D-V2-12, **D-V2-17** (owner) | decided | both (OR Q2a/b); AFE-3a's ~19-20 mV negative-rail shortfall was ruled a stop to confirm in a loaded simulation (OR:2(2)), then met by three 22 Ω (OR:5) | AW-1 ±1.0 V and "92%" (A:186) | live; AW-1 superseded by D-V2-17 |
| W2 | AW-2: at most 1.5 mV per code (0.961 mV derived) | 88 | AW-2 | none of its own: derived from V2-6's range when V2 was written (82096d0b) | decided only through V2 being the base (OR Q2a/b) | both; 0.961 mV meets A's 1 mV too *(check: derived, not measured)* | AW-2 (A:187) 1 mV | live at 1.5 mV, closed line C3 (neither value changes the outcome) |
| W3 | PW-3: an indefinite short survived inside every op-amp rating, no limiter; about 45 / 34 mA; exempt from PW-1's 100 mA, not from 450 mA | 89 | PW-3 | D-V2-7 (owner) | decided | both | PW-3 (A:241) 30 mA, AW-4 (A:189) "about 26 mA" | live; PW-3 superseded by D-V2-7 |
| W4 | AW-8: within the AFE's rails, about −2.02 to +3.41 V, through reset or boot | 90 | AW-8 | **no D row**; V2 text since 82096d0b, in the base by OR Q2a/b | decided only through the base | both: neither board can hold ±2.1 V with a +3.3 V rail AWG *(check: no AFE-3 simulation read)* | AW-8 (A:193) ±2.1 V | live, **but relayed: Q-G** (a limit change no D names, and it changes the outcome) |
| W5 | PR-4: the forced-voltage level restated from the supply-pin rating: +0.20 V and −0.14 V at 35 and 33 mA (with a *(check)* on reconciling the earlier reference points) | 91 | PR-4 | D-V2-12 (spec lead under the owner's delegation) | decided | both | PR-4 (A:238) ±1.8 V | live; PR-4 superseded in part by D-V2-12 |
| W6 | AW-7 held; centre about +0.75 V; filter shelf +2.44%, 76 Hz | 92 | AW-7 | D-V2-12, D-V2-15 | decided | both | AW-7 (A:192) "offset reference ... from the AFE's 3.3 V rail" against V2:87 and D-V2-12 "from the REF3030E" | live; AW-7's 3.3 V clause superseded by D-V2-12 |
| W7 | AW-3: bandwidth at least SM-3's 8 MHz; slew about 11-12 V/µs at gain 1.8-1.9 | 93 | AW-3 | V2-9 (7a7575d9) | **conflicts with a later decision** | both | **D31** (owner, 2026-12-13): at least 7 MHz | superseded by D31 (D31's added field `supersedes: D3 for AW-3; V2:93's 8 MHz`, plan 2.3); the slew figure → reason |
| W8 | AW-1 note: reach beyond the guaranteed range, typical, not guaranteed | 95 | — | — | not a requirement (it says so) | both | none | reason or design document |

## 4. Section 3.3 and 3.4: calibration (V2:97-124)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| K1 | PA-3: the AWG covers about 37% / 30% of the span; both ends extrapolated; the fit's own share of SC-7 is exceeded and VT-23 measures it; at least 256 points per channel | 104 | PA-3, SC-7 | D-V2-17 ("what the range costs", owner) | decided | both | PA-3 (A:211) "23%", "256 on ±1.25 V and 1024 on ±5 V" | live; PA-3's coverage and points clauses superseded by D-V2-17 |
| K2 | PA-4: no switch and no direct sense input; ratio by a jumper at every calibration, one manual action with the tee; tap in range in every wire state by hardware alone; permanent default; second position; wrong positions survived passively | 105 | PA-4 | D-V2-5 (owner), D25 (applies it to version 1) | decided | both | none (A's PA-4 already defers to it, D25) | live |
| K3 | D40 free | 106 | — | V2-7 | decided | both | none | record |
| K4 | sense divider Basic 1%; ratio measured; k and bottom end keep −1.68 to +2.23 V in range | 107 | PA-4 | V2-3, D-V2-5 | decided | both | PA-4/D11-era "two 100k 0.1%" | live |
| K5 | PA-9: kept, Basic 1%, six taps, **two measured**; checks, not anchors; minimum two measured taps plus ground | 108 | PA-9, D11 | D-V2-13, D-V2-14 (spec lead, delegation, later than D15) | decided | both | PA-9 (A:217) "up to 8 taps ... never fewer than 4", "249 Ω 0.1%"; D11; **D15 (A:371) "its three measured ladder taps"** (X17) | live; PA-9 superseded by D-V2-13; D11 and D15's tap count superseded in part by D-V2-14 |
| K6 | PA-3: one converter, no external multiplexer | 109 | PA-3 | V2-8 | decided | both | none | live |
| K7 | the four-input allocation AIN0 ref, AIN1 tap, AIN2 sense tap, AIN3 divider bottom (AIN2−AIN3 differential) | 113-124 | PA-3, PA-4, PA-9 | D-V2-14 | decided | both *(check: the allocation was not read from either board's netlist)* | D15's "(the reference, the AWG-sense tap, two ladder taps)" | live; D15's allocation superseded in part by D-V2-14 |

## 5. Section 4: what the 1% passives move (V2:126-136)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| P1 | DF-3: the 0.1% / 25 ppm/K resistor clause goes | 130 | DF-3 | V2-3, D15 | decided | both | DF-3 (A:178) | live; the clause withdrawn |
| P2 | DF-3 **after** calibration "stays at 44 dB" | 130 | DF-3 | a restatement of A's figure as it stood on 2026-11-11 (`da382349`, owner); D-V2-2's recommendation repeats it | **conflicts with D19** (42 dB, owner, 2026-11-12, `d4fc6daa`), which came 11 hours later | both | DF-3 (A:178) carries both 42 (relaxed, D19) and 44 (2026-11-11); D19 (A:375) | **owner: Q-A** |
| P3 | DF-3 **before** calibration and the hardware differential mode (SM-6) relaxed to the design's worst case | 130 | DF-3, SM-6 | **D-V2-2** | **open** (recommendation only) | both | D19 set version 1's figure: 25 dB at DC, 18 dB at 10 kHz | `pending D-V2-2`, D19's figures live; Q-B |
| P4 | EN-1's uncalibrated drift relaxed to the design's worst case | 131 | EN-1 | **D-V2-3** | **open** | both | D19 set 0.34% over 20 K; V2:132 reads 0.307% on the D-V2-17 values, inside it | `pending D-V2-3`, D19's 0.34% live; Q-C(a) |
| P5 | SC-7 held at ±0.5%: if the worst case exceeds it, the 10 K recalibration threshold is lowered rather than SC-7 widened | 132 | SC-7, EN-1, VT-12 | **D-V2-3** | **open** | both: not triggered at 10 K (0.453% tracking, 0.324% RSS, derived, V2:132) | D19 kept 10 K and relaxed DF-3 instead, the opposite lever; D-V2-13 also kept 10 K | `pending D-V2-3`, SC-7 ±0.5% and 10 K live; Q-C(b) |
| P6 | SC-7: the tee fit's own share exceeded (0.120% against 0.1%); the whole stack holds (0.453% linear, 0.324% RSS) | 132 | SC-7 | D-V2-17 ("what the range costs", owner) | decided | both | SC-7's 0.1% fit share (A:164); PA-3's and VT-18's "a third of SC-7's fit share" warm-up criteria still reference it | live; the stack figures → reason |
| P7 | AW-4: a Basic value or combination within 1% of 50 Ω, rated for the short; a single 51 Ω part only with the owner's acceptance | 133 | AW-4 | V2-3 (decided); the 51 Ω option **D-V2-4** (open, "decide only if the design finds no combination") | decided / **open but not triggered** | both meet it with 2 × 100 Ω 1% in parallel (R301 ∥ R302, C17901 1206), so neither needs 51 Ω *(check: C17901's Basic status and short-circuit power rating not read)* | none on the termination (A's AW-4 already asks 50 Ω ±1%); its "about 26 mA" short figure is superseded by D-V2-7 (W3) | live (combination); the 51 Ω option `pending D-V2-4`; Q-E |
| P8 | MC-12: no passive excepted; precision ICs remain exceptions | 134 | MC-12 | V2-3, D15 | decided | both | MC-12 (A:264) | live; superseded in part |
| P9 | MC-12's package rule replaced by V2-2 | 135 | MC-12 | V2-2, D16 | decided | both | MC-12 (A:264) | live (as R2) |
| P10 | MC-10 and MC-11 hold in normal use; calibration wires allowed and removed afterwards | 136 | MC-10, MC-11 | V2-5 | decided | both | as R5 | live (as R5) |

## 6. Section 5: layout (V2:138-154)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| L1 | LR-1 to LR-10 and VT-19 hold unchanged | 140-141 | LR-1..10 | — | decided (no change) | both, under D33 and D37 as they now read | none; the range spans LR-12 (X12) | record (a pointer) |
| L2 | the shared negative rail gives LR-6 scope branches on that rail; VT-20 measures the coupling | 141-143 | LR-6 | V2-1 | decided | both; AFE-3a's negative-rail branch values per OR:5 (three 22 Ω) | LR-6 (A:281) names the first round's values (1 Ω, 22 Ω ∥ 22 Ω) as an example only | live |
| L3 | LR-11 silk: designators, pin-1, labels, block names, identity block, nothing else, no QR code; D30's "beside its part" at **0.25 mm or in a key**, keys gathered in a legend; BNC labels at one offset; documentation package; no flow arrows | 145-151 | LR-11 | D30 as it stood on 2026-11-14 | **superseded in part by a later decision** | both | **D30(1c)** (A:386, owner, 2026-11-17: no keys, 0.15 mm both ways) and the owner's **consolidation Q7** (OR:6: "D30(1c)'s two-way 0.15 mm governs designator placement"). LR-11 (A:286) carries the same stale 0.25 mm and key text | superseded in part by D30(1c) and D37 (the key and 0.25 mm clauses); the rest live |
| L4 | the identity block: `NAME` COPPIA, `MODEL` AFE-2, `REV` A, sizes, S/N box, JLC marker | 152-154 | LR-11, D29 | D29, D-V2-18 | decided | **board-specific**: AFE-3a and AFE-3b carry their own model names (the AFE-3a package is `COPPIA-AFE-3a-REVA-*`) | none | record (AFE-2); the general rule is D29 / D-V2-18 |

## 7. Section 6: tests (V2:156-166)

| # | amendment | V2: | target | rests on | state | AFE-3a / AFE-3b | conflicts | proposed status |
|---|---|---|---|---|---|---|---|---|
| T1 | VT-20: coupling through the shared negative rail | 160 | new VT-20 | V2-1 | decided | both | id reused (LEDGER: X8, X13) | live |
| T2 | VT-21: the jumper ratio against an external meter, three refits | 161 | new VT-21 | D-V2-5 | decided | both | none | live |
| T3 | VT-22: every calibration jumper state survived and detected | 162 | new VT-22 | V2-5, D-V2-5 | decided | both | none | live |
| T4 | VT-6 plus the indefinite short with package temperature | 163 | VT-6 | D-V2-7 | decided | both | none | live (VT-6 amended) |
| T5 | VT-12 also sets the recalibration threshold | 164 | VT-12 | **D-V2-3** | **open** | both | none | measurement live; the threshold-setting clause `pending D-V2-3` |
| T6 | VT-10 addition: the 1.52 LSB AWG-into-scope coupling and the REF3030E output impedance read from the board | 165 | VT-10 | D-V2-15, D-V2-17 | decided | both | none | live |
| T7 | VT-23 addition: the last 0.3 V below the TPH2502's V+ − 0.1 V limit, at +3.3 V_A and 0.1 V lower | 166 | VT-23 | D-V2-17 | decided | both | none | live |

## 8. Section 7: the D-V2 rows themselves

| D-V2 | state | proposed log status | note |
|---|---|---|---|
| 1 | open | open | cost target; MC-12's accepted figures live (Q-F) |
| 2 | open | open, or decided by D19 if the owner says so (Q-B) | |
| 3 | open | open (Q-C) | |
| 4 | open, condition not triggered on either board | open, "not needed" (Q-E) | |
| 5 | decided (owner) | decided | |
| 6 | conditional, no decision recorded | decided by D15 if the owner confirms (Q-D) | see Q-D for the evidence |
| 7-18 | decided | decided | 12-16 by the spec lead under the owner's delegation; 7-11, 17, 18 by the owner (as V2's own text says) |

## 9. Lines the author proposes to close, for the reviewers to mark

Each rests on a written owner ruling, or neither answer changes the outcome.
They go in the note to the owner one line each, so the owner can overrule them.

- **C1, AW-3 8 MHz (W7).** Closed, because D31 (A:387, owner, 2026-12-13: "at least 7 MHz, not 8") is later and names AW-3.
- **C2, LR-11 0.25 mm and keys (L3; also A:286).** Closed, because D30(1c) (A:386) and the owner's consolidation Q7 (OR:6) set 0.15 mm both ways and no keys.
- **C3, AW-2 1 mV against 1.5 mV (W2).** Closed, because neither answer changes the outcome: 0.961 mV per code is derived for the final values (V2:88) and meets both *(check: derived)*; V2 is the base (OR Q2a/b).
- **C4, SC-8 3% against 5.5% (S5).** Closed, because D19 (A:375, owner) set 5.5%, the relaxation V2:73 itself provided for.
- **C5, DF-2 ±3.4 / ±6.9 V (S6).** Closed, because D-V2-17 (V2:188, owner) returned the scope to version 1's divider, for which A's DF-2 figures were set *(check: no recomputation on record)*.
- **C6, PW-3 and PR-4 (W3, W5).** Closed, because D-V2-7 (owner) and D-V2-12 (spec lead under the owner's delegation) name them.
- **C7, AW-7's offset reference (W6), PW-1's centring clause (S1), MC-12's package and mid-rail clauses (R1, R2), D15's tap count and allocation (K5, K7).** Closed, because D-V2-10, D-V2-12 (owner / delegation), D16 (owner) and D-V2-14 (delegation, later than D15) name them. These are stale clauses in A, not limits being moved.
- **C8, PA-3's coverage and fit share (K1, P6).** Closed, because D-V2-17 (owner) records "what the range costs": the fit share exceeded, the whole SC-7 stack holding.

## 10. YES/NO LIST for the owner, before step 3

Directional questions first. Each: the limit, both values, the source rows,
the recommendation first, and the marking. The markings are the author's
proposal; each reviewer marks them in step 1b's review. Where a limit fails,
the trace that CLAUDE.md requires is given.

**Q-A. DF-3 after calibration: 42 dB or 44 dB?** *Changes the outcome.*
- **Recommendation: yes to 42 dB.** D19's 42 dB binds both boards, and
  V2:130's "stays at 44 dB" is marked superseded by D19.
- **42 dB**: D19 (A:375) and DF-3's lead (A:178). The owner, 2026-11-12,
  commit `d4fc6daa`, whose body reads: "DF-3 after calibration reaches 43.6 dB
  at 10 K since calibration rather than 44; the owner kept the 10 K
  recalibration rule and set 42 dB, so calibration stays rare". That is the
  author's record of the ruling; the owner's own words are not recorded.
- **44 dB**: DF-3's body (A:178, "at least 44 dB at DC (2026-11-11)"). Set by
  the owner on 2026-11-11 in `da382349`, "approved by the owner from the design
  session's ranked list ... DF-3 after calibration is 44 dB with no trimmer".
  V2:130 (written 2026-11-11 22:15, before D19) restates it as "stays at
  44 dB", and so does D-V2-2's recommendation (V2:173).
- **Trace (the failing-limit rule).** 44 dB fails: 43.6 dB is the version 1
  1% design at 10 K (`d4fc6daa`). Both figures are after-calibration floors set
  for calibration cadence and part count: 44 removed a trimmer, and 42 kept the
  10 K rule. Neither record names a use that needs either figure, so both are
  margins, not needs *(check)*. No AFE-3a or AFE-3b CMRR figure was found on
  record *(check)*.
- **Why it changes the outcome.** At 44 dB the 1% design fails unless the
  recalibration threshold tightens to about 5 K (D19's own text); at 42 dB it passes.

**Q-G. AW-8 through a Due reset or boot: ±2.1 V or "within the AFE's rails, about −2.02 to +3.41 V"?** *Changes the outcome.*
- **Recommendation: yes to V2's "within the AFE's rails"**, documented as V2:90
  says, for both boards.
- **±2.1 V**: AW-8 (A:193), 2026-11-11.
- **Within the rails, about −2.02 to +3.41 V**: V2:90, since `82096d0b`. No D
  or D-V2 row names it; it reaches the boards only because V2 is their base
  (OR Q2a/b).
- **Trace.** The ±2.1 V was set by what version 1's AWG did with DAC0 at
  either rail (A:193: "about −1.5 and +2.0 V in the design's simulation"). It
  is a property of a circuit both boards no longer use, so it is a derived
  bound, not a need *(check)*.
- **Why it changes the outcome.** A V2 AWG on a +3.3 V rail can reach about
  +3.4 V in reset, outside ±2.1 V *(check: no AFE-3 simulation of AW-8 read)*.
  Relayed because no written ruling names AW-8.

**Q-C(b). SC-7 against the recalibration threshold (D-V2-3, second half):** when the worst case exceeds ±0.5%, is the 10 K threshold lowered (set by VT-12) rather than SC-7 widened? *Confirmation only today; relayed because it is a limit (the 10 K of EN-1).*
- **Recommendation: yes.** SC-7 is the instrument's stated DC accuracy, and
  the threshold is what moves.
- **Values**: SC-7 ±0.5% ±5 mV with 10 K (A:164, A:247), against a lower
  threshold set by VT-12 (V2:132, V2:164, V2:174).
- **Not triggered**: at 10 K the stack is 0.453% linear on the tracking basis
  and 0.324% RSS (V2:132, derived).
- **For the owner's eye**: D19 took the opposite lever for DF-3, keeping 10 K
  and relaxing the limit. A "no" here means SC-7 is widened instead if VT-12
  finds it exceeded.

**Q-D. D-V2-6 against D15: is the ADS1115 decided?** *Confirmation only (a close candidate).*
- **Recommendation: yes.** D15 (A:371, owner, 2026-11-12, `916e8bf1`: "the
  owner took both") decided the ADS1115 for version 1. D-V2-6 is marked decided
  by D15, for both boards.
- **D-V2-6's condition (V2:177)**: "the design shows SC-7's fit share from the
  ADS1115's datasheet linearity and noise, and JLC stock is adequate".
- **The evidence on record, which is partial.**
  - `v2/sim/powercal/design.md:238`: SC-7's fit share holds with the tee fit
    alone, 0.067%, on the values of that day.
  - `v2/sim/powercal/report.md`: the PA-9/ads and PA-4/ratio rows pass, and the
    PA-4/ratio-ind row fails when the input impedances spread independently
    (D-V2-14 takes the tracking case).
  - `v2/parts.md:212, 400`: C37593, 17,442 in stock on 2026-11-12.
  - The ADS1115's INL at ±4.096 V and its input-to-input gain match are not
    specified *(check)*.
  - After D-V2-17 the fit share itself is exceeded (0.120%, V2:132). The
    excess comes from the range's extrapolation, not from the ADS1115.
- **Why confirmation only.** Both boards carry it (U502), and a "no" would
  reverse D15 rather than settle D-V2-6.

**Q-B. D-V2-2: does D19 decide it?** DF-3 before calibration, and the hardware differential mode, at the 1% worst case. *Confirmation only.*
- **Recommendation: yes.** D19's 25 dB at DC and 18 dB at 10 kHz (A:375,
  A:178) decide D-V2-2 for both boards, and DF-3 and SM-6 go `live`, not
  `pending`.
- **Why confirmation only.** The live value is D19's either way (plan 2.3).

**Q-C(a). D-V2-3, first half: does D19 decide EN-1's uncalibrated drift?** *Confirmation only.*
- **Recommendation: yes.** 0.34% over 20 K (A:247, A:375). V2's own figure on
  the D-V2-17 values is 0.307%, inside it (V2:132).

**Q-E. D-V2-4, AW-4 at 51 Ω.** *Confirmation only.*
- **Recommendation: yes, leave it open as "not needed".** AW-4 at 50 Ω ±1%
  from a Basic combination stays live, because both boards meet it with
  2 × 100 Ω 1% in parallel.

**Q-F. D-V2-1, the cost target.** *Confirmation only: keeping a limit unchanged.*
- **Recommendation: yes, leave it pending.** MC-12's accepted $37.0 to $37.4
  per board at 20 and $31.5 to $31.7 at 100 (A:264) stay live until the owner
  sets D-V2-1 from AFE-3's priced BOM.

**Count: 8 questions.** Two change the outcome (Q-A, Q-G). Six are
confirmation only. Q-C(b) is relayed anyway because it is a limit, and Q-B,
Q-C(a), Q-D, Q-E and Q-F may be closed under the CLAUDE.md rule if every
reviewer marks them confirmation only.
