# Independent accuracy review — `fa1fa091`

**Verdict: BLOCKING.** The fit trial is reproducible, the principal D39 limits are correctly incorporated, and the clause inventory is substantial. Several rewritten requirements nevertheless change meaning. I would correct these before sending the wording for x1 acceptance.

I reviewed all 16 sections, including all 21 bound IDs, the specified sensitive rows and their split children. References below use **A** = `docs/afe.md`, **V** = `docs/afe-v2.md`, **F** = `step6-prep/afe-draft.md`, **R** = `step6-prep/rules-draft.md`.

## 1. Blocking findings

| Finding | Evidence | Required correction |
|---|---|---|
| **B1 — PR-1 loses clamp verification** | V:76, DISPOSITION S8 → F:165 | Restore the obligation to show where the input clamps and demonstrate that clamp leakage and capacitance remain within SC-7 and SC-3 compensation. The draft preserves survival but omits this proof. `moved-out.md:47` accounts only for the calculated currents. |
| **B2 — MC-10 narrows the jumper prohibition** | A:262, V:136 → F:204, TSV:56 | The original excludes **every loopback jumper**, giving DAC0–A0 as an example. The draft prohibits only that particular pairing. Restore the general exclusion, retaining the narrowly authorised calibration exception. |
| **B3 — MC-12 weakens the component-selection rule** | A:264, D27 → F:209, TSV:65–66 | For Extended parts, the original requires exhausting suitable existing-type combinations before adding a type. The draft makes this merely a preference. D27 reverses the priority for Basic parts only. |
| **B4 — MC-12 weakens the assembly-cost objective** | A:264, D10 → F:211, TSV:70 | “Lowest cost” becomes “low-cost”. A more expensive compliant assembly choice can satisfy the latter. Restore minimisation. |
| **B5 — LR-1 loses the universal bottom-trace constraint** | A:276 → R:11–13, TSV:138–139 | The original defines **every bottom trace** as a two-via hop. LR-15 specifies how to implement unavoidable crossings, leaving other bottom traces insufficiently constrained. Restore the universal rule. |
| **B6 — LR-4 changes the capacitance proof** | A:279 → R:31, TSV:172–174 | The draft specifies measured and extracted **lengths**. The original requires establishing the total capacitance budget, measuring the Due-side trace, extracting the shield trace and rerunning the simulation with them. Length alone does not establish their electrical contribution. |
| **B7 — LR-11 weakens the silk prohibition** | A:286, D30 → R:55, TSV:216 | “No arrows” becomes “no flow arrows”. Preserve the prohibition on arrows, arrowheads and leader lines, including where signal direction is ambiguous. |
| **B8 — LR-11 expands the test-point obligation** | A:286 → R:60, TSV:208 | “Each channel’s ADC pin” becomes “each ADC pin”. This potentially includes ladder and other ADC inputs. Restore the original channel qualification. |
| **B9 — D30 documentation-package duty weakened** | `afe-decisions.md:620`, D30(3) → R:65, amendments TSV:29 | Restore generation **by the fabrication script**, alongside fabrication files, in one folder per revision **in this public repository**. A manually assembled public folder currently satisfies the draft. |
| **B10 — D38 validation evidence weakened** | `afe-decisions.md:1236` → R:17–19, amendments TSV:14 | The field-solver verification must be **recorded**. The draft requires validation but omits the record. Also include this paragraph in x1’s LR-1 comparison, which currently ends with a reference to “the validation rule below” without reproducing it. |

These are substantive preservation defects. No new owner ruling is necessary to restore the existing duties.

## 2. Additional discrepancies and non-blocking corrections

