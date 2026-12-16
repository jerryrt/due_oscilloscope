# Step 6 execution plan · AFE requirements and V2 consolidation · rev 2

Baseline `5783b333` on `afe-j602-correction`. Revised after [Opus round 1](records/STEP6-PLAN-REVIEW-OPUS.md) and [Codex part B](records/CODEX2-REVIEW-SDRLINT-STEP6PLAN.md). Planning only. Written step 5 acceptance, owner decisions on open questions and a measured fit are still outstanding.
A = [afe.md](../afe.md), V = [afe-v2.md](../afe-v2.md), P = [afe-plan.md](../afe-plan.md), log = [afe-decisions.md](../afe-decisions.md). Line numbers refer to that baseline. Retain the section numbers and incoming anchors.
Use [PLAN §§2–5](PLAN.md), including rev 5, [INVENTORY](INVENTORY.md), [CAPFIT](CAPFIT.md), [DISPOSITION-V2 §§9–10](DISPOSITION-V2.md) and [STEP4-REPORT](STEP4-REPORT.md). D39 records the rulings and closures Q-A through Q-G and C1–C8 for **both AFE-3a and AFE-3b**. Use those dispositions wherever the historical drafts differ. Keep AFE-1/2 records and pinned inputs unchanged.

## Entry gates and review

1. Review this plan and any revision before execution. Inventory the old clauses first, beginning with every SC-11 occurrence and its evidence. Draft the full final shape in scratch space first. Run the fit trial below and prepare the proposed rows, children, destinations and redirect examples for step 5.
2. Wait for x1's **written yes** on all 21 bindings, exact text and scope, including all umbrella children, the two qualifications and Q13 option A. The group lists below partition the set into 5 PW + 8 MC + 8 LR. Every group still depends on the full yes. Resubmit changed bound wording or destinations.
3. **Lint green at `5783b333`, acceptance still outstanding.** Default and `--sdr` both exit 0. Keep SDR enforcement opt-in until explicitly authorised. Test SY-9 by “these rows of [afe.md]”, the full 21-ID expansion, “PW-2 where a rail is made”, separate PR-1 namespaces and x1’s connector/option substitutions.
   Keep the SY-10 “MC-1's standoff requirement” check through the merge to main. Per [x1’s request](records/X1-LINT-REQUEST-2026-12-16.md), remove it together with x1’s deletion of the redundant exception. No SDR edits in step 6.
4. Apply the decision gates below. A deferred test verdict does not hold a faithful transfer. Q9, D35 and J's order hold continue. No build, routing, design rounds, checker or gate changes. Q10 covered step 2 only. Step 6 grants no push, order or resumption authority.
5. For **each group including 6b**, Opus and Codex independently read the parent, proposed diff, evidence, clause table and test results. Round 1 inventories missing clauses and conflicts. Round 2 checks the responses and independently reconstructs the cross-file mappings. Round 3 reruns the gates on the final candidate and records both verdicts. Hold on blockers. Re-review substantive approval edits.
6. Record each finding, response, round, verdict and decider in the owner note. Each reviewer marks questions “changes the outcome” or “confirmation only”. Close only unanimous confirmation items with the exact ruling or proof neither answer matters. Relay reserved issues and unresolved round-three disputes without an applicable written rule. No vote changes a limit.

## What each commit must prove

Use one commit per group in the order below. If review requires a smaller cut, repeat the whole proof per commit and keep coupled moves atomic. The estimates are **final A bytes in decimal kB** and author hours, excluding reviews and waits. Size estimates exclude log, TSV and baseline copies. They are budgets to test, not measured fits.

Commit one UTF-8 TSV per change under `docs/afe-cleanup/records/STEP6-G<group>[-part].tsv` (use G6b for the last). Reference its path, row count, residual count and reviewers in the commit body, with a short condition/obligation summary. The TSV is the full table. Use one physical line per clause, escaping embedded tabs and line breaks.
Use these columns in order, beginning with the stable baseline key (5783b333/path/line/ID/cell/ordinal), parent SHA and current old locator, verbatim fragment, kind, actor and applicability, disposition, candidate path/line/ID/field, preserved meaning, authority/evidence locator, comparison result, reviewer sign-offs. For earlier moves cite their TSV key and current destination. Do not use shifting line numbers alone.
Cover each condition, obligation, permission, exclusion, explicit non-requirement, derivation, measurement and provenance item, including prose, captions, footnotes, all V columns, Covers and repeated clauses. The following A:188 excerpt illustrates the mapping. Supply actual candidate lines before review.

