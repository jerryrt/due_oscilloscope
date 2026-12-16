# Round-2 accuracy review — `27b9627f`

**No blocking findings.** All 10 Codex and five Opus blocking findings are fixed. I found no unauthorised numerical limit change or substantive regression in the corrected requirements.

References below are relative to `docs/afe-cleanup/step6-prep/`:

- **F** — `afe-draft.md`
- **R** — `rules-draft.md`
- **M** — `moved-out.md`
- **X** — `x1-proposal.md`
- **T** — `x1-clauses.tsv`
- **AT** — `x1-amendments.tsv`

## 1. Prior blocking findings

| Finding | Verdict | Evidence |
|---|---|---|
| Codex B1 / Opus B1 — PR-1 clamp proof | Fixed | F:165–166, M:47. PR-7 restores clamp location, leakage against SC-7 and capacitance against SC-3. |
| Codex B2 / Opus B2 — MC-10 general exclusion | Fixed | F:205–208, X:88, T:55–56. Every loopback jumper is excluded. The calibration exception lives separately in V2-5. |
| Codex B3 / Opus B4 — Extended combinations | Fixed | F:210, T:63–66. Existing BOM types first, new Extended type only when no combination meets the requirement. D27’s Basic preference survives. |
| Codex B4 — assembly-cost minimisation | Fixed | F:212, T:70. Minimisation restored. |
| Codex B5 — every bottom trace | Fixed | R:14, T:138. Universal two-via hop requirement restored. |
| Codex B6 — LR-4 capacitance proof | Fixed | R:32, T:172–174. All five contributions, margin, measurement, extraction, stated budget and total, and simulation rerun retained. |
| Codex B7 — arrow prohibition | Fixed | R:56, T:203,216. All arrows, arrowheads and leader lines excluded. |
| Codex B8 — test-point scope | Fixed | R:61, T:208. Each channel’s ADC pin restored. |
| Codex B9 — D30 fabrication package | Fixed | R:66, AT:48–50. Fabrication script, public repository, one folder per revision and complete package restored. |
| Codex B10 — D38 recorded validation | Fixed | R:13,19–20, X:166–170, AT:14,16. LR-45 includes the recorded one-time check, three geometries, solver location and fallback verdict. |
| Opus B3 — PW-7 settling bound | Fixed | F:183. Must settle within about 15 seconds, with invalid-reading handling retained. |
| Opus B5 — MC-27 live cost target | Fixed | F:215–216. Approximately $35 remains live alongside accepted figures. Replacement remains pending D-V2-1. |

## 2. Prior non-blocking findings

| Finding | Verdict | Draft lines |
|---|---|---|
| Design pause versus documentation pause | Fixed | F:3,313 |
| Single-source rule and prohibition on restatement | Fixed | F:9–11 |
| Client supplies every per-board value | Fixed | F:49 |
| SC-18 centring tolerance and calibration qualification | Fixed | F:94 |
| SGM58031 historical alternative and outstanding checks | Fixed | M:56 |
| PA-17 no second board touch | Fixed | F:145 |
| PA-18 permanent default in both states | Fixed | F:146 |
| PW-1 USB supply, barrel-jack context and sensing purpose | Fixed | F:172,176,182, M:59 |
| MC-3 proto-board wording | Fixed | F:196 |
| MC-15 rounding interpretation and implementation pointer | Fixed | F:192,225–227, X:24, M:49,60 |
| MC-23 area preference and any margin | Fixed | F:211 |
| China-domestic service, stock limits and pricing at design review | Fixed | F:212–215 |
| Noise measurement bands and meter comparison | Fixed | F:268, M:57 |
| VT-7 Covers none | Fixed | F:278 |
| VT-8 disconnected-first scope | Fixed | F:279 |
| VT-23 unconditional calibration-data reuse | Fixed | F:295–296 |
| AN-1 unresolved discrepancy | Fixed | F:302 |
| AN-4 connection to existing accuracy duties | Fixed | F:305 |
| MC-43 pre-assembly deadline | Fixed | F:312–313 |
| LR-23 series isolation and adjacent ground via | Fixed | R:31 |
| Checker-constants inventory | Fixed | R:90–174. Independently matched all 66 pcbkit defaults. |
| G11 destination numbering | Fixed | M:33 |
| AWG gain history and successor basis | Fixed for drafting | M:58, `p-trial.patch:15–17`. Recalculation remains explicitly outstanding. |
| AFE-3a U101 exception and AFE-3b open compliance | Fixed | R:35, M:74 |
| D33 effective date and frozen generations | Fixed | R:3,9, M:74 |
| Live phase applicability | Fixed | F:3,39 |
| Dates and D40 criterion placement | Fixed with source discrepancy disclosed | `README.md:7`, `decisions-append.md:5,9,18–19`, M:66 |

The Git dates are December 16 for `e09ac128`, `14335dc3` and `27b9627f`. The original December 17 source labels remain identified. The independent warm-up criterion is now in the decision field, and the Margin field makes no unsupported claim.

### Clause-table corrections