| Location | Finding |
|---|---|
| F:3, 308 | “Documentation pause” is incorrect. D39 pauses **design** while documentation continues. The later MC-44 wording is correct. |
| F:9–11 | Restore A:14–16’s explicit single-source rule and prohibition on restating requirements in the plan and tests. Referring to IDs alone does not express the prohibition. |
| F:49 | A:65–66 assigns **every per-board value** to the client. AN-6 enumerates AREF and DAC-window measurements without retaining that general responsibility. |
| F:94 | SC-18 states a 0 V centre but omits V:70’s explicit qualification that the centre need not be exact. Retain the SC-2 tolerance and calibration qualification here. |
| F:133–134 | V:56’s possible SGM58031 alternative and its compatibility, stock and price checks are absent from the disposition list. Preserve as historical candidate evidence. D39 settles the ADS1115 choice. |
| F:145 | PA-17 changes “no procedure asks for a second touch of the board” to “no second board adjustment”. The original manual-intervention restriction is stronger. |
| F:146 | PA-18’s default connection should explicitly remain permanent **in both wire states**. “With the wire off, tie the bottom permanently” is unnecessarily ambiguous. |
| F:171,175 | PW-1 retains the 5V-pin-only supply but loses A:225–228’s explicit USB supply wording. Reconcile with PW-6’s barrel-jack provision and preserve the original contexts. |
| F:182 | PW-7’s “settles within about 15 s” becomes “allow about 15 s”. Restore the performance obligation, as distinct from a prescribed waiting time. |
| F:195 | MC-3’s “proto board” becomes “prototype board”. This can exclude a custom prototype PCB, which the original wording need not exclude. |
| F:211–214 | Restore the China-domestic service qualification, the original stock/size verification context and explicit pricing of manually fitted parts **at design review**. |
| F:263 | The original noise-instrument requirements specify the wide-path bandwidth and DC–1 MHz measurement band. State these alongside the figures. Retain the 5½-digit meter-class comparison in evidence. |
| F:274 | VT-8 extends the disconnected-first measurement wording beyond the original noise comparison to the combined list of current, ripple and noise tests. Clarify applicability. |
| F:290 | VT-23’s “reuses data the calibration collects” becomes “where applicable”. Retain the original reuse requirement unless a specific exception is justified. |
| F:297 | AN-1 turns an unexplained discrepancy that D32 records as open into a mandatory resolution task. Keep the unresolved check visible without making it a new acceptance condition. |
| F:307 | MC-43 potentially extends the before-assembly deadline from simulation reports to all schematics and simulation files. Preserve the original timing or explicitly justify the broader obligation. |
| R:30 | LR-23 should retain the isolation resistor’s **series** qualification and the ground via next to the decoupling capacitor. |
| R:77–79 | The planned checker-constants table is incomplete. Two examples do not replace the complete inventory required by PLAN §2.1. |
| `moved-out.md:33` | The G11 destination still says MC-33/34. Deliverables and review gates are now MC-43/44 at F:307–308. |
| `p-trial.patch:16–17` | The sizing patch removes the AWG gain range 1.10–1.20 without an explicit disposition or replacement calculation. Retain its historical locator and identify the superseding design basis. |

### Applicability

D37 and D39 correctly establish V2 for **both AFE-3a and AFE-3b**. The frozen AFE-1/2 distinction is retained in the rules draft.

Some applicability needs tightening:

- R:34 should name **AFE-3a** explicitly for D34’s shared U101 filter exception. AFE-3b’s unresolved LR-6 compliance under D32 must remain visible.
- D33’s applicability to layouts routed after 2026-12-14, and preservation of the earlier frozen checks, should accompany the hop rules.
- F:39’s “from version 1” is historical context. Keep the live obligations clearly addressed to the two AFE-3 boards.

## 3. Sensitive requirements

| Requirement | Assessment |
|---|---|
| PA-3, PA-14/15 and VT-18 | **Correct.** Independent one third of 0.1%, approximately 0.0333%. Per-minute tap comparison distinguished from gain relative to the 60-minute reading. Die slope, fallback, repetition and three-board protocol retained. |
| SC-7 | **Correct.** ±0.5% of reading ±5 mV, ≥1024 samples, D26 stacking, 0.1% allocation and accepted modelled 0.120% overrun distinguished. |
| DF-3 | **Correct.** ≤100 Ω sources matched within about 10 Ω, 25 dB DC and 18 dB at 10 kHz before calibration, 42 dB DC through 10 K afterwards. Hardware differential mode remains subject to the former. |
| AW-3 | **Correct.** 7 MHz, no reconstruction filter, DAC-edge slew, no full-scale 10 MHz sine requirement, image behaviour and oversampling retained. |
| AW-8 | **Correct.** D39 Q-G’s rail envelope, approximate −2.02 to +3.41 V, reset, boot, recovery and warning retained. |
| PW-6 | **Correct.** Requirement cell matches the original verbatim. |
| PR-4 | **Correct disposition.** Supply-pin rating, ≥10 s, powered/unpowered survival, ±5 V containment, back-feed and 450 mA retained. D41 appropriately leaves reference points unresolved. |
| MC-12 | **Blocking B3/B4.** Accepted costs and pending D-V2-1 are otherwise correct. |
| AN-4 | Original drift proof retained. The additional REF3030E accounting needs an explicit connection to existing SC-7/AW-7 analysis duties. |
| PW-7 | Wording weakened as noted above. |
| VT-23 | Numerical limit, ≤10 mV sweep steps, last 0.3 V, both supply conditions and reporting retained. Restore unqualified data reuse. D42 grants no waiver. |

Other sampled rows included SC-1–6, SC-8–12, DF-1/2/4, AW-1/2/4/5/6/7, PA-1/2/4/7/8/9, PR-2/3, PW-3, CA-1, EN-1, VT-1/5/6/10/12/15/19/20/21/22, AN-1–5 and the new deliverable and exclusion rows. The principal D39 numerical dispositions survive.

## 4. x1 clause-table audit

I checked all 21 original cells, examined more than 40 fragments in both directions and independently verified the 30 supplementary source excerpts.

| Check | Result |
|---|---|
| Original 21 cells reconstructed from 242 fragments | Exact |
| Supplementary excerpts against their cited sources | All 30 match |
| Original 51 decision rows against log bytes | Exact |
| Semantic equivalence of mapped fragments | **Incomplete** |

