# AFE decision log

Append only. Record a change in a new entry with its own ID and a
`supersedes` reference. Keep the earlier entry and its fields intact.
Read later entries for subsequent changes. The requirements carry the
current rules. This log preserves the questions, evidence and authority
behind them.

Each entry starts with its ID and the source row or a new decision.
The original rows retain their source text, recommendations and
dates. Their status below reflects the review through 2026-12-14.
D29 has three source cells. Pin names and component labels in the text
are local to their boards.

| Field | Meaning |
|---|---|
| Date, by, kind | Date of the decision or first proposal, who decided it and in what capacity. Later confirmations are dated separately. |
| Status | Decided, superseded in whole or part, or open. A pending proposal leaves the existing limit in force. |
| Supersedes | Earlier entry or clause displaced. A dash means none recorded. |
| Owner's words | Exact replies where recorded. “not recorded” means that no direct quotation is available. |
| Why | Reason for the decision or proposal. |
| Need, floor, margin | Stated use or constraint, minimum performance, and allowance or headroom. “not stated” leaves a missing basis open. |
| Source, affects | Evidence and scope. Section numbers inside historical rows refer to their original files. |

A and V2 refer to the frozen copies of `docs/afe.md` and `docs/afe-v2.md`
at `2f89aa89` in `hardware/afe-proto/frozen/`. J refers to
`hardware/afe-proto/docs/j602-correction-plan.md` at `aab39bfc`.
OR refers to the coordinator's [owner record](afe-cleanup/records/OWNER-2026-12-14-ALLYES.md)
and CP to the [consolidation plan](afe-cleanup/records/RULES-CONSOLIDATION-PLAN.md). Line numbers follow each
abbreviation. The question and closure labels in D39 refer to
[the V2 disposition](afe-cleanup/DISPOSITION-V2.md), sections 9 and 10.
D37 records why the V2 decisions apply to both boards.

## Original AFE decisions

### D1

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D1 | Narrower input ranges beside ±5 V | **Superseded 2026-11-12 by D18: none.** Decided 2026-11-10: one, ±1.25 V, a level-shifting op-amp stage of as-built gain 1.10 to 1.16, selected by a Due pin through a solid-state switch, ±5 V at reset | SC-11, SC-4, the table in section 5 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | superseded by D18 |
| Supersedes | — |
| Owner's words | not recorded |
| Why | not stated |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:357 |

### D2

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D2 | Real-time corner and shape | **Decided 2026-11-10: no filter** (SC-5, SM-3). A single pole attenuates only about 6.6 dB at the one-channel Nyquist frequency, so it does not protect against aliasing; a proper filter would be a higher-order one in a later round | SC-5, SM-3 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | A single pole gave only about 6.6 dB attenuation at Nyquist. |
| Need | not stated; aliasing prevention was the purpose of the rejected reconstruction filter |
| Floor | not stated |
| Margin | not stated |
| Source | A:358 |

### D3

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D3 | Wide-path bandwidth target | **Decided: at least 8 MHz on ±5 V and 7 MHz on ±1.25 V (2026-11-11)**, so one op-amp model serves the scope and the AWG (MC-12), confirmed by simulation at G1, including that the divider meets it at SC-10's source impedance | SM-3, SC-6, VT-16 |

| Field | Value |
|---|---|
| Date | 2026-11-11 |
| By | owner |
| Kind | owner decision |
| Status | superseded in part by D18 and D31 |
| Supersedes | — |
| Owner's words | not recorded |
| Why | One amplifier model could serve both paths. |
| Need | Share an op-amp type |
| Floor | 8 MHz on ±5 V and originally 7 MHz on ±1.25 V |
| Margin | not stated |
| Source | A:359 |

### D4

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D4 | An unfiltered DAC0 test path | **Decided 2026-11-10: not needed**, since the AWG output has no filter (AW-3) | AW-3, VT-17, SM-8 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The AWG already exposed the unfiltered signal. |
| Need | Unfiltered DAC0 access |
| Floor | not stated |
| Margin | not stated |
| Source | A:360 |

### D5

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D5 | Phase 3's precision channel and its custom PCB | **Decided 2026-11-10: adopted**, on the same PCB as the other phases: 3a (reference, buffer, a bare test pad, AREF routing) and 3b (slow precision ADC). **Version 1 carries 3a and 3b.** The precision DAC was decided in on 2026-11-10 and out on 2026-11-11 for part-type count (MC-12): the AWG, measured by the precision ADC through the BNC tee, does its job (PA-3) | section 9, MC-3, PA-1 to PA-9 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The measured AWG could do the precision DAC's job and save a part type. |
| Need | Precision calibration |
| Floor | not stated |
| Margin | not stated |
| Source | A:361 |

### D6

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D6 | Drive AREF from the board's reference | **Decided 2026-11-10: measure only.** JR1 and BR1 stay untouched. The reference is routed to the AREF pin and unused by default (PA-7). Using it as ADVREF later is the owner's call, a rework of the Due described in [the Due reference network](../hardware/reference/arduino-due/v03/README.md); the owner judged soldering JR1 and BR1 too risky for now | PA-7, PW-5 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The owner judged reworking the Due too risky. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:362 |

### D7

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D7 | PW-1's current budget | **Decided 2026-11-10: a datasheet budget with headroom, not a measurement.** The Due is budgeted at 300 mA from 5 V: the SAM3X at 84 MHz draws 76.5 mA typical in active mode with peripheral clocks off (datasheet table 46-11, about 79 mA extrapolated to 90 MHz), the peripherals this project clocks add about 17 mA at 90 MHz (table 46-13: USB, ADC, DAC, TC0 to TC2, PIOA to PIOD, UART), the high-speed USB transceiver up to 60 mA while transmitting, and the rest of the board (the 16U2, LEDs, regulators) an allowance of 50 mA that no datasheet here gives: about 206 mA, with roughly 1.5x headroom. The Due's 3.3 V regulator is linear, so its 5 V current equals its 3.3 V current. The ADC's and DAC's analog currents were not found and sit inside the headroom. With the AFE's 100 mA the total is 400 mA, under PW-1's 450 mA. A meter reading may replace the estimate later | PW-1, section 4.3 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The analog currents were unknown and the board allowance lacked a datasheet basis. |
| Need | Budget Due and AFE current from 5 V |
| Floor | not stated |
| Margin | About 1.5× on the Due estimate and 400 mA total against 450 mA |
| Source | A:363 |

### D8

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D8 | Connector and probe arrangement (MC-8) | **Decided 2026-11-10: BNC**, three of one 50 Ω part: two scope inputs taking ×1 and ×10 probes and direct cables (×10 dropped and restored 2026-11-11 with SC-3) and the AWG output, on the shield's overhanging edge away from the Due's USB and power connectors (2026-11-11). The owner solders the connectors and the stacking headers, a generic Mega stacking set bought separately | MC-8 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | not stated |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:364 |

### D9

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D9 | Real-time target symbol rates | **Decided 2026-11-10: none set.** With no real-time filter there is no corner to set them from. The equivalent-time rate is not an AFE limit: 1.6 Msym/s is demonstrated | SM-3 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Without a filter corner there was no basis for a rate target. The demonstrated 1.6 Msym/s was an equivalent-time result. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:365 |

### D10

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D10 | Who assembles the shield: the owner by hand, or a board house | **Decided 2026-11-10: the board house's assembly service, ordered once the PCB is out.** The owner hand-solders only the BNC connectors and headers. Fine soldering is a risk the owner has declined (JR1 and BR1). This sets the smallest part size and package in MC-3, to what the chosen service can place | MC-3 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The owner declined fine soldering. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:366 |