| Finding | Verdict | Evidence |
|---|---|---|
| Previously overstated preservation claims | Fixed | T:56,65–66,70,138,173–174,208,216 |
| Missing LR-40 trace | Fixed | AT:41–46, covering D29, D30 and V:152–154 |
| D38 source and destination locators | Fixed | AT:14,16 → R:20 |
| Mixed passive and precision IC dispositions | Fixed | AT:18–19 |
| Mixed offset, dual-sharing and converter allocation dispositions | Fixed | AT:26–31 |
| Pending cost versus accepted cost | Fixed | AT:24–25 |
| SDR applicability | Fixed as a proposal | X:7–16,88,100,112,166,196,216. Written wording acceptance remains outstanding. |

I independently verified that all **242 original fragments** reconstruct the 21 original requirement cells, all **49 amendment excerpts** match their sources, and every amendment destination names the correct draft row. No proposed shared child lacks a mapping. The 75 dated-evidence locators and commit dates also matched.

## 3. Regression and scope review

The semantic sample exceeded 40 rows and included all 21 bound IDs:

| Family | IDs checked |
|---|---|
| MC | 1, 3, 4, 5, 6, 9, 10, 12 |
| PW | 1, 2, 4, 5, 6 |
| LR | 1, 2, 4, 9, 10, 11, 13, 14 |

Additional checks covered their affected children, SC-2/3/7/8/9/18, DF-2/3/6/7, AW-1/3/4/7/8/10, PA-3/14–18, PR-1/4–7, PW-3/7, EN-1, VT-7/8/18/23/26, AN-1/4 and MC-43/44.

The principal limits remain consistent with D39 and the later warm-up ruling:

- **SC-7:** ±0.5% of reading ±5 mV, ≥1024 samples, D26 stacking and the accepted calculated fit overrun.
- **DF-3:** 25 dB DC and 18 dB at 10 kHz before calibration, 42 dB DC through 10 K afterwards.
- **AW-3:** 7 MHz minimum, edge-based slew and the full-scale sine exclusion.
- **AW-8:** within the rails through reset and boot, approximately −2.02 to +3.41 V.
- **Warm-up:** one third of 0.1% independently, with the distinct per-minute and 60-minute comparisons.
- **VT-23:** the 0.1% measured residual requirement remains unchanged. D42 grants no waiver.
- **PW-6:** byte-identical original requirement cell.

I compared numerical tokens in the changed requirement cells against `fa1fa091`. The added ±30 mV qualification and supply/test references restore existing source conditions. No new electrical limit was introduced.

### T0–T5 transfer

| Tier | COMMON line 9 | Destination | Verdict |
|---|---|---|---|
| T0 | Pass/fail, former 0603 bridge allowance | R:9,80, D33 | Fixed. Bridge permission explicitly superseded. |
| T1 | A0/A1 and analog victims budgeted | LR-46, R:84 | Fixed |
| T2 | Kelvin, LR-5, no bottom copper, no length goal | LR-47, R:85 | Fixed |
| T3 | +3V3A and VNEG lengths free | LR-48, R:86 | Fixed |
| T4 | Existing AWG, SDA/SCL and DAC limits | LR-49, R:87 | Fixed |
| T5 | Tidiness | LR-50, R:88 | Fixed |

The transfer is complete against the recovered brief. D37 authorises promotion to the AFE common rules. The draft correctly avoids automatically extending these tiers to the SDR shield.

## 4. Fit and lint

I ran `verify.py` and independently calculated the publication sizes from the committed files, including link rebasing, the hardware separator newline and replay of the P patch.

| File | Publication bytes | Cap | Remaining |
|---|---:|---:|---:|
| afe.md | 54,525 | 60,000 | 5,475 |
| afe-rules.md | 19,608 | 25,000 | 5,392 |
| afe-v2.md | 3,935 | 45,023 | 41,088 |
| hardware.md | 44,266 | 38,505 | **−5,761** |
| afe-plan.md | 17,122 | 17,387 | 265 |

All reported figures reproduce.

- Stored A draft: 54,905 bytes.
- Intermediate 6b model: 73,519 bytes, correctly staged.
- Longest non-exempt cell: LR-24, **394 characters**.
- Maximum non-exempt sentence count: **three**.
- Sole exception: PW-6, 1,461 characters and nine sentences.
- Hardware de-duplication saves 964 bytes against the first trial.

| Check | Result |
|---|---|
| Default lint | Exit 0 |
| `--sdr` | Exit 0 |
| Projected lint with hardware staged | No findings |
| Projected hardware cap activated | Expected L2 overage |
| `git diff --check` | Clean |

## 5. Remaining non-blocking observations

1. **Hardware ratchet remains an owner decision.** The applicable merge-base limit is correctly derived under PLAN §2.2. The 5,761-byte increase is disclosed without assuming an exception. This still holds step 7.
2. **Measurement-record provenance.** The de-duplicated `hardware-append.md:3–7` could explicitly retain A:65’s convention that a figure lacking a supporting record says so. The individual evidence and uncertainty qualifications remain available.
3. **T2 implementation interpretation.** LR-47 faithfully reproduces COMMON’s “no bottom copper” wording. Before executing layout checks, reconcile its literal interpretation with LR-1’s continuous ground plane. The draft should not silently decide that interpretation.
4. **x1 acceptance** remains limited to the ID set and scope. The proposal correctly requests approval of the rewritten wording.

No files were edited, and the checkout remains clean. This verdict approves the corrected review draft, without authorising migration or resolving the hardware ratchet.

**APPROVE**