| Old locator and fragment | Kind and applicability | Destination and preserved meaning | Evidence and check |
|---|---|---|---|
| A:188 AW-3.1 “at least 7 MHz” | floor, AWG only | A §8 AW-3 requirement, ≥7 MHz unfiltered | D31, D36. Reject inherited 8 MHz |
| A:188 AW-3.2 “not shaped” | exclusion at 1.6 Msym/s | A §8 AW-3 requirement, pattern unchanged | compare both signal and rate |
| A:188 AW-3.3 “not a requirement” | no full-scale 10 MHz sine slew duty | A §8 AW-10 requirement, DAC edge × gain only | D13, retain about 6 V/µs and *(check)* |
| A:188 AW-3.4 “not attenuated” | images | A §8 AW-10, host oversampling up to 1.39 M updates/s | trace 100 kHz, 1 Msps and 19 dB to cited derivation |

- Inventory the old clauses **before** drafting. A reviewer independently numbers them, joins old to new in both directions and signs each line. Preserve actor, must/may, polarity, quantifier, units, tolerance, bound direction, test point, supply state, exception and verification. Explain many-to-one merges. Require a D and exact displaced text for supersession or withdrawal. Reject unmatched old clauses and unsupported new obligations.
- Run a scratch comparison per mapped clause for every number, unit, ID and `*(check)*`, including ranges and signs. Report residuals and their destinations, including obsolete figures in evidence. No unexplained differences. Human review checks meaning, especially negation. Never satisfy the comparison by pointing a live duty only at history.
- Keep live requirement clauses in A. Preserve the actor without historical attribution in requirement text. For L4 use **client** for the project owner, defined once in A §1. Trace hand fitting and purchasing to D8/D10, order authority and checks to D35, and approval authority to D39 and original A:264. D27 concerns component preference only.
- Include exact role wording in x1’s packet. MC-1 says “The shield rests on the stacking sockets alone, with no mounting hole and no standoff.” Keep the historical amendment in evidence. MC-4 checks continuity on “the client’s boards” before ordering. MC-12 says “the client decides each proposed relaxation” and names the client’s hand-fitted purchases. Keep the contractor’s duties separate. Apply the same term to MC-8 and the dispute rule.
- For measured facts, keep a single sourced holding paragraph/table in A §4 through step 6. Record both its actual location and the planned `docs/hardware.md` heading. In step 7 join the same clause keys to actual destination lines and verify links before replacing the holding text. Keep derivations distinct from measurements. Process details stay reachable until step 9.
- Use one physical row with four nonempty cells, `id | requirement | source | status`. Put the deciding ID or evidence in source. Preserve VT coverage there or in the test text. Use `live`, `umbrella: ID, ID` with every child named, or the exact PLAN §2.2 status. Keep the binding duty in the parent. L7 requires a matching reverse status for every Supersedes target. Cite an existing disposition as source when restating its effect. Never rewrite a frozen log status or introduce an unmatched supersession. Issue new IDs monotonically per prefix at the **end** of `docs/afe-ids.txt`, after all `# SDR` comments and prior appends, in the same commit. Check the high-water mark again before each split. Never recycle withdrawn IDs or add a new ID to PENDING.

### Where removed text goes

1. **Recorded decisions, authority and superseded clauses.** Cite the existing D ID in source. Copy its exact relevant field verbatim into the TSV evidence column with log locator. Preserve displaced wording, date and authority in the TSV. Never expand or correct an old D in place.
2. **Existing calculations, component comparisons and provenance.** Link the source cell to a tracked file, e.g. `[range study](../hardware/afe-proto/v2/sim/scope/range5v.md)`. Give its commit, line or data key in the TSV. Verify every number and assumption there. Use the pinned original for historical wording. For every instruction below to log a reason or derivation, use the first complete destination in this sequence. Never edit an old Why.
3. **Unresolved provenance with no complete destination.** Append a D40+ proposal for the missing evidence and its five-field ledger issuance together. Preserve the source fragment and date in Why/Source and the TSV. Never infer an approval, a speaker or a new limit. If the missing authority governs a live duty, stop and obtain it. Use a real ruling entry only on evidence.
4. **Measurements and process.** Follow the §4 holding procedure above. Map process duties explicitly to their active A or P location and eventual step 9 destination. Historical comparisons alone may end in evidence.

Example L3 entry for a provenance inquiry. Substitute the actual next ID, proposal date, scope and source. The example creates no decision or requirement change.

```md
### D40

| ID | Question | Decision | Affects |
|---|---|---|---|
| D40 | Can the original allocation be attributed directly? | Open provenance inquiry. No ruling recorded here. | SC-7 |

| Field | Value |
|---|---|
| Date | 2026-12-16 (proposal) |
| By | not recorded |
| Kind | proposal |
| Status | open |
| Supersedes | — |
| Owner's words | not recorded |
| Why | The allocation is dated 2026-11-11. No direct quotation is established. |
| Need | not stated |
| Floor | not stated |
| Margin | 0.1% fit allocation |
| Source | A:164 at 5783b333, 0095fe1a and 30952573 |
```

L10 requires the old log as a byte prefix, including its final newline. L5 applies the same rule to the ledger. Append, for example, `D40 | issued | docs/afe-decisions.md | 2026-12-16 | provenance inquiry`. Refresh both baseline files. An open provenance question never makes the requirement pending.