### D11

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D11 | The calibration ladder's tap count and part (PA-9) | **Decided 2026-11-10: up to 8 taps on A2 to A9, eight 249 Ω 0.1% resistors, a type already in the design** (2026-11-11; the 330 Ω array proved an extended part, and the ladder's error is calibrated out by the precision ADC either way), reduced if the one-IC precision ADC has fewer than 10 inputs (PA-3), and never fewer than 4: two fit gain and offset, a third shows one bad tap, and a fourth keeps a fit after it is dropped. Unused pins of A2 to A11 stay free. The taps cost sample rate when read together, since one ADC serves every channel (section 4.1), so the ladder is read during calibration and not while capturing | PA-9 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | A fourth tap preserves the fit after rejecting one bad tap. Reusing a resistor avoids an Extended array. |
| Need | Fit gain and offset and detect a bad tap |
| Floor | 4 taps |
| Margin | not stated |
| Source | A:367 |

### D12

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D12 | The layout rules (LR) and the layer count | **Decided 2026-11-12: every layout meets LR-1 to LR-10, the first round's included, and the board stays 2 layers.** The first round's layout is reworked to the rules rather than exempted, and a 4-layer board is not a fallback: the board has the space, so a layout that cannot meet a rule spreads out within MC-1's outline instead | LR-1 to LR-10, MC-1, MC-3 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | superseded in part by D33 |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Space within the outline allowed the layout to spread on two layers. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:368 |

### D13

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D13 | Frequency ceiling and design margin | **Decided 2026-11-12: cost down is the main purpose, and nothing works above 10 MHz.** The owner's words: "cost down is the main purpose here, and I never need it work over 10 MHz at most", applied to every version the same day ("v1's design can be much simplified too"). No frequency requirement extends above 10 MHz, and a part is chosen as the cheapest that meets the requirement as written, never for margin it does not ask for | SM-3, SC-5, SC-6, SC-9, AW-3, every part choice |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | "cost down is the main purpose here, and I never need it work over 10 MHz at most" "v1's design can be much simplified too" |
| Why | The owner prioritised low cost and had no use above 10 MHz. |
| Need | Operation up to at most 10 MHz |
| Floor | not stated |
| Margin | No extra frequency margin requested |
| Source | A:369 |

### D14

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D14 | Digital routing on the first round's layout | **Decided 2026-11-12:** a static control line may enter its own block's zone (LR-9); any bare board edge outside the analog zones counts as LR-9's edge, so the precision ADC stays by the ladder and its bus runs along the west and top edges to D5-D8; and CH1's range control moves from D38 to a top-edge pin (D14 to D21) above its switch, while CH2's stays on D39 | LR-9, LR-2, LR-8, the header-pin table (MC-5) |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Edge routing kept the precision ADC near the ladder. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:370 |

### D15

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D15 | Version 2's precision ADC and passives in version 1 | **Decided 2026-11-12: version 1 takes both.** One ADS1115 replaces the ADS124S08, read ratiometrically against the REF3030E, with afe-v2.md's four-input allocation (the reference, the AWG-sense tap, two ladder taps) and its three measured ladder taps, the others unmeasured (V2-8, section 3.4, PA-9 there); its bus is I²C on two edge pins, which frees the SPI pins. Every resistor and capacitor is a Basic part (V2-3), and afe-v2.md section 4's consequences apply to version 1 as written: DF-3 before calibration and the hardware differential mode, EN-1's uncalibrated drift and SC-7 held by the recalibration threshold (D-V2-2, D-V2-3). About $6.3 and $5.5 per board at 20 (the design's figures) | PA-1, PA-3, PA-9, SC-7, SC-8, DF-3, EN-1, MC-12 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The changes freed the SPI pins and reduced cost. D39 records the later input allocation. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:371 |

### D16

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D16 | Op-amp sharing and full-scale slew | **Decided 2026-11-12:** the two scope channels share one dual, with VT-10 on the first boards confirming the datasheet's −100 dB at 5 MHz (SC-9; the rationale first written for the COS2353, which publishes no figure); and a full-scale sine passes the scope stage undistorted to at least 5 MHz (SC-12), which the design's pick meets at no extra cost and which keeps a part with a lower slew rate off the scope path | SC-9, SC-12, VT-10 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The selected dual gave the required slew at no extra cost. |
| Need | Undistorted full-scale scope sine |
| Floor | 5 MHz |
| Margin | not stated |
| Source | A:372 |

### D17

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D17 | The band SC-6's noise is read over | **Decided 2026-11-12: the noise that reaches the Due's sampling capacitor**, through the stage and the ADC input's own network at its worst-case switch resistance; not the whole band to 1 GHz, which no sample sees, and not a 10 MHz cut-off, which the folding ignores. If a design then fails, it is fixed in the circuit | SC-6, AN-5, VT-3 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The input network determines what reaches the sampling capacitor and folding admits noise above 10 MHz. |
| Need | Account for sampled noise |
| Floor | not stated |
| Margin | not stated |
| Source | A:373 |

### D18

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D18 | Version 1's ±1.25 V range | **Decided 2026-11-12: dropped**, as version 2 already had (supersedes D1). Version 1 keeps ±5 V only, with no range switch, its control pins (D16 and D39) or its feedback resistors; the scope stage becomes a unity follower as in version 2. About $3.8 to $5 a board (the design's figure). The AWG's ±1 V reads at about 23% of the ±5 V range, and the tee calibration extrapolates to the range's ends as PA-3 already describes | SC-11, SC-4, SC-6, VT-15, the table in section 5, PA-3 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | D3 (the ±1.25 V clause) and D1 |
| Owner's words | not recorded |
| Why | Dropping the second range saved about $3.8 to $5 per board. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:374 |

### D19

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D19 | Version 1 on 1% parts (D15): the uncalibrated figures | **Decided 2026-11-12:** SC-8 before calibration 5.5%, DF-3 25 dB at DC before calibration and 42 dB after it for up to 10 K since, and EN-1's uncalibrated gain drift 0.34% over 20 K, the design's worst cases on the ±5 V range. The recalibration rule stays at 10 K rather than tightening to 5 K for 44 dB, so calibration stays rare | SC-8, DF-3, EN-1, PA-3 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | D-V2-2 (44 dB after calibration at V2:173, also V2:130, confirmed by D39 Q-A) |
| Owner's words | not recorded |
| Why | Keeping the 10 K interval avoided more frequent calibration at 5 K. |
| Need | Keep calibration rare |
| Floor | 25 dB DC before calibration and 42 dB after for up to 10 K (a margin, not a need, per DISPOSITION-V2 Q-A trace; check) |
| Margin | The 42 dB floor preserves the 10 K interval. Its basis in use remains unverified *(check)*. |
| Source | A:375 |

### D20

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D20 | Where SM-3's bandwidth is read | **Decided 2026-11-12 by the spec lead under the owner's delegation: at the ADC pin.** At the sampling capacitor the Due's own input network (switch resistance and sampling capacitor) sets a pole near 7 MHz that the AFE cannot change; version 2's stage costs about 0.16 MHz of it. Reading SM-3 there would demand an AFE faster than the Due can use, against D13. SC-6 still reads its noise at the sampling capacitor (D17), since noise folds whether or not the signal is usable | SM-3, D3, D13, D17, VT-16 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The Due's own pole near 7 MHz would otherwise dictate an unusable increase in AFE speed. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:376 |

### D21

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D21 | An efficient calibration | **Decided 2026-11-12 by the spec lead under the owner's delegation**, from the firmware bench's time budget: the tee calibration's data are taken as one continuous AWG staircase with the precision ADC free-running, not a capture per level, which takes the data-taking from minutes to seconds and leaves the warm-up as the only long step; the warm-up is judged by the Due's on-die temperature sensor together with an in-session ladder check (the Due ADC against the ADS1115 on one tap), since the ADS1115 has no sensor and the die sensor does not see the shield; and VT-18's warm-up criterion is a third of SC-7's fit share rather than 0.01%, ten times tighter than anything the fit uses. 256 levels per channel already meet the fit share | PA-3, VT-18, EN-1 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | A continuous staircase saved minutes and the die sensor alone missed shield drift. |
| Need | Meet the firmware time budget and check warm-up |
| Floor | not stated |
| Margin | not stated |
| Source | A:377 |

