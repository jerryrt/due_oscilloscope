# Where the displaced material goes

These are proposed destinations. Nothing has moved in the live tree. A and V mean the immutable [A](../../../hardware/afe-proto/frozen/afe.md) and [V2](../../../hardware/afe-proto/frozen/afe-v2.md) line numbers. Each locator preserves the full wording including figures, dates, units and checks. A live obligation has a draft ID even when its explanation stays in evidence.

## First dependency · SC-11

| Old use | Transfer before withdrawal |
|---|---|
| A:357,374 and log:40,380 | Preserve the exact original tables at START in D1 and D18. G1 leaves same-ID links in A. D18 governs. |
| A:139–140,151 | G3 retains the ±5 V table. Retire the 4.6–4.8× comparison and the claim that a second range changes the result. |
| A:168 and V:72 | Keep both through G11. G12 inventories the ±1.25 V gain 1.10–1.16, margins, 69–73% fill, 0.68–0.71 mV step, switch, supply, reset state, protections and inherited limits in pinned A:168. SC-2, V2-6 and V2-7 carry the live single-range duties. Record the freed pins as pin numbers. |
| A:319,348 | G10 makes VT-15 a ±5 V test only. G11 keeps the scope exclusion under SM-10. |
| P:57,76,141,147–149,209–210,234 | G12 removes both the fitted narrow stage and selection of **±5 V** at reset, the obsolete completion condition, control pins and range endpoints. Keep the single-range bench duties. See [trial delta](p-trial.patch). |
| Ledger and history | In G12 append one withdrawal at EOF and remove the staging ID with the tombstone. Never reuse it. A post-START log entry must use D18 and A:168 rather than the retired ID, even if appended before G12. |

## Class 1 · Existing decision fields

G1 compares the 33 A and 18 V rows byte for byte with their log originals. See [decision index](decision-index.tsv) for the source, exact log row and adjacent metadata locators. The original row is the evidence even when its later status changes the result. The table below describes the displaced material without changing any old field.

| Group and old location | Material leaving the requirement | Existing log field or disposition | Live destination |
|---|---|---|---|
| G2 · A:1–11,48–60,81, V:1–8,13,26–30 | Versions, original dates, channel selection and authority to resolve conflicts | D5 decision, D35 decision and Source, D37 Q2, D39 cleanup | Lead, §§1–4, MC-13/14, SC-13 and AN-6 |
| G3 · A:130–132, V:25,57,80 | Narrow-path 7 MHz, ADC pole, alias reasoning and the original cost quotation | D2, D3, D9, D13, D18, D20 decision rows | SM-3/6/7/9, V2-9, §5 table. Retain the cheapest-compliant choice and the unbounded stability check. |
| G4 · A:160,162–169, V:63–73,77–79 | Old lower impedance, switched range, obsolete 3% match, fixed bandwidth noise comparisons, part and sharing rationale | D16–20, D26, D-V2-9/10/11/17 decisions and D39 C4/C7 | SC-2–10, SC-12, SC-14–18. V:72 waits for G12. |
| G4 · A:164, V:132 | Earlier grade and stacking comparisons and the calculated fit overrun | D26 decision, D-V2-17 decision and D39 C8, Q-C(b) | SC-7/15/16. G7, G8 and G10 cite these results. |
| G5 · A:177–179, V:74–75,130 | Old divider ranges, 0.1%/25 ppm/K network, 30/44 dB and narrow-range error | D15, D18, D19 and D39 C5, Q-A/B | DF-2–7 and SM-6. Keep PGA headroom verification open. |
| G6 · A:186–193, V:22,87–88,90,92–95,133 | ±1 V swing, 1 mV step, inherited 8 MHz, ±2.1 V excursion, alternative 51 Ω and old offset supply | D31, D36, D-V2-7/8/12/17 and D39 C1/C3/C7, Q-E/G | AW-1–8, AW-10–13 and V2-6. Typical reach is separate from guaranteed swing. |
| G7 · A:196–217, V:23–24,56,97–124 | Former converter and bus, analog ratio switch, direct sense, trusted taps and obsolete calibration counts | D5/6/11/15/21/23/25, D-V2-5/13/14/17 and D39 Q-D, C7/C8 | PA-1–26, V2-7/8. Digital pin 40 is free. D23 governs sequencing. AIN3 measures divider bottom. |
| G8 · A:235–247, V:17,51,76,89,91,131 | Old 30 mA short, former forced voltage, 0.2% drift, obsolete buffer supply and historical input-voltage discussion | D7, D19, D-V2-7/10/12, D39 C6/C7 and Q-C | PR-1–7, PW-1–11, CA-1, EN-1 and V2-1. PW-6 alone keeps its full text under Q6. |
| G9 · A:254–264, V:18–21,52–55,134–136 | Standoff hardware, package separation, passive exceptions and earlier preference for combinations | D8/10/15/16/27, D37 and D39 C7, Q-F | MC-1, MC-3–12, MC-15–30 and V2-2–5. Cost proposal remains pending. |
| G9 then step 8 · A:266–288, V:140–154 | Bridge permission, 3 mm hop rule, arrows, cluster keys, 0.25 mm test and old board identity | D29, D30 (1c) and (2)–(3), D33/34/37/38, D-V2-18 and D39 C2 | MC-31/32 and common LR rows. G9 carries live silk and package text before V disappears. See staging below. |
| G10 · A:290–324, V:81,160–166 | Narrow range and switch assumptions, guessed reference impedance and old threshold wording | D18, D-V2-15/17, D39 Q-C(b), plus proposed D40 | VT-1–8 and VT-10–26. Keep every coverage link and informational verdict. |
| G11 · A:326–350 | Second single-ended range, former offsets, duties previously buried in prose | D18, D32, D35 and D39 C7 | AN-1–5, MC-43/44 and SM-10. Both differential PGA ranges survive. |