## Ordered migration

“Remove” below means delete exactly those lines from `hardware/afe-proto/tests/docs/PENDING` in that commit. Ranges are inclusive. The estimates cover all 98 A requirements, including the 13 held LR rows, and V's 12 issued requirements. The current lint counter confirms CAPFIT's 48 A and 19 V candidates, counting V's amendment cell rather than its explanation. Recount after drafting.
Starting with 170 staging lines, expect 119, 119, 114, 103, 99, 90, 79, 65, 50, 28, 23, 22 and 21 after groups 1–12 and 6b respectively. Compare exact sets as well as counts.
**Deviation from PLAN §5’s 3–5 days.** Allow 7–10 author-days at eight hours/day. The groups total 38.5–54 h. Add 12–18 h for CAPFIT §6’s 36 dated rows (roughly 50 clauses), plus 5–8 h for integrated trials and reconciliation. Track every source commit, existing field, evidence link or new inquiry and outstanding attribution. Reconcile all 36 rows before exit. Inventory LR and PW-6 now, preserving staged text. Reviews (up to 78 reviewer passes), x1 and owner waits are additional.

**V handoff rule.** For every V2-n or VT-20…22 listed for removal, move its one definition to A under the same ID, leave a four-cell redirect in V and remove any corresponding §2 repetition together. Place the rule with its subject, use cross-references for shared obligations. Keep each of the seven summary lines and four VT amendments byte-exact until its move. Separate legacy and migrated tables with a blank line and their own headers while they coexist. Remove consumed amendment text in the same diff, preserving navigation and a clear pointer. Never leave a second definition or a redirect to a missing target.

**Single removal schedule.** Only the assigned group consumes a V source. A later consumer cites the migrated ID and original TSV key. An earlier consumer cites the still-live V text and deciding D. Move captions with their last rows, retaining anchors.
- G1 takes V:168–189. G2 takes the scope/precedence text V:1–8 and V:13,26–30. G9 takes the version/cost evidence V:8–11,32–45. Split V:8 at the sentence boundary.
- G3 takes V:25,57,80. G4 takes V:63–71,73,77–79,132. G5 takes V:74–75,130. G6 takes V:22,87–88,90,92–95,133. G7 takes V:23–24,56,97–124.
- G8 takes V:17,51,76,89,91,131. G9 also takes V:18–21,52–55,134–136,140–154. G10 takes V:81,160–166. G12 takes V:72. G6b finishes navigation and table shells.
- G4 alone removes V:78 into the SC centring row and V:132 into SC-7. G6 alone removes V:92 into AW-7 and V:22 into V2-6. G11 reads the two migrated offset rows. G8 alone removes V:89/91 into PW-3/PR-4. G5 alone removes V:130 into DF-3.

### 1 · §16 Decisions for the owner and V §7 Decisions for the owner

**Remove D1–D33 and D-V2-1 through D-V2-18** (51). No additional x1 bindings. About 2.7 kB in A, 1.8 kB in V, 2–3 h.
Compare the 51 source rows bytewise with snapshots and log, including D29’s shape. Replace the tables at A:355–389 and V:170–189 with four-column indexes in the same commit as the 51 removals. “Both indexes” means A §16’s 33 D redirects and V §7’s 18 D-V2 redirects. Keep both through and after 6b. D34–D39 already live in the uncapped log.
Use this header and separator for each index and every migrated requirement table. The link uses the rendered lowercase fragment for L8. The status keeps exact ID case for L5/L6. Put each example in its respective file.

```md
| id | requirement | source | status |
|---|---|---|---|
| D1 | [Decision](afe-decisions.md#d1) | D1 | moved to afe-decisions.md#D1 |
| D-V2-1 | [Decision](afe-decisions.md#d-v2-1) | D-V2-1 | moved to afe-decisions.md#D-V2-1 |
```

### 2 · §1 How this document set is organised · §2 Requirement IDs · §3 Scope and phasing · §4 The Due as measured

**Remove none.** No additional x1 bindings. About 2.8 kB after step 7, 2–3 h.
A:1–11 keeps the instrument purpose, two capture modes, phase scope and build-plan link in the lead. Update §§1–3’s file map, check convention, prefix guide, contractor duties and one-PCB phasing with unfitted footprints. No over-cap requirement here.
V:1–8 through “by requirement ID” becomes A’s scope and precedence note. A governs both boards once folded. During migration V:7’s amendment precedence remains for unconsumed rows only. Record V:13’s dates in evidence. V:26–30 becomes a live §3 duty to replace arithmetic estimates with design figures, identify assumptions and refer conflicts to the client. The published limit holds until a ruling.
Extract A:81 into proposed SC-13 (D35), CH1=A0 and CH2=A1 in every mode. Record `hardware/afe-proto/v2/kicad/design.py:96` assigning CH1=A1 and CH2=A0 as historical conflicting evidence only. Do not fix the design. Keep §4 board data, loop measurements, gaps, records, conditions and closure tests for step 7. Retain VIN+ uncertainty and DF-1’s sign check.
Resolve A:81’s blanket calibration-only language by stating PA-8’s specific exceptions (A:216, V:108). Reserve A2–A9 for ladder use, no other ADC channels. Separate calibration reads from the top tap’s stopped-capture DC bracketing and optional third-channel streaming at reduced rate. No insertion into an active two-channel sequence or Due reads during precision conversion. Preserve PA-9’s checks between calibrations. G7 and MC-9 reference this allocation. Align P:210 in G12.