### D22

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D22 | AW-6's added noise | **Decided 2026-11-12 by the spec lead under the owner's delegation: 0.3 mV rms**, from 0.1 mV. The 0.1 mV was sized for a loopback through the ±1.25 V range, which D18 dropped; through the ranges that remain, 0.3 mV widens the Due's floor by the same 7%. It frees the AWG's supply filtering from a margin no capture can see | AW-6, SC-6 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Removing the narrow range left the same 7% noise increase at 0.3 mV rms. |
| Need | Limit loopback noise |
| Floor | not stated |
| Margin | The old filtering allowance no longer affected captures |
| Source | A:378 |

### D23

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D23 | Synchronising the calibration staircase with the precision ADC | **Decided 2026-11-12 by the spec lead under the owner's delegation: the device sequences it.** A free-running converter beside a host-timed staircase needs each step stamped on the converter's clock to about 0.4 ms, which nothing does today, and a conversion can straddle two levels. Stepping and converting in lockstep on the Due removes both, needs no part and no ready line, and is as fast. It is debug-class calibration firmware, never on the sample path (invariant 7) | PA-3, D21 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Device sequencing prevented conversions spanning two levels without sub-millisecond host timing. |
| Need | Associate each conversion with one level |
| Floor | not stated |
| Margin | not stated |
| Source | A:379 |

### D24

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D24 | Unavoidable crossings on 2 layers | **Decided 2026-11-12 by the spec lead under the owner's delegation.** The re-placed first-round board has walls of top-layer signal (the A0/A1 traces to the bottom header, each channel's +IN line) that a few nets must cross, the reference to one channel's centring resistor among them. Under an ADC trace or an analog node a bottom hop would cut the return path exactly where it matters, so those crossings are 0 Ω bridges on the top layer (a free Basic part each, the plane left whole); elsewhere a short bottom hop is allowed. **The "1 to 3" first estimated was wrong, and the count is now set by the layout, not by this row (2026-11-13):** version 2's routed board carries 13 bridges, 9 of them over an ADC line or the reference and 4 over AREF, the +5 V feed or other ordinary lines; version 1's carries about 17 after its final routing. Every one is the same 0603 0 Ω part, so the count adds placements at about a cent each and no part type. Each bridge is listed with the line it crosses in the board's gate-3 table, which is where the count is reviewed. **Superseded in part by D33 (2026-12-14): bridges are no longer used.** | LR-1, VT-19 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | superseded in part by D33 |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Crossings under sensitive nodes would cut return paths. |
| Need | Preserve return paths on two layers |
| Floor | not stated |
| Margin | not stated |
| Source | A:380 |