## Class 2 · Existing evidence and measured facts

The [dated-row register](dated-evidence.tsv) covers all 36 CAPFIT §6 rows. It includes every ISO date occurrence in those cells, including repeated dates beside an existing D. The commit is the earliest added version of that ID with the displayed exact context on the baseline history. It dates the wording, which can be later than the ruling. Do not attribute a quotation or an approval from a Git author line.

| Source and retained evidence | Destination or use |
|---|---|
| A:61–115 | [Hardware appendix](hardware-append.md) for step 7. Keep board and probe conditions, clocks, held-code spread, reset times, DAC figures, loop edge floor, time-axis uncertainty, level bands, straightness, tail and open measurements. The live file still holds the complete section. |
| A:117–151, V:80 | A §5 retains the same-board PAM estimate. The 0.24 ns fold error is a measurement in the appendix. Keep the independent-crystal qualification with [ETS](../../ets-mode.md) and [PAM](../../ets-pam.md). |
| A:163–166, V:63–80,104,132 | [Range study](../../../hardware/afe-proto/v2/sim/scope/range5v.md) for divider corners, compensation, slew and common-mode slack, near-rail uncertainty, 1.28 and 1.52 LSB coupling estimates and fit stack. A:163 holds the historical percentage comparisons. The 56% memory observation at A:166 is context, not a new drive limit. |
| A:177–179, V:74,130 | Pinned rows retain old PGA and CMRR comparisons and stale part assumptions. Recompute headroom on the final divider *(check)*. |
| A:188–193, V:87–95 | [AWG study](../../../hardware/afe-proto/v2/sim/awg/design.md), [reach calculation](../../../hardware/afe-proto/v2/sim/awg/reach.py) and [raw results](../../../hardware/afe-proto/v2/sim/awg/raw/reach.json) retain output windows, raw-code reach, 5 mV compression definition, load/rail corners and saturation assumption. V:95’s pulse and DC peaks are typical. A:191 retains the earlier attenuation arithmetic. |
| A:196–227, V:104–124 | Pinned rows retain INL and timing examples, cable and sense-drop comparisons, AREF rework explanation, charge injection, streaming overrun, passive safety cases and mux options. [Calibration study](../../../hardware/afe-proto/v2/sim/powercal/design.md) and [report](../../../hardware/afe-proto/v2/sim/powercal/report.md) provide design evidence. CN-0310, CN-0251, AD4111, AD4114, CN-0183 and LM27762 remain study leads at A:221–228, subject to datasheet checks. |
| A:235–247, V:51,76,89,91 | PR-7 retains the V:76 clamp location and proof for SC-7 leakage and SC-3 compensation. Keep only the V:76 numerical clamp estimates, V:89 short-current arithmetic, PR-4’s old forced levels and the budget versus polyfuse argument in pinned sources. [Due header evidence](../../../hardware/afe-proto/docs/due-header-table.md) covers power paths. No inferred PR-4 connector guarantee. |
| A:254–264, V:8–11,32–45 | [BOM](../../../hardware/afe-proto/whatif/bom.md) and pinned V §1 retain costs by block for amplifiers, precision resistors, switches, ADC/reference, ladder, rails and mid-rail, including loading currency, order basis and dated price checks. D-V2-1 estimates savings only. |
| A:254 | [Ink measurement](../../../hardware/afe-proto/pcbtools/pinlabel_ink.json), [dimensions](../../../hardware/afe-proto/pcbtools/boards/v2_layout.py) lines 61–95 and [rounding](../../../hardware/pcbkit/pcbkit/pinlabels.py) lines 268–273. The ink alone cannot explain the band. CANRX gives 4.824 + 0.35 + 0.70 − 1.69 = 4.184 mm, rounded up to 4.5 mm on this reference. |
| A:276–288 | Original LR-3’s 0.05 pF example, LR-5’s 1.7–2.3 MHz model and LR-6’s first-round filter values stay in pinned A. D34 governs board-specific changes. Do not apply the prototype BOM to both boards. |
| A:313,319,323–324, V:165–166 | A:313 retains the light-load pulse-skipping reason. Keep the VT-15 dropped-mode history in A:319 and the graph and datasheet limitations in V:165–166. The on-board verdicts stay in VT-10, VT-23, VT-24 and VT-26. |
| A:337–350 and P:57,76,79,141,147–149,209–210,234 | Scope, gates, deliverables and exclusions become rows. The [P sizing delta](p-trial.patch) removes residual range/ratio-switch instructions and reconciles reference tracking. P’s broader process corrections belong to step 9. |