### 3 · §5 Capture modes

**Remove SM-3, SM-6, SM-7, SM-8 and V2-9.** No additional x1 bindings. About 2.4 kB, 2–3 h.
- SM-3 splits into the two modes on one wide path and SM-9 for real-time aliasing, host limitations and display/document warnings. Keep G1 proof, 8 MHz floor at the ADC pin, no extra filtering and no need above 10 MHz. D3/D13/D20 carry the rationale. D18 retires the other range.
- SM-6 keeps hardware differential capture and the undemonstrated equivalent-time alternative. Move skew reasoning to the log. SM-7 retains template, unknown-pattern and rate-pair limits, links the host rule and sends measured timing to §4. SM-8 keeps cable verification.
- G3 folds V:25,57,80. V2-9 keeps the cheapest compliant part rule, no premium for unasked margin, and the 10 MHz ceiling via SM-3, SC-9 and AW-3 (D13). AN-1’s phase margin still applies. Preserve the ±5 V PAM derivation and its unmeasured status. Remove the SC-11 comparison. SM-6 cites D39 Q-B and retained V:130 until G5 transfers its hardware-mode clause to DF-3.

### 4 · §6 Scope input (CH1 to A0, CH2 to A1)

**Remove SC-1–10 and SC-12. Hold SC-11 and V:72 for group 12.** No additional x1 bindings. About 4.8 kB, 4–5 h.
- Fold V:63–71,73,77–79,132 and prepare SC-2 for V2-6. Leave V:22 intact until G6. SC-2 keeps ±5 V usable to ±6 V, AREF corners and ≥80 mV each side. Keep SC-4's step and occupancy. Move margin calculations to D-V2-17 evidence. SC-3 keeps compensated 1 MΩ nominal within 1% plus spread. Put REF3030E centring, sink and accuracy conditions in a new SC row (D-V2-9 and D-V2-10). Move design values to reasons.
- SC-5 combines lead-ins, retains calibration and explicit no-anti-alias warning. Split SC-6 into 0.2 mV rms over the full stage bandwidth with proof and the sampling-capacitor integration method without a 10 MHz cutoff (D17). Comparisons go to reasons.
- Split SC-7 into ±0.5% of reading ±5 mV after calibration over ≥1024 samples, D26 stacking/reporting and fit/recalibration. Preserve the 0.1% allocation and documented 0.120% overrun within the whole stack (D-V2-17, D39 C8). VT-12 tightens 10 K if needed. Never widen SC-7 by editing. G4 removes V:132 once. PA-3, EN-1, VT-12 and VT-23 consume SC-7 and its evidence thereafter.
- SC-8 keeps 5.5% before calibration (D19) and matching. Split SC-9 into ≤2 LSB at both rates through 10 MHz including AWG coupling, and dual sharing subject to VT-10 with fallback. Move model estimates to reasons. Keep SC-1, SC-10 and SC-12 including full-scale slew proof. Carry single-range wording into all downstream tests.

### 5 · §7 Differential mode

**Remove DF-1–4.** No additional x1 bindings. About 1.9 kB, 1.5–2 h.
Fold V:74–75,130. Point SM-6 to DF-3 and D39 Q-B. Preserve DF-1 sign, mode and host correction. Split DF-2 into PGA ranges ±5/±10 V at ≤4/7.5 mV per code respectively and per-pin/common-mode constraints with documentation. Keep the final-divider headroom check open (D39 C5). Split DF-3 into source matching, before-calibration 25 dB DC and 18 dB at 10 kHz including SM-6, and after-calibration 42 dB DC through 10 K. Retire 44 dB and the obsolete resistor premise (D15/D19). Trim DF-4 to the remaining ±0.5% ±1 code with averaging, bandwidth and noise. D18 accounts for all narrow-range removals.

### 6 · §8 AWG output (one channel, single-ended, from DAC0)