### D25

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D25 | Version 1's ratio switch | **Decided 2026-11-12 by the spec lead under the owner's delegation: removed, and version 1 uses version 2's ratio jumper (PA-4).** On the costed version 1 bill of materials the TMUX1119 is the most expensive single part, about $1.90 plus a loading fee, about $2 of a $13.35 board at 20. The calibration already needs the user's hands to fit the tee cable, and the jumper goes on and off with it (one manual action, afe-v2.md's PA-4), so it adds seconds, not a step. It also frees the switch's control pin and its pull-down. The by-hardware rule holds: the sense tap stays in range in every wire state with no host action | PA-4, MC-12, D15 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The jumper saved about $2 per board and fitted during the existing tee step. |
| Need | Keep the tap in range in every wire state |
| Floor | not stated |
| Margin | not stated |
| Source | A:381 |

### D26

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D26 | How SC-7's error stack is judged | **Decided 2026-11-12 by the spec lead under the owner's delegation: root-sum-square of independent worst-case terms, linear within any group sharing a cause, with the plain worst-case sum reported as information.** The terms (the reference, the sense ratio's channel match and input-impedance spread, the resistors' drift since calibration, the Due ADC's fit residual) are independent parts, and each is already taken at its bound; adding them linearly assumes every part at its worst in the same direction at once, which designs for a board that does not occur, against D13. The first-round design's 0.29% was a linear sum and still passes either way | SC-7, D13, D-V2-14 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Independent errors at their bounds need not peak in the same direction. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:382 |

### D27

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D27 | New Basic types against combinations of existing ones | **Decided 2026-11-12 by the spec lead under the owner's delegation: a new Basic type wins.** MC-12's preference for combinations was set when every type was thought to carry a fee; on the domestic service only Extended types do. Building version 1's sense divider from existing values took 8 resistors where 4 new Basic types took 4: more placements, joints and line time for no fee saved. The preference for combinations stays for Extended parts | MC-12 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Extra Basic placements saved no loading fee and added joints. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | A:383 |

### D28

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D28 | Replacing the 10 µF rail capacitor C15850 in version 1 | **Decided 2026-11-12 by the spec lead under the owner's delegation; the owner's conditional go was not met on cost: C15850 stays.** Version 1 shares the LCSC number C15850 with version 2 and the same evaluation applies: Murata GRM21BR61H106KE43L (C440198) is Basic and in stock but costs +0.85 to +0.89 USD per board for version 1's 11 capacitors against a limit of about 0.10 (see D-V2-16 in `docs/afe-v2.md`). Version 1's capacitor count is the costed bill's 11; a later bill of materials may change it, and the verdict does not depend on it (the cost is about eight times the limit at any plausible count). `v2/bom/evaluation/grm21br61h106ke43.md` | D-V2-16 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The replacement cost about eight times the allowed increase. |
| Need | not stated |
| Floor | not stated |
| Margin | $0.85 to $0.89 extra against about $0.10 allowed |
| Source | A:384 |

### D29

| ID | Decision | Recommendation |
|---|---|---|
| D29 | The board's name, model and revision | **Decided 2026-11-13 by the spec lead under the owner's delegation.** Version 1 is **COPPIA AFE-1**, first fabrication **REV A**; the three values live in one place, `NAME`, `MODEL` and `REV` of `pcbtools/boards/v1.py`, and the silk, the schematic and board title blocks, the gate-3 package title and the fabrication and assembly file names (`COPPIA-AFE-1-REVA-*`) all read them. Top silk: the name at 2.0 mm, `AFE-1  REV A` at 1.2 mm, and a filled 10 × 3 mm box beside `S/N` for the hand-written serial the per-board calibration is keyed to; bottom silk: `JLCJLCJLCJLC`, which the board house replaces with its order number. **The revision rule: the letter steps on any change to fabrication data (copper, drill, outline, mask, silk).** Letters follow ASME Y14.35 and skip I, O, Q, S, X and Z. A BOM- or value-only change keeps the letter and is an assembly revision, A.1, A.2, recorded in the BOM and order files. `tests/pcbtools/test_identity.py` holds the silk to the config. |

| Field | Value |
|---|---|
| Date | 2026-11-13 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The serial identifies the board's calibration and one configuration supplies every marking. |
| Need | Identify fabrication and assembly revisions |
| Floor | not stated |
| Margin | not stated |
| Source | A:385 |

### D30

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D30 | How a technician without the design files reads the board | **Decided 2026-11-14 by the owner, before any order, so it lands in REV A.** A dense board cannot carry every fact on its silkscreen at the board house's 1.0 mm minimum, so the silk gets the reader to the block and the part, and a documentation package names every part. **No QR code on the board (owner, 2026-11-14).** **(1) Designators that point at their own part.** Measured on 2026-11-14 with each part's courtyard as its extent: on version 2, 53 of 112 top designators sit nearer another part's courtyard than their own and 22 more are within 0.3 mm of a tie; on version 1, 33 of 122 and 30. LR-11's "beside its part" becomes a check: the nearest courtyard to the text's box is the part's own, by at least 0.25 mm; the text lies on no pad and no other part's courtyard; it reads at 0° or 90° only. **How it is met where the board is tight (owner, 2026-11-14): text moves, and the board's free area holds the keys.** Measured on version 2 the same day, with courtyards and all present silk text counted as taken, the top is 55% occupied, but unevenly: REF / CAL 65% and AWG 63% against POWER 48% and CH1 49%, and the large free areas lie outside the blocks (28 x 17 mm reaching over the north side of REF / CAL, and 14 x 10.6 mm on the west edge north of POWER), while inside them the gaps are 2 to 4 mm. **(1a) No relayout (owner, 2026-11-14, superseding the spread chosen earlier the same day).** Parts and copper stay where they are; designators move as text only, to the best place the rule allows, and only those with none are keyed. Spreading POWER and REF / CAL would have given 25 of version 1's parts a designator beside them at the cost of re-placing and re-routing two routed blocks; the legend area gives them a headed key instead. **(1b) Cluster key.** In any block, a cluster's own designators come off and one outlined key in the nearest free area carries them in the same rows and columns as the parts, so the technician matches the pattern and needs no document; no arrow or leader line joins them (the ban stands). The check: every top part has either its own designator meeting the rule above or exactly one place in one key; a key's rows and columns follow its parts' positions in order; a key lies wholly in free area and either adjoins its cluster's extent (within 2 mm) or carries its block's name as a heading, every part in it belonging to that block (by the block numbering, 1xx CH1, 2xx CH2, 3xx AWG, 4xx POWER, 5xx REF / CAL). **Keys may be gathered (owner, 2026-11-14):** where a cluster has no room beside it (on version 2, CH2's leftover after silk-only placement needs about 9.3 x 7.0 mm and the largest free rectangle within 2 mm of it is 4.0 x 4.0), its key goes, headed, into one legend area in the board's large free space, beside the other headed keys. The block outline and name on the board and the heading in the legend are the link; the pattern does the rest. Designators that can be placed beside their parts by moving text alone are placed first, and only the rest are keyed. **Rows within 1.5 mm are one row, and four parts keep their own label (owner, 2026-11-15).** On version 2 the keys of POWER and REF / CAL still found no room after being split into clusters (27 parts, about 470 mm² of keys against free pockets of 3 to 8 mm), so a key treats parts within 1.5 mm of each other along an axis as one row or column, which shrinks it. A part still without a place is then either a priority part, an IC, a connector or a jumper header (on version 2, U401, U501, U502 and J501), which keeps its own designator beside it as an exception named in the board's gate-3 notes, or an ordinary passive or 0 Ω link, which is found through the interactive BOM and the assembly drawing. A part that meets neither is listed by name with the reason in the board's gate-3 notes. Each board's first key is rendered for the owner before the rest are made. **(1c) A label where it reads, the interactive BOM for the rest (owner, 2026-11-17, replacing the keys of (1b) and the named exceptions).** Parts and copper stay as routed. Every IC, connector (BNCs included), test point and diode carries its designator on top silk; any other part carries it there only where it reads without doubt, and otherwise its designator moves to F.Fab, where the interactive BOM and the assembly drawing find it. There are no keys and no exception list. "Reads without doubt" is measured both ways, to part bodies and pads: from the text, its own part is nearer than any other part by at least 0.15 mm, and from the part, its own designator is nearer than any other text by at least 0.15 mm; an IC, connector, test point or diode is compared only with parts and designators of its own kind, since its prefix already says what it is. One search order serves every designator, 1.0 mm high: above, then east or west, then below, then east or west at 90°, sliding along each side; ICs, connectors, test points and diodes are placed first and a passive's designator gives way to them. Block outlines are plain rectangles, a part may sit outside its block's rectangle, and each block name is 1.2 mm high at a corner of it. Each BNC sits centred in its own box, one margin on all four sides; its designator and function text read vertically in the box's west margin, the two input boxes share one line and the output box stands apart. On version 1 that leaves 68 of 122 designators on silk. LR-11 holds the silk part of this (`SILK_REQUIRED_PREFIXES` in the board configuration). **(2) Connectors read alike.** Every connector of one type carries its designator and its function label at the same offset and orientation in its own frame; for the three BNCs, "CH1 IN", "CH2 IN" and "AWG OUT" and J101, J201 and J301 sit identically against each body, on the same side, and a check holds the offsets equal to 0.05 mm. On 2026-11-14 they are not: J301's designator sits at a different place from J101's and J201's, and "AWG OUT" is on the other side of its BNC, 4.9 mm further in. **(3) The documentation package.** Built by the fabrication script with the fabrication files, into one folder per revision in this public repository: an interactive HTML BOM (one self-contained file that opens offline in a browser and lights up a part when its line is clicked), an assembly drawing as a PDF with each designator inside its part's outline on F.Fab, the BOM, and a short README naming the board, its revision and the files. None of it needs KiCad or the design files to read. The HTML BOM is the established InteractiveHtmlBom plugin, pinned and hash-checked in the PCB image like every other input, never fetched at build time | LR-11, D29, VT-19 |

| Field | Value |
|---|---|
| Date | 2026-11-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | LR-11 (the arrow clause) |
| Owner's words | not recorded |
| Why | Crowding made many designators ambiguous. The assembly drawing and interactive BOM locate omitted labels. |
| Need | Find a part without design files |
| Floor | 0.15 mm separation advantage both ways under (1c) |
| Margin | not stated |
| Source | A:386 |

### D31

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D31 | AWG stage bandwidth floor | **Decided 2026-12-13 by the owner: at least 7 MHz, not 8.** The 8 MHz of D3 is the scope path's floor on ±5 V and it was set there so one op-amp model serves the scope and the AWG (MC-12); SM-3 calls it a floor, not a target, and D13 says nothing works above 10 MHz and no part is chosen for margin the requirement does not ask for. The DAC's own edge (about 6 V/µs *(check)* at the DAC pin, at most 1.39 M updates/s) cannot use more. 7 MHz is SM-3's own floor on the ±1.25 V range. The op-amp model is unchanged | AW-3, D3, SM-3 |

| Field | Value |
|---|---|
| Date | 2026-12-13 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | D3 for AW-3 and V2:93's 8 MHz |
| Owner's words | not recorded |
| Why | The DAC edge cannot use the extra bandwidth. The amplifier model stays the same. |
| Need | Follow the DAC edge |
| Floor | 7 MHz for the AWG and 8 MHz for the ±5 V scope |
| Margin | not stated |
| Source | A:387 |

### D32

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D32 | Candidate-design rulings on the AWG stage and AFE-3b | **Decided 2026-12-13 by the owner, each as the author's recommendation.** (1) AN-1's 45° is read at the study's 10 pF case until a justified node capacitance (pin plus pads) replaces it; the unexplained 5.3° drop against the 48.8° record stays open. (2) LR-4's inverting-node length is measured as drawn track between pad edges, as v2 did; it is a checker constant of 5.0 mm that no row or decision names. (3) AFE-3b gets a placement review before any more routing. (4) The five footprint moves of BR101, BR102, BR105, BR504 and R514 are AFE-3b's placement baseline, which repairs the AREF distance of LR-5. (5) LR-6 is not met by local bypass alone: it still asks for load-end filters, so full LR-6 stays open for AFE-3b. No limit or requirement text is changed | AN-1, LR-4, LR-5, LR-6, D31 |

| Field | Value |
|---|---|
| Date | 2026-12-13 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The footprint moves repaired the AREF distance. The phase discrepancy and load-end filters remained open. |
| Need | Load-end filtering |
| Floor | 45° at the study's 10 pF until justified capacitance replaces it |
| Margin | not stated |
| Source | A:388 |

### D33

| ID | Decision | Recommendation | Affects |
|---|---|---|---|
| D33 | Hops, bridges and track widths | **Decided 2026-12-14 by the owner, each as the author's recommendation unless noted.** (1) Bridges are disallowed: every crossing is a bottom hop with two vias, the plane kept whole as far as the layout allows (owner: "Bridges part, disallow them. Use vias, and keep the ground as a whole for the best effort."; the reason given: a simple board with so many bridges is an ugly design, and cleaner and easier to fabricate and assemble is preferred). (2) The hop ceiling is 10 mm everywhere, and the 3 mm cap is dropped, with the layout-extracted simulation (VT-19) as the final judge (owner: "Yes to up to 10mm limit, no need to keep the 3mm limit, simulation did the final judgement"). The 3 mm was set by the spec lead under D24's delegation to protect the return path (commit 5972a88b; an earlier checker used 5 mm), with no reason or derivation recorded: a design value, a margin, not a need or a floor. The 10 mm, the 1.0 mm merge distance and the 0.5 mm neck are margins proposed by the author. For an isolated straight slot the nearest end is at most half its length away, so a line crossing a long hop sees a return detour of up to half the hop's length; the real figure depends on the copper around it, the vias' antipads and the plane clearance, so the simulation has to carry the hop's inductance. LR-3's copper and inverting nodes keep a whole plane. (3) Track widths use the five-width set of LR-10, a margin on top of the board house's 0.10 mm minimum and 20% tolerance at 1 oz (`hardware/afe-proto/docs/jlcpcb.md`). Effect: LR-1, LR-4 (the ADC path is over solid plane except at hops), LR-10, D24; applies to layouts routed after 2026-12-14, so AFE-1 and AFE-2, frozen, stay checked against the rules they were frozen under, and pcbkit's own hop default stays at 3.0 with the new limit set per board configuration. The checker, the gate-3 bridge tables and the two candidates (AFE-3a, AFE-3b: bridge parts leave the BOM, nets are rerouted) change only by a reviewed follow-up, and a simulation model for hop inductance is part of it | LR-1, LR-4, LR-10, D12, D24 |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | D12 (in part) and D24 (in part) |
| Owner's words | "Bridges part, disallow them. Use vias, and keep the ground as a whole for the best effort." "Yes to up to 10mm limit, no need to keep the 3mm limit, simulation did the final judgement" |
| Why | The owner preferred simpler fabrication and assembly. Return detours depend on the surrounding copper. |
| Need | Board-house minimum 0.10 mm with 20% tolerance at 1 oz and intact plane at sensitive nodes |
| Floor | not stated |
| Margin | Old 3 mm cap, new 10 mm ceiling, 1.0 mm merge distance, 0.5 mm neck and five track widths |
| Source | A:389 |

## Version 2 decisions

### D-V2-1

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-1 | The per-board cost target | Set it once the design has priced version 2, against version 1's $37.0 to $37.4 at 20 boards. The switches (about $5.70), V2-3 (about $5.70) and the converter (about $5.60 to $6.70) together remove roughly $17 to $18 per board at 20 before the op-amp change (derived) |

| Field | Value |
|---|---|
| Date | 2026-11-11 |
| By | not recorded |
| Kind | proposal |
| Status | pending (open, MC-12 remains live) |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Pricing has to account for the amplifier change as well as the estimated savings. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:172, proposal in `82096d0b`, D39 and OR:12–16 |

### D-V2-2

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-2 | DF-3 before calibration and the hardware differential mode, at the design's 1% worst case | Accept: after calibration stays at 44 dB, and SM-6 already holds the hardware mode only to the before-calibration figure |

| Field | Value |
|---|---|
| Date | 2026-11-12 (confirmed 2026-12-14) |
| By | owner |
| Kind | owner decision |
| Status | decided by D15 and D19; its 44 dB clause superseded by D19 (D39 Q-A) |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Hardware subtraction cannot use the later channel corrections. See D15 and D19. |
| Need | Common-mode rejection before calibration |
| Floor | not stated |
| Margin | not stated |
| Source | V2:173, proposal in `82096d0b`, D39 and OR:12–16 |

### D-V2-3

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-3 | EN-1's uncalibrated drift, and SC-7 held by a tighter recalibration threshold rather than a wider limit | Accept both, with the threshold set by VT-12. On the design's first scope values the uncalibrated gain drift is 0.21% over 20 K (derived), against version 1's 0.2% (0.307% on the ±5 V values of D-V2-17, inside afe.md's relaxed 0.34%, derived) |

| Field | Value |
|---|---|
| Date | 2026-11-12 (confirmed 2026-12-14) |
| By | owner |
| Kind | owner decision |
| Status | decided by D15 and D19 (live) |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The ±5 V design's drift fit D19. See D39 for the 10 K review. |
| Need | Keep SC-7 through recalibration |
| Floor | not stated |
| Margin | 0.307% over 20 K against 0.34% |
| Source | V2:174, proposal in `82096d0b`, D39 and OR:12–16 |

### D-V2-4

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-4 | AW-4 at 51 Ω if no Basic combination reaches 50 Ω ±1% | Decide only if the design finds no combination |

| Field | Value |
|---|---|
| Date | 2026-11-11 |
| By | not recorded |
| Kind | proposal |
| Status | open (not needed) |
| Supersedes | — |
| Owner's words | not recorded |
| Why | A 51 Ω exception would matter only if no Basic combination worked. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:175, proposal in `82096d0b`, D39 and OR:12–16 |

### D-V2-5

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-5 | The ratio measurement: a direct sense input, or a jumper | **Decided 2026-11-12: the jumper.** No direct sense input; the freed precision-ADC input measures a second ladder tap |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The jumper freed an input for a ladder tap. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:176 |

### D-V2-6

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-6 | The precision ADC: one ADS1115-class converter reading the REF3030E ratiometrically (V2-8), in place of the ADS124S08, with three of the ladder's taps measured (PA-9) | Accept, if the design shows SC-7's fit share from the ADS1115's datasheet linearity and noise, and JLC stock is adequate. It stays on every board, as in version 1 |

| Field | Value |
|---|---|
| Date | 2026-11-12 (confirmed 2026-12-14) |
| By | owner |
| Kind | owner decision |
| Status | decided by D15 for both boards |
| Supersedes | — |
| Owner's words | "proceed, they are reasonable" for the whole reviewer-marked list (OR:12), "yes" for Q-D (OR:13) |
| Why | Acceptance depended on converter error and stock. D39 records the owner's confirmation. |
| Need | Meet SC-7's fit allocation |
| Floor | not stated |
| Margin | not stated |
| Source | V2:177, proposal in `82096d0b`, D39 and OR:12–16 |

### D-V2-7

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-7 | The AWG's indefinite short | **Decided 2026-11-12: the AWG's top end is lowered until the short stays inside the op-amp's supply-pin rating**, about +2.05 V for the TPH2502 (AW-1, PW-3), rather than a current limiter or a short past the rating. At the original +3.0 V the short put 75 to 79 mA through the supply pin against its 60 mA |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The original +3.0 V produced 75 to 79 mA against 60 mA. |
| Need | Survive an indefinite short within the supply-pin rating |
| Floor | not stated |
| Margin | not stated |
| Source | V2:178 |

### D-V2-8

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-8 | The AWG's top end into 50 Ω | **Decided 2026-11-12: set by the chosen op-amp's output swing, no new rail** (AW-1) |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The chosen amplifier's swing avoided another rail. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:179 |

### D-V2-9

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-9 | SC-3's 1 MΩ from 1% Basic parts | **Decided 2026-11-12: nominal within 1%, the parts' spread allowed on top** |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | not stated |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:180 |

### D-V2-10

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-10 | The scope's offset centre | **Decided 2026-11-12: from the REF3030E**, on the conditions in section 3.1 |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | not stated |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:181 |

### D-V2-11

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-11 | The frequency ceiling and sharing one dual between the scope channels | **Decided 2026-11-12: nothing above 10 MHz, cost first** (V2-9); the scope channels share one dual (SC-9) |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Cost took priority above the useful band. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:182 |

### D-V2-12

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-12 | The AWG's top end against the short limit and the DAC window | **Decided 2026-11-12 by the spec lead under the owner's delegation.** No resistor set meets both the 92% window use and the short limit over AREF 3.20 to 3.30 V, because the DAC window scales with AREF. The short limit stays a hardware guarantee (no firmware clamp, as for PA-4's tap); the AWG offset comes from the REF3030E; AW-1's top becomes the worst-corner top end the design guarantees, +1.63 V with the reference filter (+1.5 V symmetric after D-V2-17), with each board's actual top measured at calibration; and PR-4's forced-voltage level is restated from the supply-pin rating. A short held through a Due reset, while DAC0 falls from its 3.3 V reset level, puts about 75 mA through the supply pin for the 0.2 to 0.3 s the DAC sits above its window top *(check: the recorded reset trace)*; it needs a short and a reset at once, and is accepted as a transient double fault; AW-5 is judged at the DAC's own output codes, where it passes |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | AREF scales the DAC window and the resistor search could not satisfy both original constraints. |
| Need | Guarantee the short limit in hardware |
| Floor | not stated |
| Margin | not stated |
| Source | V2:183 |

### D-V2-13

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-13 | The ladder's measured taps as calibration anchors | **Decided 2026-11-12 by the spec lead under the owner's delegation: not anchors.** Adding them to the tee fit made the extrapolated top of the scope's range worse, not better, because the precision ADC's channel match and offset exceed the nonlinearity they would correct; so they stay as checks (warm-up, between calibrations, faults), their drift leaves SC-7's budget, and the 10 K recalibration rule stands rather than tightening to 7.5 K |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Channel mismatch and offset made the extrapolated fit worse with tap anchors. |
| Need | Check drift and faults between calibrations |
| Floor | not stated |
| Margin | not stated |
| Source | V2:184 |

### D-V2-14

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-14 | The sense ratio's share of SC-7 | **Decided 2026-11-12 by the spec lead under the owner's delegation: the sense ratio keeps its 0.05%, on the tracking case, and the calibration block as a whole about 0.24%, inside SC-7's ±0.5%.** On the datasheet's 0.1% gain channel match, the restructured ratio (input 3 on the divider's bottom node, read differentially with input 2 and impedance-matched) reaches 0.05% only if the two inputs' common-mode impedances track, which the datasheet does not specify. They are one sampling capacitor behind one multiplexer, so tracking is the physical expectation and the case this budget takes: the whole SC-7 stack, worst case and linear at 10 K since calibration, is then 0.351% and 2.13 mV against ±0.5% and 5 mV (the reference 0.129%, the sense ratio 0.050%, the extrapolated tee fit 0.064%, the scope's own drift 0.108%; the design's table). If the inputs spread independently by ±25%, it is 0.526% linear (0.288% RSS), shown as information. VT-21 measures it on the board; if the inputs are found not to track, the lever is a lower source impedance at the converter within the reference's load limit, not an Extended part |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The inputs share a sampling capacitor, supporting the tracking assumption. VT-21 tests it. |
| Need | Keep the sense ratio within 0.05% |
| Floor | not stated |
| Margin | 0.351% and 2.13 mV against 0.5% and 5 mV at 10 K on the original tracking case |
| Source | V2:185 |

### D-V2-15

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-15 | The reference's output impedance in the AWG's coupling into the scope | **Decided 2026-11-12 by the spec lead under the owner's delegation:** the AWG's offset returns to the REF3030E through 150 Ω (D-V2-17; 100 Ω first) and two 10 µF, 14 µF effective at bias *(check)*, so its signal current reaches the reference only below about 76 Hz, and the bound on the reference's impedance near 2 kHz is the datasheet curve as drawn (1.52 LSB of coupling into the scope at the ±5 V range, derived, against SC-9's 2), not its open-load peak taken flat (about 2.8 LSB), since the reference runs loaded at about 2.7 mA. VT-10 measures the real coupling. The filter's gain shelf forced larger gain resistors (3 kΩ), which lowered the guaranteed AWG top to +1.63 V, and then to D-V2-17's ±1.5 V |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The reference operates under load, so a flat open-load peak overstated coupling. |
| Need | Bound AWG coupling into the scope |
| Floor | not stated |
| Margin | 1.52 LSB against 2 LSB |
| Source | V2:186 |

### D-V2-16

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-16 | Replacing the 10 µF rail capacitor C15850 (Samsung CL21A106KAYNNNE) by Murata GRM21BR61H106KE43L (LCSC C440198) | **Decided 2026-11-12 by the spec lead under the owner's delegation; the owner's conditional go was not met on cost: C15850 stays.** The owner allowed the replacement if the cost did not change much and performance did not degrade. C440198 is Basic and in stock (1,033,715 against 8,538,089), but costs about 0.10 USD each against about 0.02, which is +0.78 to +0.81 USD per board for the 10 capacitors of version 2 (+0.85 to +0.89 for version 1's 11), against a limit of about 0.10: about eight times over, and the loading fee is the same for both. Its lifecycle is unresolved *(check)*: one mirror lists NRND, another Active, and no primary source was reachable. Murata's DC-bias and ESR data could not be obtained (SimSurfing sits behind an authentication step that was not worked around), so the ripple comparison was not run; cost alone decides. The Samsung DC-bias and ESR points stay committed as numbers in `models-open/cl21a106kaynnne/`. `v2/bom/evaluation/grm21br61h106ke43.md` |

| Field | Value |
|---|---|
| Date | 2026-11-12 |
| By | spec lead |
| Kind | delegated decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Cost ruled out the replacement before ripple comparison. |
| Need | Avoid appreciable cost or performance loss |
| Floor | not stated |
| Margin | $0.78 to $0.81 extra against about $0.10 allowed |
| Source | V2:187 |

### D-V2-17

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-17 | The scope's and the AWG's ranges, and the compensation pair | **Decided 2026-11-13 by the owner: the scope returns to version 1's ±5 V (usable to ±6 V) and the AWG is guaranteed ±1.5 V symmetric by the hardware into a high-impedance load (±0.75 V into 50 Ω).** The values: AWG Rvr (R305) 150 Ω C22808 (was 100 Ω C22775) and Rbin (R306) 3.0 kΩ C4211 (was 2.7 kΩ C13167), R7 27 kΩ kept; scope R101/R201 470k C23178, R102/R202 300k C23024, R103/R203 470k C23178, R104/R204 330k C23137, R105/R205 330k C23137, R106/R206 0R C21189, compensation C101/C201 18 pF C1647 and C102/C202 47 pF C1671 (all 0603 Basic; the layout, the footprints and the placement count are unchanged). **The compensation pair, both figures** (`range5v.md` section 4): version 1's 12 pF / 30 pF against the adopted 18 pF / 47 pF: compensated step at 95% of boards ±12.9% against ±7.2%; 12 V edge peak diode current (PR-1) 0.49 / 0.58 mA against 0.82 / 0.91 mA; input capacitance with wiring 17.5 against 22.0 pF; SC-5 −3 dB at the pin 38.4 against 35.5 MHz; SC-9 scope to scope 1.45 against 1.28 LSB; the adopted pair costs nothing (two capacitors per channel either way). **Earlier requests, and why they failed.** (1) ±1.75 V is infeasible: the DAC window scales with AREF (3.20 to 3.30 V), so the best guaranteed top is +1.66 V, and +1.807 V holds only at a fixed AREF of 3.27 V; a set meeting the 92% window use needs an AC top end of 2.331 V, which is 62.1 mA at the supply pin against 60 mA, with Rf near 5 kΩ and AW-3 at 6.6 MHz (below 8); the margin at −1.75 V into 50 Ω at the weak rail is **85 mV, not the 0.2 V first estimated**, and the TPH2502 swing-versus-current curve it needs is not in Rev. A of the datasheet, although p. 9 cites it *(check)*. (2) ±1.6 V passed with Rvr 100 Ω but left the scope's REF coupling (SC-9, AWG into scope) at 2.44 LSB against 2. (3) Rvr 150 Ω at ±1.5 V alone failed the AWG's AC top end (2.234 V against 2.2275 V) and the supply pin (60.1 mA against 60 mA), because the top end is a property of the window and not of the range; **Rbin 3.0 kΩ fixes it** (AC top end 2.185 V, supply pin 59.1 mA), and SC-9 passes at 1.52 LSB. **What the range costs.** The tee fit's own share of SC-7 is exceeded (0.120% of 5 V against the 0.1% sub-share, SC-7 row of section 4); the whole stack holds, with 0.453% linear on the tracking basis against 0.5% and 0.324% root-sum-square on the independent basis under D26. SC-9's REF coupling has 1.52 LSB, a margin of 0.48 LSB resting on a graph read by eye (VT-10). SC-2's high side has 47.7 mV of slack at +6 V and the amplifier's common-mode limit 76 mV (VT-23's addition) |

| Field | Value |
|---|---|
| Date | 2026-11-13 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Earlier swings failed the supply-current or coupling limit. The chosen pair reduced step error at equal cost. |
| Need | Guaranteed hardware swing within the short and coupling limits |
| Floor | ±1.5 V into high impedance and ±0.75 V into 50 Ω |
| Margin | 0.48 LSB coupling, 47.7 mV high-side slack and 76 mV common-mode margin |
| Source | V2:188 |

### D-V2-18

| ID | Decision | Recommendation |
|---|---|---|
| D-V2-18 | The board's revision letter and the assembly revision | **Decided 2026-11-13 by the owner.** The revision letter steps on any change to fabrication data (copper, drill, outline, mask, silk). Letters follow ASME Y14.35 and skip I, O, Q, S, X and Z. A change to the BOM or to a value alone keeps the letter and is recorded as an assembly revision A.1, A.2 and so on, in the BOM engine's `ASSY_REV` (the order files' header). Nothing has been ordered, so the first fabrication is REV A; the files are named COPPIA-AFE-2-REVA-*, from the configuration's name, model and revision |

| Field | Value |
|---|---|
| Date | 2026-11-13 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Separate revision identifiers distinguish fabrication data from assembly changes. |
| Need | not stated |
| Floor | not stated |
| Margin | not stated |
| Source | V2:189 |

## Board and review decisions

### D34

| ID | Question | Decision | Affects |
|---|---|---|---|
| D34 | Which candidate changes did the owner approve? | The owner accepted the seven items below and later changed the negative AWG filter on AFE-3a. D37 and D38 record the separate consolidation and hop decisions. D39 paused execution. | AFE-3a, AFE-3b, D-V2-17, AN-1, LR-6, LR-10 |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | "all yes" (initial), "all yes" (follow-up) |
| Why | The negative rail threatened the guaranteed AWG swing. The other changes address placement, routing and readability. |
| Need | LR-10 board-house clearance and D-V2-17 swing |
| Floor | ±1.5 V into high impedance |
| Margin | not stated |
| Source | OR:1–5 and Q0 in OR:6, CP §4, commit 1 |

**AFE-3a, OR:2**

1. The six filter positions in `PHASE-4A2-PLAN.md` were a conditional trial. The owner retained final visual approval of the render.
2. D-V2-17 bound the board. A loaded simulation was to check the estimated 19–20 mV shortfall on the negative rail. Confirmation meant stopping for the owner, with no unilateral change to the limit or filter.
3. The owner accepted a shared filter branch at dual U101.
4. BNC label readability still awaited the owner's inspection of a render showing the actual component bodies.

**AFE-3b, OR:3**

5. Round 3 could rework the copper at U401 pin 8 for LM_FBN and LM_C1N.
6. Round 3 may rework the shared U502 and J501 lanes under a joint lane plan (OR:3) for TAP3, TAP4, ADS_TAP and ADS_B, touching VREF, SNS_T0, CAL_EAST and SNS_B. Further changes required demonstrated necessity.
7. Local test-point silk changes could clear eight strict warnings.

**Follow-up, OR:4–5**

Closed (OR:4) were the 22 Ω pair per AWG rail,
redrawing the illegal +5V_F hop on a fresh copy, AN-1 at 10 pF under
D32(1) and the board-house basis for LR-10 clearance. The slot and BR512 awaited render review.

The owner then approved three parallel 22 Ω C23345 parts on AFE-3a's
negative AWG rail (R312, R313 and new R314, about 7.3 Ω). The positive
rail kept two. The scope branch kept R109 at 1 Ω and C106 at 10 µF.
The trial added seven instances of existing part types. The owner also
asked for wider tracks (`ADD-WIDTH.md`). Proposals on vias, bridges,
ground and width still needed approval before changing `afe.md`.

### D35

| ID | Question | Decision | Affects |
|---|---|---|---|
| D35 | May a PCB be ordered after the J602 error? | No PCB may be ordered until the J602 correction plan is complete. The owner classified AFE-1 and AFE-2 as failed designs and chose a fresh placement for AFE-3 with CH1 on A0 and CH2 on A1. | MC-4, MC-9, LR-9, channel allocation, selection and ordering |

| Field | Value |
|---|---|
| Date | 2026-12-11 (order hold), 2026-12-13 (status, allocation and selection) |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The reversed header mapping put CH1 and CH2 on A6 and A7. The plain mock failed LR-5 *(check)* and left I²C open. The north mock lengthened both scope lines by about 24% *(check)* and split the reference block. |
| Need | Match the Due and firmware channel order |
| Floor | not stated |
| Gate | Criterion 0 must pass |
| Margin | not stated |
| Source | J:5–6, J:8–69, J:73–86 and A:81 |

Both failed designs were frozen without correction. AFE-1 tests and
AFE-2 board-specific tests were skipped. The as-built AFE-2 is tagged
`afe-2-as-built`. AFE-3 remained unordered. J602 pins 1–8 became A0,
A1, VREF and TAP5 through TAP1 in descending order. The header guard
and table work in J sections 3 and 4 carried forward, with silk only on
the tops of the overhang bands and strict LR-9 for SCL and SDA.

The selection record below preserves J:49–69 verbatim and demotes the heading at J:48 by one level. Its review path
and reference to the result table belong to J.

#### Choosing between the two AFE-3 designs (owner, 2026-12-13)

Two agents design AFE-3 independently from the same requirements, each in its own
directory (`v3` and `v3b`). The criteria are fixed before either result is compared,
in this order:

| # | criterion | measured by |
|---|---|---|
| 0 | **T0 passes.** A design that fails a pass/fail rule loses, whatever it scores below | header guard clean, 0 unconnected, DRC with parity 0, LR-1/4/5/6/8/9/13/14, MC-9, bands silk-only, no new part type |
| 1 | **Cost** | BOM cost at 5 and 20 boards, part types, JLC stock, assembly extras (bridges are parts) |
| 2 | **Easy to validate** | number of bridges and crossings, simple topology, checks that run unattended, no hand-measured step, a short MC-4 continuity check for the owner |
| 3 | **Tidiness** (owner's eye on the render) | ranks above performance when the trade is reasonable: performance stays inside every stated limit and gives up little. A trade that is not obviously reasonable goes to a review round |
| 4 | **Performance** | A0/A1 length and shield capacitance, LR-5 margin, I2C length and rise-time margin, simulation margins on extracted parasitics |

How a question is settled between an author and independent reviewers is in
`.claude/skills/review-rounds/SKILL.md`. A design that works and can be tested is preferred to one that is better but hard to
test; where two designs are close on cost, the one that is easier to validate wins even
if its performance figures are lower, as long as T0 and the stated limits hold.

Each design's results are reported in one table in this form, every figure with the
command that makes it; the reviewer reruns the commands in the pinned container
before the owner reads the table.

### D36

| ID | Question | Decision | Affects |
|---|---|---|---|
| D36 | Why omit the AWG reconstruction filter? | The owner kept the AWG unfiltered. D4 therefore dispensed with a separate unfiltered DAC0 test path. | AW-3, D4, VT-17, SM-8 |

| Field | Value |
|---|---|
| Date | 2026-11-10 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | not recorded |
| Why | Filtering would shape the test patterns. Oversampling reduces the images left by the DAC. |
| Need | Preserve 1.6 Msym/s test patterns |
| Floor | not stated |
| Margin | not stated |
| Source | `b178fe74` (AW-3), D4 at A:360 |

### D37

| ID | Question | Decision | Affects |
|---|---|---|---|
| D37 | What governs both candidate boards? | The owner accepted consolidation Q0 through Q7. D34 covers only the board rulings of 2026-12-14. D39 records the later choice of IDs and locations. | AFE-3a, AFE-3b, D-V2-17, LR-2, LR-4, LR-9, LR-11, D30 |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | "all recommended" |
| Why | Both boards needed a common basis for the layout checks. LR-4 already allowed LR-1 hops under the ADC path. |
| Need | Apply the same requirements to both boards |
| Floor | not stated (check) for copper-to-edge. Designators require a 0.15 mm advantage both ways. |
| Margin | not stated |
| Source | OR:6 and CP §5. CP:23 and Q6b trace 0.45 mm to the spec team ruling of 2026-11-13 (`boards/v2_layout.py:99–102` and `kicad/gate3/notes.md` item 9). |

- Q1 chose `docs/afe-rules.md` for common rules and a `RULES.md` for each board. `afe.md` section 11.1 serves as the frozen AFE-1/AFE-2 record.
- Q2a and Q2b included V2 in both boards' requirements, including D-V2-17.
- Q3 applied J's strict LR-9 across both boards. SCL and SDA admit no bridge, crossing or via.
- Q4 answered no. LR-2 leaves hops under A0 and A1 possible under LR-4 and D33.
- Q5 answered no. VREF and TAP lines exclude hops beneath them.
- Q6a and Q6b promoted the brief's T1–T5 and 0.45 mm copper-to-edge clearance to common rules.
- Q7 selected D30(1c)'s two-way 0.15 mm test for designators.

### D38

| ID | Question | Decision | Affects |
|---|---|---|---|
| D38 | How should the D33 follow-up judge hops? | The owner accepted the ten hop-model recommendations below. Shared pcbkit and pcbtools edits still require a reviewed plan step and owner approval. | D33, LR-1, VT-19, VT-10, frozen outputs |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner |
| Kind | owner decision |
| Status | decided |
| Supersedes | — |
| Owner's words | "all recommended" |
| Why | The return split depends on geometry. Unvalidated coupling estimates cannot establish compliance. |
| Need | Test nominal geometry and every justified corner |
| Floor | not stated |
| Margin | not stated |
| Source | OR:6 and [hop model plan](afe-cleanup/records/HOP-VIA-MODEL-PLAN.md) §6 |

1. Every hop must pass at nominal and at every justified corner.
2. A merged group's span is its full extent.
3. Via-centre to via-centre distance governs length. Report and model drawn length too.
4. No. Putting all return current on one edge cannot decide a verdict. Model the split and mark unresolved cases.
5. UNRESOLVED hops go to placement review with the limit trace.
6. Keep the inductance solver outside the image.
7. Outside the five blocks, the checker alone suffices except where a hop affects a protected circuit. Simulate those cases.
8. No. Frozen outputs cannot be regenerated.
9. Using the estimate for the VT-19 verdict requires a recorded one-time field-solver check outside the image on a centred straight hop, an asymmetric neck and an oblique crossing. Otherwise the model ranks and flags hops and VT-10 establishes compliance.
10. No. Unvalidated coupling cannot establish compliance.

### D39

| ID | Question | Decision | Affects |
|---|---|---|---|
| D39 | How should the documents and disputed V2 amendments be resolved? | The owner approved the cleanup and paused all design. The subsequent rulings and reviewer closures below settle the disposition for both boards, with outstanding checks retained. | AFE and SDR work, DF-2, DF-3, AW-2, AW-8 and the V2 dispositions below |

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| By | owner for rulings, author with both reviewers for closures |
| Kind | cleanup approval and disposition review |
| Status | decided |
| Supersedes | — |
| Owner's words | "recommendations, all accepted", "all design, pause them. am I not clear enough?", "yes to all", "Yes", "proceed, they are reasonable" |
| Why | The frozen inputs preserve earlier test evidence. The review separated accepted amendments from proposals. |
| Need | Preserve the historical records and keep both benches paused through approval |
| Floor | 42 dB DC after calibration for up to 10 K since calibration |
| Margin | not stated |
| Source | OR:7–17, cleanup plan §§2 and 5, V2 disposition §§9–10 |

**Cleanup and pause, OR:7–10**

- Q1–Q3 approved byte snapshots, rewriting A in place, retaining LR IDs and folding V2 into A with V2 as a redirect. The AR proposal was dropped. New common rules start at LR-15 and board rules use LR3a-n and LR3b-n.
- Q4 deferred deleting J until its rulings, criteria and order hold have moved and passed review.
- Q5–Q8 accepted a soft cap of 400 characters and three sentences with reviewed exceptions, preserved PW-6 pending a separate 4.40–4.50 V decision, kept split IDs as umbrellas and preserved decision rows verbatim with adjacent fields.
- Q9 closed Q12. All design paused, including the approved AFE-3a filter build, AFE-3b round 3, routing, checker and gate-3 work and x1's SDR rounds. Both benches continue documentation. Design resumes only after both confirm readiness and the owner gives the word.
- Q13 chose option A. LR definitions go in `afe-rules.md` with redirects in `afe.md`. The branch push approval covered sharing the cleanup plan with x1 only.
- Q10 authorised only step 2's frozen-input edits to `gate3_v1.py`, `gate3_v2.py` and the status-LED `make_package.py`.

**Owner rulings, OR:9 and OR:12–15**

| Item | Decision | Reason or remaining evidence |
|---|---|---|
| Q-A | D19's 42 dB after calibration applies to both boards. The 44 dB figure at V2:130 and V2:173 is stale. | D19 retained 10 K between calibrations. Reaching 44 dB would have required about 5 K. |
| Q-G | AW-8 follows V2:90 through reset and boot, within the AFE rails, about −2.02 to +3.41 V, replacing ±2.1 V. | A:193 used the earlier circuit's excursion. The rail figures are derived. |
| Q-D | D15 decided the ADS1115 for both boards, closing D-V2-6. | The owner settled the part choice. OR leaves the evidence for the original conditions unspecified. |
| C3 | AW-2 keeps V2:88's 1.5 mV per code. | D37 Q2a/b applies V2 to both boards. The derived 0.961 mV meets either proposed limit. |
| C5 | DF-2 retains A:177's ±5 V and ±10 V at most 4 and 7.5 mV per code respectively. V2:74's ±3.4 V and ±6.9 V are stale. | Recompute the ranges and common-mode headroom on the final divider *(check)*. |

**Author closures with both reviewers, OR:16–17**

| Item | Disposition | Basis |
|---|---|---|
| Q-B | D-V2-2 decided by D15 and D19 for both boards. | A:178 keeps 25 dB DC and 18 dB at 10 kHz before calibration. A:131 applies these to hardware differential mode. |
| Q-C(a) | D-V2-3 drift decided by D15 and D19. | V2:132 gives 0.307% over 20 K against 0.34%. |
| Q-C(b) | D-V2-3's threshold response also stands. VT-12 sets a tighter threshold if needed to preserve SC-7. | At 10 K the tracking case gives 0.453% against 0.5%, leaving 0.047 percentage points. |
| Q-E | D-V2-4 stays open, not needed. | Two parallel 100 Ω 1% parts meet 50 Ω ±1%. Basic status and short rating remain to be checked (P7). |
| Q-F | D-V2-1 remains pending. MC-12 remains live. | A:264 records accepted costs of $37.0–37.4 at 20 and $31.5–31.7 at 100. |
| C1 | D31 governs AW-3. | The DAC edge cannot use the extra bandwidth above the 7 MHz floor. |
| C2 | D30(1c) governs LR-11. | D37 Q7 confirms the two-way 0.15 mm test without keys. |
| C4 | D19 governs SC-8 at 5.5%. | V2:73 allowed relaxation to the 1% design's worst case. |
| C6 | D-V2-7 and delegated D-V2-12 govern PW-3 and PR-4 under OR:6 Q2a/b. | Supply-pin current sets the limit. Reconcile PR-4's voltage reference points *(check)* (V2:91). |
| C7 | D-V2-10 and D-V2-12 choose REF3030E for both offsets. D16 shares the scope dual. D-V2-14 assigns AIN3 to the divider bottom, leaving two measured taps. | OR:6 Q2a/b covers the delegated decisions. V2:78,108,115–118 resolve the buffer, tap and input clauses in PW-1, AW-7, MC-12 and D15. |
| C8 | D-V2-17 records PA-3 coverage and accepts the fit overrun within SC-7. | V2:104,132 give about 37% window coverage and 30% commanded. The fit reaches 0.120% against 0.1%, while the stack holds at 0.453% tracking and 0.324% independent RSS. |

The PA-3 and VT-18 warm-up references to a third of the fit share
remain stale. The replacement criterion is unresolved *(check)*.