The important distinction is that exact reconstruction proves preservation of the **source inventory**, while several destination texts no longer carry the full obligation.

### Findings by bound set

- **MC-1,3,4,5,6,9,10,12:** MC-4/5/6/9 preserve their core duties. MC-1 correctly separates AFE-specific routing. MC-3 needs terminology correction. MC-10 and MC-12 have blocking changes.
- **PW-1,2,4,5,6:** Current budgets, 20 mV ripple, 0.3 mV rms noise rise, no Due modification and PW-6 survive. The PW-2 conditional anchor remains. The SDR interpretation of low-voltage protection is still explicitly awaiting agreement.
- **LR-1,2,4,9,10,11,13,14:** LR-2, LR-9, LR-10, LR-13 and LR-14 broadly preserve the requirements and applicable D37 amendments. LR-1, LR-4 and LR-11 have the blocking differences above.

Additional trace defects:

- `x1-clauses.tsv:56,65–66,70,138,173–174,208,216` claim preservation where the destination is narrower, weaker or broader.
- **LR-40 has no direct destination entry in either TSV.** Its connector identities and marking dimensions can be traced to D29, D30 and V:152–154. Add those mappings.
- `x1-amendments.tsv:12,14` point to R:17, although part of the actual obligation is in R:19.
- Amendment lines 16 and 20 map multiple obligations to a single destination that does not contain all of them. Separate the passive rule, precision IC exception, offset references, shared dual and AIN3 allocation.

The proposal correctly distinguishes x1’s accepted **ID set and scope** from its outstanding wording approval. The added D37/D38 provisions still require explicit SDR applicability review. The blanket x1 vote must not silently extend AFE-only verification or fabrication duties.

## 5. Independent fit trial

I independently rebased the draft links, counted UTF-8 bytes, calculated the P patch delta and read the merge-base sizes. The supplied `verify.py` reproduced the same results.

| File | Publication bytes | Cap | Headroom |
|---|---:|---:|---:|
| afe.md | 52,993 | 60,000 | +7,007 |
| afe-rules.md | 13,526 | 25,000 | +11,474 |
| afe-v2.md | 3,935 | 45,023 | +41,088 |
| hardware.md | 45,230 | 38,505 | **−6,725** |
| afe-plan.md | 17,059 | 17,387 | +328 |

The stored A draft is 53,355 bytes. Its publication form is **4,893 bytes above** the original 48,100-byte projection but comfortably inside the cap.

- Longest non-exempt requirement: LR-41, 360 characters.
- Maximum non-exempt sentence count: three.
- Only exception: PW-6, 1,461 characters and nine sentences.
- Intermediate 6b model: 72,694 bytes, correctly staged.

**Hardware ratchet:** PLAN §2.2 line 87 applies the merge-base ratchet to every other AFE document. `hardware.md` is a configured lint input and therefore correctly receives its 38,505-byte baseline at `28913bf3`. The rebased appendix contributes 6,724 bytes plus one separator byte.

The ratchet is correctly applied under the current plan. Its suitability for a deliberate transfer is an owner-visible policy question. Reconcile duplicate evidence first, then seek a reviewed exception if necessary. The draft correctly reports the step 7 hold.

## 6. T1–T5

The approval is recorded in three places:

- `records/OWNER-2026-12-14-ALLYES.md:6` — Q6a promotion accepted.
- `records/RULES-CONSOLIDATION-PLAN.md:22,51,100–101` — origin `COMMON.md:9`, structure and promotion question.
- `docs/afe-decisions.md:1205` — D37 records the promotion.

The consolidation plan also preserves part of T2’s meaning concerning bottom copper under VREF/TAP.

**Transfer incomplete.** I found no original `COMMON.md` in the checkout, available worktrees or reachable Git filename history. R:79 acknowledges the gap. The explicit rules concerning VREF/TAP, ADC crossing and copper-to-edge clearance do not reconstruct all five tiers.

This blocks claiming complete common-rule transfer at step 8. The missing text must be obtained and reconciled before approval.

## 7. Reserved owner questions

These require owner direction only if the changed meaning is intended. Otherwise restore the original requirement.

| Question | Recommendation |
|---|---|
| May Extended part types be added when an existing-type combination meets the requirement? | **No.** Preserve the existing combination-first condition, subject to D27’s Basic exception. |
| May test points be required on every ADC pin instead of each scope channel’s ADC pin? | **No.** Preserve the original scope. |
| May the approximate 15-second startup settling requirement become merely a waiting instruction? | **No.** Preserve settling performance and invalid-reading protection. |
| May the AWG gain range disappear from P without a replacement disposition? | **No.** Trace the old design figure and its successor first. |
| May the hardware.md ratchet be raised if de-duplication cannot accommodate the measured transfer? | **Conditional yes**, only after an actual reconciliation trial and review of the remaining increase. |

The December 17 warm-up ruling is settled. D39 C8 remains intact, and the proposed measured-residual inquiry is appropriately separate.

No files were edited. The checkout remains clean.

**BLOCKING**