**Remove AW-1–8 and V2-6.** No additional x1 bindings. About 3.8 kB, 3–4 h.
- Fold V:22,87–88,90,92–95,133. Move V2-6 here with links to SC-2 and AW-1. Keep V:89,91 authoritative for short and fault constraints until group 8. Split AW-1 into the hardware guarantee ±1.5 V high impedance and ±0.75 V into 50 Ω over tolerances and AREF 3.20–3.30 V, and actual calibrated board reach under the short constraint. V:95’s typical reach, saturation assumptions, compression and clipping corners go to AW-1 source evidence in `hardware/afe-proto/v2/sim/awg/` (`reach.py`, `raw/reach.json`, `design.md`) and pinned V:95. No added guarantee. AW-2 ≤1.5 mV/code (D39 C3).
- Split AW-3 as in the table, retain host gain correction, D31's 7 MHz floor and D36. AW-9 stays withdrawn. AW-4 keeps 50 Ω ±1% Basic combination, loads, short rating and accuracy correction. Split loaded accuracy if needed. Reference PW-3 for the short. D-V2-4 remains open and unneeded.
- Keep AW-5. Split AW-6 into added 0.3 mV rms with quiet-source test and total/DAC reporting without guarantee (D22). AW-7 retains calibrated accuracy and REF3030E offset, drops obsolete window reasoning to D-V2-12. AW-8 keeps reset/boot inside rails, about −2.02 to +3.41 V, recovery and warning (D39 Q-G). Send measured reset traces to §4.

### 7 · §9 Phase 3: a precision reference and a slow precision ADC

**Remove PA-1–9, V2-7 and V2-8.** No additional x1 bindings. About 7.2 kB, 6–8 h. Apply Q1 below. Q2 does not hold this transfer.
- Fold V:23–24,56,97–124. Use G4’s SC-7 mapping for the fit. Record V:106’s freed Due pin in the TSV as hardware evidence at pinned V:106. Spell it “digital pin 40” in A to avoid a false D40 decision citation. PA-1/2 and V2-8 separate DC-only ratiometric ADS1115, 15-bit single-ended budget, supply, range, bus and REF3030E accuracy. Preserve D15's part choice without claiming the original evidence was supplied. V2-7 excludes analog switches.
- PA-3 targets seven rows for one IC/internal mux, BNC tee sensing after termination, coverage and extrapolation at both ends (about 37% window, 30% commanded), ≥256 points/channel on the 1024-point staircase, device sequencing, warm-up and mutual exclusions. Keep no playback during calibration and no Due tap sampling during precision conversion. Keep edge-header bus options and no SPI0. Timing and residual arithmetic go to D21/D23 evidence.
- PA-4 targets three or more rows for one jumper action with the tee at every calibration, passive safety in default, fitted and every wrong position, and ratio reconstruction with loaded-node and resistor-drop conditions. Preserve the full −1.68 to +2.23 V window, session drift and VT-21/22. D25 and D-V2-5/14 replace the switch and direct sense.
- Preserve PA-5/6. Split PA-7 into unfitted AREF route and continuity/rework prerequisite (D6), PA-8 into top-tap connection and before/after DC interpolation versus third-channel streaming. Split PA-9 into six Basic 1% taps, two measured checks and remaining roles/re-read duties. AIN0 reference, AIN1 check tap, AIN2 sense and AIN3 matched bottom with AIN2−AIN3. Preserve the distinction between reference anchor and ladder checks (D-V2-13/14). Retain flatness verification outside DC calibration.

### 8 · §10 Protection, power and environment

**Remove PR-1–4, PW-1–7, CA-1, EN-1 and V2-1.** x1 must accept PW-1, PW-2, PW-4, PW-5, PW-6 in A, including “PW-2 where a rail is made”. About 6.5 kB, 4–6 h.
- Fold V:17,51,76,89,91,131. Take PW-3 and PR-4 from V:89 and V:91 here. EN-1 cites G4’s SC-7 and D39 Q-C. PR-1 keeps simultaneous ±12 V powered and unpowered. Move clamp arithmetic to reasons. Keep PR-2/3. Split PR-4 into termination and documented supply-pin-limited survival ≥10 s, then fault containment through ±5 V, back-feed, clamp/allowance, 450 mA and PW-3 distinction. Reconcile reference points before publishing numbers.
- Split PW-1 into 5V-only supply with microamp sensing and current budgets (100/450 mA, 400 mA target). PW-2 retains “rail is made”, ripple ≤20 mV and noise allocation, with separate switching-frequency and residue proof. Divide V2-1 between shared negative rail and both-load protection/coupling (PR-2, SC-9, AW-6, VT-20).
- PW-3 replaces 30 mA with indefinite short inside every rating, no limiter, exempt only from 100 mA (D-V2-7/12). Log derived currents. Keep PW-4/5 and PW-7 settling and invalid-reading flag. PW-6 **verbatim requirement cell** with only its ledger L2/L4 exception until Q6. CA-1 drops dates, retains conditional trimmers. EN-1 keeps 15–35 °C, 0.34% over 20 K, 3 mV offset, Due exclusion and 10 K subject to VT-12 (D19/D39).

### 9 · §11 Construction and §11.1 Layout and routing