### Additional evidence retained for review

- V:56 lists SG Micro SGM58031 as a possible second source with pin compatibility, JLC stock and price *(check)*. It is historical candidate evidence only. D15 and D39 Q-D select ADS1115.
- A:293–300 compares DC uncertainty with a 5½-digit meter. Section 12 retains the one-third requirement and measurement bands. The comparison does not replace PA-6’s separate 6.5-digit check.
- P:61’s 1.10–1.20 gain was the earlier circuit budget. Keep that figure visible in the trial. V:87,93 and D-V2-12/17 instead size the current design by guaranteed swing, DAC window use and supply-pin current. V:93’s approximate 1.8–1.9 gain is derived, not a replacement bound. See [final design values](../../../hardware/afe-proto/v2/sim/awg/design.md) and recompute from the selected network and corners *(check)*. No new gain limit or waiver is authorised.
- A:225–228 and A:239 supply the USB and centring context. V2-1 keeps the AFE rail and sensing duties. PW-6 retains the barrel-jack ripple condition. A:245’s approximately 15 s is a settling bound. D32’s unexplained phase discrepancy stays open.
- The CANRX calculation above is the board implementation of MC-15, not an instruction to round raw ink alone. Compare [the source](../../../hardware/afe-proto/pcbtools/boards/v2_layout.py) lines 61–95 and the actual pad inset before deriving a different outline.

## Class 3 · Proposed log additions

See the [exact append block](decisions-append.md) and [ledger preview](ledger-append.txt). No existing entry changes. IDs are provisional until the issuing commit. Recheck the high-water marks and replace trial issue dates with real dates at execution.

- **D40** records the [warm-up ruling](../records/OWNER-2026-12-14-ALLYES.md). The source labels the answer December 17. The trial uses the December 16 Git record date (e09ac128). The record describes the answer. It supplies no standalone verbatim quotation. PA-14 compares the two readings per minute. VT-18 compares gain with the 60-minute reading. Neither follows 0.120%.
- **D41** is an open request to reconcile V:91’s +0.20/−0.14 V and reference points under C6. Retain the current-rating constraint and all protection duties. No numeric connector guarantee is proposed.
- **D42** is an open verdict question. The 0.1% allocation comes from 0095fe1a and 30952573. D-V2-17 and C8 accept the modelled 0.120% within the complete stack. VT-23 and VT-26 still require the residual within 0.1% on both sweeps. A measured miss needs an explicit verdict before using a different acceptance rule.

## Staging and unresolved placement

G1 changes only the original indexes with their 51 PENDING removals. Use STEP6-PLAN’s one-removal schedule for the remaining rows. Keep the old LR definitions during G9 and use temporary, separately issued MC rows for the surviving silk, identity and package clauses of V §5. Their intended step 8 text is LR-32–41 here. Use MC-33 through MC-42 in G9 and replace their bodies with the same-ID cross-references shown in the draft at step 8. Keep MC-43 and MC-44 for G11. Never create a redirect to a different ID.

D33 applies to layouts routed after 2026-12-14, preserving the frozen AFE-1 and AFE-2 checks. Only AFE-3a has D34’s shared U101 filter exception. AFE-3b’s load-end filters remain open under D32.

D37 Q6a promotes [COMMON line 9](../records/COMMON-rules-draft.md) T1–T5 into LR-46 through LR-50 respectively. T0’s earlier 0603 0 Ω bridge permission is superseded by D33. Q6b’s 0.45 mm clearance remains in LR-10. D38 solver evidence lives in LR-45. Tiers apply to the AFE candidates and introduce no new x1 binding.

[Legacy pin map](../../../hardware/afe-proto/v2/kicad/design.py) line 96 still reverses the channel order relative to D35. It remains a historical discrepancy, outside this change. A §4’s calibration-only wording now includes the PA-8 top-tap exception and PA-9 checks. Due tap sampling is excluded during precision conversion. The 3.3 V reference at the Due pin remains distinct from the disconnected stock header.

The design pause still applies as recorded in D39. The technical checks marked in the drafts, instruction to confirm any AFE-3a loaded swing shortfall in D34, and x1 wording votes are outstanding. No comparison in this packet establishes electrical compliance.
