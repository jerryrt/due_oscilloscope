> Historical record. Decision status is superseded by D39 in docs/afe-decisions.md.
# Step 1: trial fit of the row cap and the file cap, on HEAD 6db52bbe

The caps under trial (plan 2.2, owner's Q5): a requirement row is at most
**400 characters and 3 sentences**, with reviewed `cap-exception`s; `afe.md` is
at most **60 KB**. No row is rewritten here. For each row over the cap this
says whether it fits once the text the plan already sends elsewhere has gone,
or needs a split (umbrella, Q7) or a reviewed exception, and what that would
look like.

Measured with `work/rows.py` (method in INVENTORY.md): characters are the raw
requirement cell, markdown included; sentences by a heuristic in which a bold
lead-in ending in "." counts. Both are approximations a reviewer should rerun
on the drafted rows. D rows and D-V2 rows are not requirement rows: they move
to the log, which has no cap, and are not listed.

## 1. Summary

| | count |
|---|---|
| A requirement rows | 98 |
| over 400 characters | 47 |
| over 3 sentences | 34 |
| over either (the rows below) | **48** (SC-5 is over on sentences alone) |
| over 460 bytes (the plan's measure) | 40 |
| V2 amendment and rule rows over either, which fold into A rows | 19 |
| rows proposed to fit without a split or exception (class T) | 18 of 48 |
| rows proposed for a split (class S) | 28 of 48 |
| rows proposed for a reviewed cap-exception (class E) | **1: PW-6** (owner's Q6) |
| rows marked for withdrawal, so the cap does not apply (class W) | SC-11 (D18) |

Classes:
- **T**: fits once the material the plan already moves has gone: dates and
  owner names (L4) to the log; derivations and comparison figures to the
  deciding entry's reason; clauses D18 withdrew (the ±1.25 V range); process
  to P. The judgment is the author's; it is confirmed only when the row is
  drafted.
- **S n**: split into an umbrella that keeps the id plus n−1 new rows numbered
  from the next unused id (LEDGER-DRAFT.txt). The umbrella's own sentence
  carries the obligation x1 or gate-3 reads (see section 4).
- **E**: reviewed `cap-exception`, naming the checks it lifts and its end condition.
- **W**: the row becomes `withdrawn (D18)`; its text goes to the log.

## 2. A's rows over the cap

| id | A: | chars | sent. | class | what it would look like |
|---|---|---|---|---|---|
| SM-3 | 130 | 992 | 7 | S2 | SM-3: one wide unfiltered path for both modes, bandwidth at least 8 MHz read at the ADC pin, a floor and not a target, nothing above 10 MHz. SM-9: real-time capture aliases above Nyquist, the host cannot detect it, and the documentation and the display say so. Out: the ±1.25 V 7 MHz clause (D18), "confirmed by simulation at G1" (P), the Due input-pole and folding reasoning (D20, D13 reasons) |
| SM-6 | 131 | 501 | 2 | T | the 0.95 µs skew explanation to a reason, or kept as one short clause |
| SM-7 | 132 | 437 | 3 | T | 37 over; the label and the rate-pair rule can be a link to ets-mode.md |
| SC-5 | 162 | 390 | 5 | T | over on sentences only (bold lead-ins and dates) |
| SC-6 | 163 | 1215 | 6 | S2 | SC-6: at most 0.2 mV rms at the ADC pin over the whole wide-path bandwidth on every range, stated as a density, shown by AN-5, VT-3, VT-16 and VT-15. SC-13: what is integrated is the noise reaching the sampling capacitor through the stage and the ADC input network at its worst-case switch resistance, with no 10 MHz cut-off (D17). Out: the 0.5/0.3/0.1 mV comparisons and "over-design" (reason) |
| SC-7 | 164 | 1187 | 6 | S3 | SC-7: ±0.5% of reading ±5 mV after calibration, mean of at least 1024 samples. SC-n: the stack is judged per D26 (linear within a cause, RSS across, worst-case sum reported). SC-n: the calibration fit's share is 0.1%, with V2's "exceeded, whole SC-7 holds" (D-V2-17) and the recalibration-threshold rule shown **pending D-V2-3** beneath. Out: the E-grade 0.29/0.31/0.39% figures (reason) |
| SC-8 | 165 | 498 | 3 | T | once D19's 5.5% replaces the 3% text (DISPOSITION-V2.md), about 300 |
| SC-9 | 166 | 842 | 4 | S2 | SC-9: at most 2 LSB at both rates, for DC, a step or a sine to 10 MHz, and for the AWG into a scope channel while DAC0 plays. SC-n: the two channels may share one dual; VT-10 confirms on the first boards, and a failure gives each channel its own (D16). Out: the 56% memory note, the −100/−94 dB figures (reason) |
| SC-11 | 168 | 1023 | 9 | W | `withdrawn (D18)` |
| DF-2 | 177 | 726 | 4 | S2 | DF-2: two difference ranges by PGA gain with their per-code limits, and every pin inside the common-mode window. DF-5: each input stays within its single-ended limit, which leaves little common mode at a large difference; the documentation states the limits. Out: the ±1.25 V clauses (D18) |
| DF-3 | 178 | 1149 | 7 | S3 | DF-3 umbrella: CMRR with both inputs from sources of at most 100 Ω matched within about 10 Ω, documented. DF-n before calibration: 25 dB at DC and 18 dB at 10 kHz (D19), **pending D-V2-2** beneath; the hardware differential mode is held to this figure. DF-n after calibration: **42 or 44 dB, the owner's question Q-A** (DISPOSITION-V2.md). Out: the 0.1%/25 ppm/K resistor clause (V2-3, D15), the design's dB figures, "no trimmer" (CA-1) |
| DF-4 | 179 | 609 | 3 | T | the ±1.25 V clause (D18) goes, about 250 left |
| AW-3 | 188 | 791 | 5 | S2 | as plan section 3: AW-3 umbrella plus AW-10, with the clause table showing the three non-requirements kept |
| AW-4 | 189 | 670 | 5 | T (S2 if over) | after V2 (a Basic value or combination within 1% of 50 Ω, rated for the short) and the short-current text moved to PW-3; if still over: AW-4 termination and loads, AW-n accuracy into 50 Ω |
| AW-6 | 191 | 718 | 6 | S2 | AW-6: at most 0.3 mV rms added, as a density over the stage's bandwidth, measured with DAC0 replaced by a quiet DC source. AW-n: total noise with DAC0 driving, and the DAC's own noise, are measured and reported, not guaranteed. Out: the loopback attenuation and 7% arithmetic (D22 reason) |
| AW-7 | 192 | 471 | 3 | T | the offset-reference clause changes to the REF3030E (D-V2-12) and shortens |
| AW-8 | 193 | 538 | 2 | T | replaced by V2's text (about 260 chars) |
| PA-3 | 211 | 3946 | 15 | S7 | PA-3 umbrella: one precision-ADC IC with its own multiplexer, no external multiplexer, on two edge-header pins (V2-8). Then: the BNC-tee calibration and where it is sensed; the number of points; the staircase sequenced on the device (D21, D23); the warm-up's two criteria and its 15-minute fallback, repeated after 10 K; calibration and playback never together; the Due does not read the taps while the precision ADC converts. Out: the 64/256/1024-point residuals and the timing arithmetic (D21, D23 reasons) |
| PA-4 | 212 | 1242 | 6 | S3 | replaced by V2's PA-4 (2,591 chars, D25): PA-4 the ratio is measured at every calibration by the jumper, one manual action with the tee cable; PA-n the by-hardware safety (permanent default, second position, wrong positions survived passively); PA-n the ratio equation and which nodes are read |
| PA-7 | 215 | 660 | 4 | S2 | PA-7: the reference is routed to the AREF pin through an unfitted series 0 Ω, unused by the Due. PA-n: the series part is fitted only after the JR1/BR1 rework has been checked by continuity. The rework explanation goes to D6's reason |
| PA-8 | 216 | 1202 | 5 | S2 | PA-8: the top tap is the reference on a spare ADC pin, unbuffered, and the host reads it to track AREF. PA-n: how a DC measurement reads it (before and after, about 64 samples, interpolated) and that a stream tracks AREF only with the tap as a third channel. Out: why slipping the tap into a running capture is impossible (reason) |
| PA-9 | 217 | 1724 | 8 | S3 | replaced by V2's PA-9 (1,642 chars, D-V2-13): PA-9 the ladder (six taps, Basic 1%, tap impedance under the leakage limit, no switch); PA-n two measured taps, checks not anchors; PA-n the unmeasured taps' roles and re-reading at every calibration |
| PR-4 | 238 | 1156 | 6 | S2 | after V2's restatement (D-V2-12): PR-4 keeps the termination and survives a forced voltage up to the supply-pin-rating level, stated in the documentation. PR-n: beyond it damage stays on the shield, the Due is not damaged, the back-feed meets PR-3, current limiting relies on a datasheet allowance or a clamp, and the fault stays within PW-1's 450 mA |
| PW-1 | 239 | 884 | 5 | S2 | PW-1: power only from the 5V pin; the AFE makes its own rails and never loads the 3.3 V pin, which it may sense at microamps. PW-n: AFE at most 100 mA, Due and AFE at most 450 mA, design target 400 mA. Out: the polyfuse and D7 arithmetic (D7 reason) |
| PW-2 | 240 | 694 | 4 | S2 | PW-2 keeps "any negative or extra rail is made on the AFE" (x1's anchor "where a rail is made"), ripple at most 20 mV, residue counted against SC-6 and AW-6. PW-n: the switching frequency is chosen, stated and placed or fixed; residue shown by AN-5 |
| PW-3 | 241 | 426 | 1 | T | replaced by V2's text (D-V2-7), whose derived currents go to the reason |
| PW-6 | 244 | 1461 | 9 | **E** | `exception: PW-6 L2,L4 until Q6` (plan 4). Verbatim until the owner rules on 4.40 to 4.50 V; plan section 3 lists the eight clauses the later short text keeps |
| CA-1 | 246 | 410 | 3 | T | date removed |
| EN-1 | 247 | 413 | 3 | T | D19's 0.34% replaces the 0.2% clause; **pending D-V2-3** shown beneath |
| MC-1 | 254 | 2139 | 14 | S4 | MC-1: a shield on stacking headers carrying every pin, positions from V03, edge headers only, SPI0 not connected. MC-n outline: at most 100 × 53.34 mm plus one overhang band on each long edge, 100 × 62.34 mm, in the 100 × 100 mm tier. MC-n band content: top silk only, nothing else; the bottom plane fills the bands. MC-n mechanics: not over the USB end, about 15 mm overhang for the BNCs, no mounting hole and no standoff, resting on the sockets. Out: the CANRX band-depth derivation (`v2_layout.py`), the routing consequence (a design note). **x1 binds MC-1 and reads "MC-1's standoff requirement" (X6)**; the umbrella must still say "no standoff" |
| MC-6 | 258 | 440 | 4 | T | date removed |
| MC-8 | 260 | 423 | 2 | T | date and parenthetical removed |
| MC-12 | 264 | 3268 | 14 | S7 | MC-12 umbrella (plan 2.4): part-type count decides the build; a requirement forcing a type may be relaxed, listed with its saving, and the owner decides. Then: Extended types prefer placements, a new Basic type beats a combination (D27); board area is not a constraint; the assembly service's stock, one side, at least 0603, no BGA, few part numbers, with V2-3's "no passive excepted"; hand-fitted parts and their pricing; the cost target with the accepted figures (**pending D-V2-1** beneath); batch sizes, reuse, V2-2's package rule, Phase 3 on every board. **x1 binds MC-12** |
| LR-1 | 276 | 1374 | 9 | S4-5 | per CP's split mapping (LR-15 on): two layers and one unbroken plane, never a third layer; the hop rule (10 mm, 1.0 mm merge, 0.5 mm neck, not under LR-3 copper or an inverting node, VT-19 the judge); no bridge parts (D33); stitching; the hop table. **x1 binds LR-1** |
| LR-2 | 277 | 830 | 6 | S2 | one-way line per channel with the long run on the output side; zones (channels side by side and guarded, rail generator at the far end, quiet reference zone). **x1 binds LR-2** |
| LR-3 | 278 | 1030 | 5 | S2 | smallest copper on the high-impedance side, extracted into the simulation; the two channels' high-impedance sides kept apart and guarded under the SC-9 capacitance limit |
| LR-4 | 279 | 1157 | 7 | S3 | inverting node shortest, plane whole, pour 0.5 mm back; supply-pin decoupling (the natural home for the issued, row-less **LR-12**, a reviewer question); the output path's capacitance budget and the ADC path over solid plane. **x1 binds LR-4** |
| LR-5 | 280 | 499 | 4 | T | "as `sim/powercal` models it" and the datasheet range go to a reason |
| LR-6 | 281 | 635 | 5 | T (S2 if over) | the first round's filter values are a board fact (LR3a/LR3b or a reason); if still over: star supply copper, and returns through the plane only |
| LR-7 | 282 | 540 | 5 | S2 | DAC0 route short and over plane; the BNC shell tied by vias and the output trace's length stated |
| LR-8 | 283 | 539 | 4 | S2 | Kelvin routing of the reference; the ladder and divider parts grouped and oriented together |
| LR-9 | 284 | 612 | 4 | S2 | digital lines at the edge, never across an analog zone; the static-control-line exception. D37's strict reading for SCL and SDA lands in the umbrella or the board rules. **x1 binds LR-9** |
| LR-10 | 285 | 679 | 2 | S2 | board-house rules with margin and a clean DRC; the five-width set and necking (D33). **x1 binds LR-10** |
| LR-11 | 286 | 2283 | 10 | S6 | blocks and outlines; designators numbered by block; designators per D30(1c) at 0.15 mm both ways (D37 Q7; the 0.25 mm and key text in the current row is superseded, X17); test points; the bands carry the Due's pin names; what the silk carries; connectors read alike. **x1 binds LR-11** |
| LR-13 | 287 | 984 | 5 | S2 | the geometry rules; the named-exception mechanism and "spends no electrical margin". **x1 binds LR-13** |
| LR-14 | 288 | 633 | 3 | T (S2 if over) | dates out; if still over: top pour, bottom plane. **x1 binds LR-14** |
| VT-8 | 313 | 415 | 1 | T | the charge-pump rationale to a reason |
| VT-19 | 323 | 440 | 1 | T | 40 over; "LR-1 to LR-11" becomes an explicit list (X12) |

## 3. V2 rows over the cap, which fold into A (step 6)

| V2 row | V2: | chars | sent. | where it lands | class there |
|---|---|---|---|---|---|
| V2-1 | 51 | 971 | 7 | a power row (PW-8) or folded into PW-2/SC-9 | S2: one negative rail shared; PR-2 at A0, A1, DAC in every state with a stage at the negative rail; coupling counts against SC-9 and AW-6 |
| V2-2 | 52 | 1088 | 9 | MC-12's package part | S2: dual packages only, at most two op-amp types; supply across an op-amp inside its recommended rating at both rails' worst case |
| V2-3 | 53 | 861 | 6 | MC-12's passive part | S2: every passive Basic, no Extended passive; the listing with LCSC number and Basic status read from the board house's page, dated |
| V2-5 | 55 | 1141 | 7 | MC-10/MC-11 calibration-wire clause | S2: calibration-only connections by jumper, nodes labelled; the host verifies every jumper by measurement and nothing in normal use depends on one |
| V2-8 | 56 | 1430 | 9 | PA-1/PA-2 | S2: the precision ADC reads DC only, ratiometric to the REF3030E, 15 bits single-ended budget; supply and input range. The ADS1115/SGM58031 candidate text is a decision reason (D-V2-6/D15) |
| V2-9 | 57 | 886 | 7 | none: it restates D13 | T: becomes a pointer; SC-9 and AW-3 already carry the 10 MHz cap |
| SC-2 | 70 | 954 | 5 | SC-2 | T: "held as afe.md states it"; the margins are design figures (reason or design doc); the TPH2502 common-mode note lands in VT-23 |
| PR-1 | 76 | 516 | 3 | PR-1 | T: held; the clamp-current figures are design figures |
| SC-3 | 77 | 536 | 3 | SC-3 | T: 1 MΩ within 1% with the spread on top (D-V2-9); 22.0 pF and ±7.2% are design figures |
| offset centre | 78 | 481 | 2 | a new SC row | T: centre set from the REF3030E through the input resistors (D-V2-10); sink rating and SC-7 conditions |
| SC-9 | 79 | 640 | 3 | SC-9 | T: 1.28/1.52 LSB are design figures; VT-10 decides |
| AW-1 | 87 | 1341 | 5 | AW-1 | S2: AW-1 ±1.5 V into high impedance and ±0.75 V into 50 Ω, guaranteed over AW-7's tolerances and AREF 3.20 to 3.30 V; AW-n the top end is set by the indefinite short and is a per-board figure measured and reported at calibration (D-V2-7, D-V2-12) |
| PW-3 | 89 | 436 | 3 | PW-3 | T |
| PR-4 | 91 | 490 | 2 | PR-4 | see PR-4 above |
| AW-3 | 93 | 428 | 2 | none | superseded by D31 (DISPOSITION-V2.md) |
| PA-4 | 105 | 2591 | 11 | PA-4 | S3, above |
| PA-9, D11 | 108 | 1642 | 10 | PA-9 | S3, above |
| SC-7 | 132 | 818 | 4 | SC-7 | see SC-7 above |
| VT-23 (addition) | 166 | 566 | 2 | VT-23 | T (test cell): the TPH2502 datasheet citation to a reason |

## 4. What a split must keep

- **x1's 21 bindings** (sdr-requirements.md:20) name 14 rows that this trial
  splits or trims: MC-1, MC-6, MC-12, PW-1, PW-2, PW-6, LR-1, LR-2, LR-4,
  LR-9, LR-10, LR-11, LR-13, LR-14. Under Q7 each keeps its id as an umbrella
  that covers every part, and x1's two text anchors must survive: PW-2 keeps
  "where a rail is made" in substance, and MC-1 keeps a standoff statement (X6).
- **Gate-3 excerpts** print the first sentence of an LR row, cut at 230
  characters (`engine.py:811-818`). The plan's per-board map prints each
  part's first sentence, so the umbrella sentence is never the only excerpt.
  The frozen AFE-1/AFE-2 packages read the snapshot and are unaffected.
- **The clause table** (plan section 3) applies to every S row, in particular to the
  non-requirements: SM-3's "not a target", AW-3's three, AW-6's "not
  guaranteed", SC-5's "not an anti-alias filter".

## 5. The 60 KB file cap

What `afe.md` would hold after migration: sections 1-3 and 5-15 prose, the
requirement rows, LR redirects (option A), V2 folded. Section 4 goes to
hardware.md and section 16 to the log.

| part | bytes at HEAD | basis |
|---|---|---|
| prose outside sections 4 and 16 | 6,582 | measured |
| other table lines (ID table, PAM table, headers) | 2,113 | measured |
| non-LR requirement rows (85) | 44,998 | measured |
| LR rows (13) | 11,972 | measured |
| section 4 (to hardware.md) | 7,232 | measured |
| section 16 (to the log) | 26,123 | measured |

Three scenarios for the rows, all with the two measured prose parts (8.7 KB)
added. Option A moves the LR rows out and leaves 13 redirects (about 0.9 KB):

| scenario | non-LR rows | afe.md, option A | afe.md, option B (LR kept) |
|---|---|---|---|
| **low**, the plan's: every row cut to 460 bytes, no new rows | 26.2 KB | 35.8 KB + V2 | 40.9 KB + V2 |
| **mid**: every over-cap row split into ⌈chars/400⌉ parts, nothing removed, +25 bytes a row for the new source and status cells | 50.1 KB | 59.7 KB + V2 | 72.3 KB + V2 |
| **high**: split by the larger of ⌈chars/400⌉ and ⌈sentences/3⌉, each part a full 460 bytes | 59.6 KB | 69.2 KB + V2 | 84.9 KB + V2 |

V2's contribution, by the same arithmetic: its seven section-2 rule rows are
6,605 characters (about 20 parts in "mid", 9.2 KB at most), VT-20..22 about
1 KB, and the replacements in sections 3-4 add about 3 KB net over the A text
they replace (PA-4 +1.3 KB, AW-1 +1.0 KB, SC-3 +0.3 KB, SC-2 +0.65 KB; PR-4,
SC-7, SC-9 and PA-9 shrink), **before** their derivations leave. So V2 adds
roughly 5 to 13 KB *(check)*.

**Reading.** Under option A the cap fits in the low scenario (about 41 to
49 KB, matching the plan's 40-50 KB) and is at the edge or over in the mid
one (about 65 to 73 KB). The difference between them is exactly the text the
plan sends to the log and to reasons: the cap fits only if roughly a third of
the over-cap rows' text is history, derivation or withdrawn clauses. The dated
parentheticals alone are 2.5 KB, so most of that third must be derivation
sentences, which is the author's judgment in class T and has not been
measured. Under option B it fits only in the low scenario
(about 46 to 54 KB) and fails in the other two by about 17 KB or more, so option B
leaves less room for error. **Recommendation:** keep the
plan's rule that the 60 KB cap is enforced only after the drafted rows pass
this trial again (plan 2.2), and repeat it per section group in step 6, so a
group that will not fit is seen before the next one starts.

## 6. A gap the trial exposes for step 3

L4 takes dates and owner names out of requirement rows, and the plan's log
receives the who and when. **36 rows carry a dated ruling with no D id within
reach of the date** (heuristic: no `Dn` or `D-V2-n` within 60 characters):
SC-3, SC-5, SC-6, SC-7, SC-8, SC-9, DF-2, DF-3 (5 such dates), DF-4, AW-3,
AW-4, AW-7, AW-8, PA-2, PA-3, PA-4, PA-8, PA-9, PR-1, PR-4, PW-1, PW-2,
PW-3, PW-6, PW-7, CA-1, MC-1 (4), MC-6, MC-8, MC-12 (9), LR-3, LR-11, LR-13,
LR-14, VT-15, and SM-3 shares one. Many come from owner-approved commits such
as `da382349` (2026-11-11, "approved by the owner from the design session's
ranked list"). Plan 2.6 adds only D34-D39. Unless step 3 gives these rulings
log entries (`owner's words: not recorded`, source the commit), the who and when
is lost when the date leaves the row. This is a reviewer question for the plan,
not an owner question.