**Remove MC-1, MC-3–12, V2-2 through V2-5. Remove no LR entries.** About 6.2 kB for construction plus 0.9 kB eventual LR redirects, 5–7 h.
- x1 must accept MC-1, MC-3, MC-4, MC-5, MC-6, MC-9, MC-10, MC-12 in A. Settle X6 in writing. Keep “no standoff” in MC-1 and establish what “MC-1's standoff requirement” excludes on x1. Split MC-1 into headers and pin access, outline, band contents and mechanical support/overhang. Preserve no mounting hole and the bottom plane.
- MC-6 separates licensing/provenance if trimming dates cannot fit. MC-8 trims history, keeps connector geometry, cable and hand fitting (D8). Keep MC-3–5,7,9–11. Fold V:18–21,52–55,134–136. V2-5 separates labelled calibration-only wiring and measured host verification/removal. Preserve normal-use exclusions and MC-11 footprint options under V2-7. MC-8 uses “client” for hand soldering.
- MC-12 targets seven rows covering type-count trade and owner authority, Basic versus Extended preference (D27), area, assembly and stock, hand pricing, cost and batches/reuse including Phase 3. V2-2 separates dual-only packages (≤2 types) from spare-half and worst-rail ratings. V2-3 separates all-Basic passives from dated LCSC evidence. Keep precision IC qualifications. V2-4 retains per-block domestic reporting. Keep $37.0–37.4 at 20 and $31.5–31.7 at 100 live. Put the proposed target in a distinct child marked `pending D-V2-1`.
- G9 maps V:8–11,37–45 to MC-12/V2-4 source evidence at `hardware/afe-proto/whatif/bom.md` and pinned V §1. Keep the seven block costs, currency, fees, quantities, comparison basis, price date and recheck condition. Cross-link the corresponding changes to V2-1 through V2-8.
- x1 must also accept LR-1, LR-2, LR-4, LR-9, LR-10, LR-11, LR-13, LR-14 via future A redirects to `afe-rules.md`, including LR-1/11 umbrellas. **Leave §11.1 byte-identical in step 6.** Stage the redirect map in the review only. LR-12 stays checker-only.
- All 13 LR rows exceed the cap. Queue for step 8 only. Split LR-1 plane/hops/bridges/stitching/table, LR-2 paths/zones, LR-3 copper/guarding, LR-4 inverting node/decoupling/output, LR-7 DAC/BNC, LR-8 Kelvin/grouping, LR-9 digital/static, LR-10 DRC/widths, LR-11 blocks/designators/test points/bands/labels/connectors and LR-13 geometry/exceptions. Trim LR-5 model rationale, LR-6 example values and LR-14 dates. Split supply/returns and top/bottom if still over.
- G9 transfers V §5 (140–154) **before** removal. Carry shared-rail scope branches in V2-1 with LR-6 and VT-20 references. Keep VT-19 and the applicable LR checks. Outside §11.1 add live four-cell rows in a temporary A §11 subsection using next free MC IDs, outside x1’s bound set. Use short rows with cross-references for existing duties.
- Preserve the allowed silk list, no QR or flow arrows, pin/polarity and test-point markings, common BNC label offset and per-revision interactive HTML BOM, assembly PDF and BOM. Explicitly give D30(1c)/D37 precedence over staged LR-11’s obsolete keys and 0.25 mm rule. Apply 0.15 mm both ways without keys.
- Retain identity, serial, JLC marker and calibration-key duties (D29, D-V2-18). Record AFE-2-specific text and dimensions as historical. In step 8 move layout obligations to common/board rules and retain the temporary IDs as references to the new rules. Add LR-11’s reverse status then. No LR edits in step 6.

### 10 · §12 Verification

**Remove VT-1–8, VT-10–19, VT-20–22 and VT-23.** No additional x1 bindings. About 6.8 kB, 4–5 h.
Preserve uncertainty, instrument loans and simulation fallback. Keep Covers including the informational VT-7, the VT-9 gap and current meanings after `d2e24b60`. VT-8 moves pulse-skipping rationale to the log. VT-19 splits extraction/re-simulation from sign-off/render review if needed. Name actual layout rows, skipping LR-12.
Fold V:81,160–166. VT-20 rail coupling both ways, VT-21 meter comparison with three refits and VT-22 passive safety plus wrong-state detection move intact. Amend VT-6 short temperature, VT-12 threshold and VT-10 board coupling/reference impedance (split from base test). Move VT-23 **with its limit unchanged**. Keep each channel’s post-fit residual within SC-7’s 0.1% allocation, the full sweep and ≤10 mV steps. Split out the last 0.3 V near the common-mode limit, at measured +3.3 V_A and 0.1 V lower, retaining the same limit and reporting any step with its rail. Log the datasheet rationale. VT-15 uses ±5 V only with no pass limit. Pair VT-18 with PA-3. Retain other tests, removing obsolete switch assumptions without dropping offset cases.

### 11 · §13 Analysis the contractor must demonstrate · §14 Deliverables and process · §15 Out of scope

**Remove AN-1–5.** No additional x1 bindings. About 2.1 kB, 2–3 h. No existing over-cap rows.
Keep stability, settling, load, drift and noise proof. Reconcile AN-4's 3.3 V reference premise through G4’s centring row and G6’s AW-7 (original V:78,92) and AN-5 with one range. Turn §14 deliverables, before-assembly gates and after-test reviews into explicit rows. Give §15 exclusions their own rows, including no switching, AC coupling, differential AWG, added filtering or firmware/host delivery. Preserve Phase 3 and client responsibilities. Use next appropriate AN, MC or subject IDs after ledger review. No invented prefix or new obligation.

### 12 · Close §6 SC-11 and cross-references

**Remove SC-11.** No additional x1 bindings. About 0.1 kB, 1–2 h. Depends on groups 1, 3, 4, 10 and 11.
D18 removed the range. Keep the prohibition in SC-2/V2-6. Complete the preflight inventory against A:168, D1/D18 and pinned evidence. Keep literal SC-11 provenance in the TSV. New log text must cite D18 and the original locator A:168 instead. Even pre-retirement appends fall outside START’s historical exemption.
Remove V:72, record freed digital pins 38 and 39 as hardware labels and verify A:139,151,319,348 were cleared. Correct P:57,76,209,234 including range endpoints. Remove the instruction to fit and reset-select the ±1.25 V stage at P:141 and its round-1 acceptance condition at P:147–149. Retain the ±5 V level-band, noise and bandwidth tests. Reconcile P:210 with SC-13/PA-8. Leave wider P work for step 9. If these narrow corrections cannot land, hold G12 and 6b.
Scan all L6 inputs and new log entries first. Keep exact historical rows at START. Append the five-field withdrawal at ledger EOF once, retain issuance and replace the definition by a short `withdrawn (D18)` row. Never reuse the number. Check L5 and L6 together.

### 6b · V becomes a redirect file

**Remove only `file docs/afe-v2.md`.** No additional x1 bindings. About 3 kB in V, 2–3 h. Require every V clause mapped, including §5's step 8 handoff.
Before clearing the file flag, normalise **every surviving V table** to G1’s four-column header and separator. Preserve original section anchors. Verify the following replacements before removing the last table shells.
- V:15’s Rule table and §2 repetitions leave nine V2 redirects with no duplicate summary.
- V §6’s Test/Covers table leaves three VT redirects. Transfer Covers into A and remove all four amendment rows in G10.
- V §7’s Decision/Recommendation table retains G1’s 18 log redirects. Reject any leftover three-column header.

For each moved requirement put an explicit lowercase target in A’s source cell, e.g. `<a id="v2-1"></a>D39` with the actual authority. In V use `| V2-1 | [Rule](afe.md#v2-1) | D39 | moved to afe.md#V2-1 |` and the same pattern for VT-20…22. Create targets as each row moves. Test links in the rendered files as well as L6/L8.
Keep A §16 and V §7 intact, link amendment topics to their A sections and identify the pinned historical text. Confirm 13 LR IDs and eight file entries remain in PENDING. Reconcile any intervening step 5 removals without restoring entries.

## Fit, verification and exit

- Start at 99,019 bytes in A. CAPFIT's 35.8 kB low and 59.7 kB mid projections precede V's estimated 5–13 kB and actual redirect text. Count real UTF-8 bytes including headers, links, newlines, 33 D redirects, PW-6 and children. The initial 48.1 kB final estimate is optimistic. Reprice links, source anchors, temporary silk rows and any extra splits. Expect roughly 66 kB at step 6 exit with Due facts and full LR text still present. CAPFIT’s mid case with V reaches 65–73 kB even after the moves. Measure current and projected final files separately after each group. Simulate step 7 replacing §4 facts with links and step 8 replacing all 13 LR rows with redirects. Reserve actual bytes for both.
- Trial the exact final draft with `wc -c` and the lint's Unicode character and sentence counts, including all new rows. If the final projection exceeds 60,000 bytes, move genuine history/derivations, remove repetition and repeat review. Splitting alone can increase bytes. Never cut a condition for fit. Keep `file docs/afe.md` staged through steps 7 and 8 until both trial and actual file pass. Check V against its merge-base size at 6b. Step 7 needs a separate hardware.md fit trial or reviewed exception because it already occupies its 38,505-byte baseline. P also starts 79 bytes over its current ratchet.
- Every commit must shrink or preserve PENDING. Refresh each changed live ledger, log or staging copy in `hardware/afe-proto/tests/docs/baseline/` together, and preserve prior log/ledger bytes as exact prefixes. Verify working tree and HEAD pairs and merge-base with `origin/main`. Check all protected edges since `80f9ef8a`, including both merge parents where applicable. Merge commit only, never rebase or squash. If history is rewritten, review and verify the equivalent snapshot before re-pointing START. Changing it removes old protection and changes historical citation eligibility.
- Before and after each commit run default `python3 hardware/afe-proto/tests/docs/test_afe_docs.py` and the exact x1 command in STEP4-REPORT. Require zero findings. L1–4 apply immediately to migrated/new rows, with file caps staged and PW-6 scoped. L5–10 remain global on the full run. Verify issuance, redirects, binding scope, supersession both ways, open pending decisions, links, pinned digests, package sources and history. Never use filtered output alone.
- Run document pytest and the container event tier on changed paths, then the commit tier per PLAN §4. Preserve frozen equivalence for both boards, LED package, gate pieces/table, tier registration, report tests and x1 suites. Record commands, exit codes, test counts, byte counts, outstanding checks and reviewer sign-offs. Stop before the next group on any failure. A bad committed transition stays visible under later commits, so rehearse the proposed edge in disposable history first.
- Rev 2 rehearsal at `5783b333` passed default and SDR lint in memory with the example proposal and issuance, 51 decision redirects and all three final V tables using 12 placeholder targets in A. Invalid Kind, altered log prefix, legacy header, uppercase link fragment and lowercase status ID triggered L3, L10, L1, L8 and L6 respectively. This checks structure only. Repeat on actual text and committed transitions.
- Exit only after comparing all old clause keys, the final ID/redirect matrix, x1's accepted text and remaining staging set. Hand measured facts to step 7, LR work to step 8 and process work to step 9. Whole-set review and owner approval remain steps 10–11.

## Owner questions and risks

The marks below are from the two round-1 reviews. Relay every split and every unruled reserved change with both positions. Distinguish a proposed change from copying the current rule. No answer is inferred from silence. Trace failed limits before a workaround.

1. **Warm-up, PA-3 and VT-18.** Opus **confirmation only**, Codex **changes the outcome**. May we preserve one third of the original 0.1% allocation as the two warm-up thresholds, independent of the modelled overrun? **Recommend yes.** A:211,322 and D21 distinguish tap comparison drift per minute from gain deviation relative to the 60-minute reading. Keep the exact fraction (about 0.0333% per minute and 0.0333% respectively), die slope, fallback, repeat triggers and three-board protocol. D39’s final note leaves the replacement unresolved. Retain the relative wording with *(check)* pending the reply. Require a ruling before substituting a new criterion in either group.
2. **VT-23 verdict, after step 6.** Opus and Codex both marked **changes the outcome**. If measured residual exceeds 0.1%, should we report the miss against that allocation and judge overall accuracy on the complete SC-7 stack? **Recommend yes**, consistent with C8. Relay before applying that verdict. Step 6 carries the existing test limit unchanged and grants no waiver.
   - A:164 set the tee plus AWG-sense allocation on 2026-11-11 without a dedicated D. Commit `0095fe1a` records 0.1% on ±5 V and `30952573` extended it to both ranges. This is a budget margin inside SC-7’s ±0.5% of reading ±5 mV accuracy requirement for the mean of ≥1024 samples. No direct owner quotation for this allocation is recorded.
   - A:324 and V:104,132,166 distinguish the test from the prediction. Extrapolation gives 6.01 mV or 0.120% of 5 V under the worst INL model *(check)*. D-V2-17 and D39 C8 accept this design overrun. Under D26 the gain stack is 0.453% tracking (0.047 percentage points spare) or 0.324% independent RSS, with offset 2.87/3.60 mV. Keep the 0.627% plain sum as information. No measured pass follows from the model.
   - Opus favoured reporting the allocation and judging the stack. Codex cautioned against an automatic measured waiver. Keep both rail sweeps and require the explicit answer for a measured miss.
3. **PR-4 voltage reference.** Opus **confirmation only**, Codex **changes the outcome**. If the study cannot reconcile V:91, may +0.20/−0.14 V be stated as absolute connector guarantees? **Recommend no.** A:238’s former ±1.8 V depended on a different output. V:91 gives derived levels at 35/33 mA with unresolved references. D-V2-12 and D39 C6 preserve supply-pin rating as the governing constraint. Retain that rule and *(check)* in G8. Require evidence of polarity, operating state and reference and a ruling before changing the guarantee.
4. **Analysis scope.** Opus and Codex both marked **confirmation only**. Delete AN-4 and PW-7 duties because the mid-rail network disappeared? **Recommend no.** Close because D39 C7 changes the offset source and leaves A:334’s drift proof and A:245’s readiness duty in force. Keep applicable drift checks, settling and invalid-reading flags. Escalate any actual scope change.
5. **PW-6 / cleanup Q6, deferred.** Opus **confirmation only**, Codex **changes the outcome**. Lower the blanket minimum from 4.50 to 4.40 V? **Recommend no.** A:244 uses 3.20 V plus 1.30 V worst-case dropout. A lower input requires evidence of ≥3.20 V on the Due’s 3.3 V pin and continued SC-2 compliance. D39 Q6 preserves the text. Relay separately with the evidence. G8 proceeds verbatim under its existing exception.

Do not reopen the recorded Q-A through Q-G or C1–C8 dispositions. Any new scope, limit or safety/cost trade needs a separate yes/no recommendation. A passing lint cannot establish semantic equivalence or resolve historical VT meanings.
