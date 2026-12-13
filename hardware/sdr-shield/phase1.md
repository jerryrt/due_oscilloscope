# COPPIA SDR-1 REV A — HF shield, phase 1

**Hold layout.** The shield is half duplex, by the owner's decision: one filter
set serves both directions, and a loopback runs from one board to another.
The host corrects I/Q and runs the modem. The owner chose two bands.
The unclamped ADC model reaches 3.349 V against 3.3 V. The TX image test uses
a rate above the requested range. See §3.

This is a desk review of the [radio notes](../../docs/sdr-shield.md),
[plan](../../docs/sdr-shield-plan.md) and stored results. No simulation was rerun.
The owner's rulings take precedence over the plan's permission to move a failed limit.
Change the circuit and repeat the test.

## 1. Decisions carried over

[AFE §16](../../docs/afe.md), [version 2](../../docs/afe-v2.md) and
[build gates](../../docs/afe-plan.md) supply the rules. A conflict names the radio choice.

| Decision | Status | SDR-1 |
|---|---|---|
| D1 | does not apply | D18 withdrew the narrow scope range. |
| D2 | conflicts | RX needs anti-alias filtering. |
| D3 | does not apply | Scope bandwidth says nothing about RF or baseband. |
| D4 | does not apply | No raw DAC test output. TX needs reconstruction. |
| D5 | does not apply | No precision DC channel or tee. |
| D6 | applies | Leave JR1 and BR1 alone. Pass AREF through unused. |
| D7 | applies | Reserve 300 mA for the Due. |
| D8 | conflicts | Two right-angle SMA sockets replace three BNCs. Keep the far edge. |
| D9 | does not apply | Radio sample rates and link test govern. |
| D10 | applies | JLC fits the surface parts. Price hand-fitted connectors and headers. |
| D11 | does not apply | No calibration ladder. |
| D12 | applies | Two layers from the first round. Rework placement within the outline. |
| D13 | applies | Cheapest compliant part. Both bands extend past the scope’s 10 MHz ceiling. |
| D14 | applies | Edge bus. Only static selects may enter their own block directly. |
| D15 | applies | Basic passives carry over. ADS1115 and scope tolerances do not. |
| D16 | applies | Share dual halves only after testing coupling and full-scale slew across baseband. |
| D17 | applies | Integrate folded noise through the worst ADC switch and sample capacitor. |
| D18 | does not apply | Two RX gains serve a different purpose. |
| D19 | does not apply | No scope DC matching, drift or CMRR target. |
| D20 | applies | Read analog baseband response at the ADC pin. Also check sampled I/Q. |
| D21 | does not apply | No staircase or ladder warm-up test. |
| D22 | does not apply | No AWG noise allocation. |
| D23 | does not apply | No precision conversion to sequence. |
| D24 | applies | Exhaust lane and orientation choices first. Record every crossing. |
| D25 | does not apply | No ratio switch. Filter jumpers have separate authority. |
| D26 | applies | Add shared errors linearly. Combine independent bounds by root sum square and report the linear sum too. Sum coherent spurs with phase. |
| D27 | applies | Prefer a single new Basic value to extra placements. Reuse before adding Extended. |
| D28 | applies | Start with Basic C15850 where 10 µF works. Verify effective capacitance. |
| D29 | applies | One identity drives titles, silk, reports and filenames. |
| D30 | applies | Use final clause 1c and the package in §6. |
| V2-1 | does not apply | Single positive rail and local bias. No bipolar AWG. |
| V2-2 | applies | Dual packages only. Prefer one type, maximum two. Account for spare halves. |
| V2-3 | applies | Basic passives wherever possible. Document gaps by value and function. |
| V2-4 | applies | Report cost by block and batch against the SDR estimate. |
| V2-5 | conflicts | Normal use requires filter shunts. No loose Due signal wires. |
| V2-6 | does not apply | RF levels replace scope and AWG windows. |
| V2-7 | conflicts | The two switch mixers perform frequency conversion. Justify any additional switch. |
| V2-8 | does not apply | No external DC converter. |
| V2-9 | applies | Cost first. Size clock and RF parts for the radio bands. |
| D-V2-1 | applies | Owner sets the SDR budget. AFE prices are no ceiling here. |
| D-V2-2 | does not apply | No differential scope mode. |
| D-V2-3 | does not apply | Determine I/Q drift against RX-3 independently. |
| D-V2-4 | does not apply | No AWG termination concession at the SMA. |
| D-V2-5 | does not apply | No sense jumper. |
| D-V2-6 | does not apply | No ADS1115. |
| D-V2-7 | does not apply | AWG short rating cannot certify TX. |
| D-V2-8 | does not apply | TX-1 sets loaded output. |
| D-V2-9 | does not apply | No 1 MΩ probe input. |
| D-V2-10 | does not apply | Bias comes from the shield supply. |
| D-V2-11 | applies | Share dual packages subject to isolation. Exclude the scope ceiling. |
| D-V2-12 | does not apply | No AWG window or inherited reset fault waiver. |
| D-V2-13 | does not apply | No measured taps. |
| D-V2-14 | does not apply | No sense ratio. |
| D-V2-15 | does not apply | No REF3030E. Model shared bias coupling separately. |
| D-V2-16 | applies | Use D28's cost comparison for the same capacitor choice. |
| D-V2-17 | does not apply | Neither range nor probe compensation transfers. |
| D-V2-18 | applies | First fabrication A. Change letter for copper, drill, outline, mask or silk. Skip I O Q S X Z. BOM-only changes use ASSY_REV A.1, A.2 and so on. |

| Constraint | Status | SDR-1 |
|---|---|---|
| MC-1 | applies | Use the amended stack outline and edge headers only. |
| MC-3 | applies | One custom two-layer PCB with JLC assembly. |
| MC-4 | applies | Verify V03 against the owner's boards before ordering. |
| MC-5 | applies | Review header allocation, ERC and DRC. |
| MC-6 | applies | Use matching KiCad libraries and traceable models. |
| MC-7 | applies | Repeat fit and electrical checks on three Dues. |
| MC-8 | conflicts | RX and TX use SMA under the radio decision. |
| MC-9 | applies | Keep every unused socket accessible and unchanged. |
| MC-10 | applies | External signals connect at the shield only. |
| MC-11 | conflicts | Owner requires filter jumpers. Other options remain controlled or unfitted. |
| MC-12 | applies | Count machine-loaded types separately from hand parts. |
| PW-1 | applies | One feed from the Due 5V pin. |
| PW-2 | applies | Verify ripple and switch residue at the radio's frequencies. |
| PW-3 | does not apply | No AWG. TX fault conditions need their own definition. |
| PW-4 | applies | Check added reference noise with the shield active. |
| PW-5 | applies | No Due rework. |
| PW-6 | applies | Meet limits across the full 5V pin range. |
| PW-7 | applies | Flag settling. Derive timing from the radio bias network. |

## 2. Requirements and pins

RF-1 is the owner's coverage decision (radio lines 96 and 268). The
100 kHz–30 MHz overview (line 14) and 1–30 MHz plan (line 38) cannot
both describe the assembled board. Retain the latter as a mixer test.
The plan's performance limits are working targets pending owner acceptance.
*(check)* marks an assumption or missing evidence. Numbers below are limits or
test conditions, not a claim of performance.

| ID | Number and acceptance point |
|---|---|
| RF-1 | LOW 6.765–14.35 MHz and HIGH 13.553–29.7 MHz, each on RX and TX. Two 3-pin selectors per bank, one shunt at each end in the same position. Check open and crossed settings. MC-11 yields only for this selection. |
| RF-2 | Two 50 Ω female right-angle through-hole SMA ports, RX IN and TX OUT. Use an attenuated external cable for loopback. No Due jumpers (MC-8, MC-10). |
| RX-1 | Exercise mixer from 1 to 30 MHz at 1, 13.56 and 30 MHz. Test the assembled paths over RF-1 including both sets of edges. |
| RX-2 | Switch loss versus ideal ≤2 dB typical and ≤6 dB worst timing. Report filter and total loss separately. |
| RX-3 | Host-corrected image rejection ≥40 dB over 10–100 kHz offset. Include drift since calibration. |
| RX-4 | High gain input noise ≤−100 dBm in 25 kHz referred to RX SMA. |
| RX-5 | Two gains near 30 and 60 dB. Reach full scale without slew limiting on both. |
| RX-6 | Above 400 kHz keep response at least 40 dB below full scale at the ADC. Check aliases at each actual rate. |
| RX-7 | Recover within 1 ms of TX-level overload. Include 0 dBm. |
| RX-8 | Reject 0.53–1.705 MHz by ≥30 dB on both settings. |
| TX-1 | 0 ±2 dBm into 50 Ω at TX SMA. Include filter, switching and null headroom. |
| TX-2 | Residual carrier ≤−40 dBc after host null. |
| TX-3 | Harmonics ≤−40 dBc at TX SMA. |
| TX-4 | Each DAC sees ≥5 kΩ and ≤50 pF including board and input *(check)*. Verify SAM3X ratings. |
| TX-5 | DAC images ≤−40 dBc for a 15 kHz offset. |
| CK-1 | All clock and control inputs within ratings. 4× LO, 120 MHz at 30 MHz, divide by 4 for 90° phases. |
| CK-2 | Independent RX and TX tuning, steps <1 Hz, signal 10–20 kHz off LO. Own crystal. CLK2 spare header ≤112.5 MHz per radio §5 *(check)*. |
| PR-1 | Keep Due signal pins within 0–3.3 V through overdrive, reset and either supply coming up first or disappearing. Also prove unpowered pin and injection ratings. |
| LK-1 | Zero bit errors in simulated 16-QAM through two shields with independent clocks. State bit count and impairments before running. |
| IO-1 | 90 MHz MCK (outside specification). RX 48–520 k and TX 48–250 k complex samples/s requested. Measure permitted pairs. Zero lost bytes, overruns and underruns. |
| IO-2 | Tracks A/B/C use DMA. CPU reads zero samples. Host corrects gain, phase and skew per board, about 0.95 µs RX and one DAC trigger TX (2 µs at 250 k). Flag gaps. |
| P-1 | POWER0.5 only, 4.50–5.25 V. Zero shield supply load on 3V3 or IOREF. Make 3.3 V locally. No Due changes (PW-1/5/6). |
| P-2 | PW-1 normal ≤100 mA shield plus 300 mA Due, 400 mA target, 450 mA combined ceiling. Check cable, MOSFET, 500 mA fuse derating and jack ripple. |
| P-3 | PW-2 ≤20 mV ripple at amplifier pins. Count spurs in radio limits. PW-4 added rms at Due 3V3 and ADVREF ≤0.3 mV DC–1 MHz, square root of difference of powers. |
| P-4 | PW-7 flag invalid until settled. Require zero valid readings during startup. The scope's 15 s follows its own filter. PW-3's 30 mA indefinite AWG short is inapplicable. |
| M-1 | V03 edge stack, 100 × 62.34 mm including two 4.5 mm bands. Two layers, one bottom plane. Standoff near RF overhang. Verify fit, continuity and reference spread on all three Dues (MC-1/3/4/7). |
| M-2 | KiCad 10.x with matching libraries. Zero ERC/DRC findings. Hash models and record source, licence and validation. Commit only redistributable models, own fits CC BY-SA 4.0. Fetch restricted models locally by pinned hash (MC-5/6). |
| M-3 | JLC stock, one populated side, passives ≥0603, zero BGA. At most two dual op-amp types within recommended rails. Price 5/20/100 including PCB and hand parts (MC-12). |
| M-4 | One reviewed simulation report per block plus integrated corners before layout. No skipped checks count. Apply all 14 layout rows in §6. |

MC-11 otherwise stands. Carry optional parts as unfitted footprints.
Control unsettled choices by Due pin or population. The source skips MC-2.

### Header allocation

[V03 table §§2–4](../afe-proto/docs/due-header-table.md) gives pad numbers.
All edge positions pass through and stay reachable (MC-5/9). No simultaneous
AFE stack. DAC1 loses its bench sync role.

On the analog header the V03 net names are Due labels, not ADC channel numbers:
A0 is `ADCL0.1`. Check a pad by its SAM3X port.

| Header pin | Due name | SDR net and use |
|---|---|---|
| POWER0.5 | 5V | 5V_DUE to POWER |
| POWER0.6/.7, PWMH0.7, XIO0.35/.36 | GND | Common plane |
| ADCL0.2 | A1 / AD6 | RX_I first |
| ADCL0.1 | A0 / AD7 | RX_Q second |
| ADCH0.5 | DAC0 | TX_I |
| ADCH0.6 | DAC1 | TX_Q |
| COMMUNICATION0.7 | D20 SDA | TWI1 SDA, V03 RN5 1.5 kΩ pull-up |
| COMMUNICATION0.8 | D21 SCL | TWI1 SCL, same pull-up value |
| All remaining edge pads | Including AREF, IOREF, 3V3, XIO0.1/.2, SDA1/SCL1 | Straight through only. No gain, enable or routing GPIO assigned yet. |
| Interior SPI0, ICSP and debug | No shield connection | Check underside clearance. |

## 3. Conflicts and risks, worst first

Paths below start here unless they name a repository directory. “Plan” means
`docs/sdr-shield-plan.md`. A failed model case and an untested case both
hold review. Only the first proves a miss in that model.

| Priority | Evidence | What must change or be shown |
|---|---|---|
| 1. PR-1 already fails without protection | `sim/rx_amp.py:161–164,212–221` subtracts half the supply. At 3.4 V, `results/rx_amp.json:85–110` gives +1.649 V relative to bias. The ADC peak is **3.349 V**, 49 mV over. | The 571.4 µs recovery passes RX-7 only. Include clamps, isolation, static bleed, RX limiter and real rail ramps. Bound back-feed with the Due off, including SDA/SCL. Verify the pin against its live supply as well. |
| 2. TX calibration needs a second receiver | A half-duplex board cannot receive its own TX, and the TX image and carrier null are corrected from a measurement of them. | Calibrate TX through the other board's receiver, after that receiver is corrected, or an RTL-SDR. Check isolation inside the port switch. |
| 3. TX-5 tested outside IO-1 | `sim/tx_drive.py:31–48,76,103` uses 394,737 updates/s **per output**. `results/tx_drive.json:21,35,49` gives −50.6 dBc. Radio §12 ends at 250,000. | At 250 k the first image is 235 kHz. The script's ideal filter and hold give **−38.9 dBc**. At 48 k the image is 33 kHz and about **−6.9 dBc**. Redesign reconstruction or prove host interpolation at a supported wire rate. |
| 4. RX-3 and stream rates | At 48 k complex the ±24 kHz interval cannot represent the full ±100 kHz test. Two independent DAC streams have not been demonstrated. | Set the rates each test runs at, and prove tagged dual DAC playback. Separate host rates from converter rates. |
| 5. No power budget closes yet | `bom/cost.py:123–135` guesses the regulator, bias and protection. `sim/rx_amp.py:117` and `sim/tx_drive.py:61` impose ideal rails. Seven dual packages plus two mixers, two dividers and the synthesizer share 100 mA. | Sum worst currents including switched loads. Check startup, dropout at 4.50 V, heating at 5.25 V, shared bias impedance, noise and ripple. Measure Due-only baseline later. |
| 6. CK-1 timing unproved | Plan lines 67–80 give 5.2 + 3 = 8.2 ns against 8.333 ns at 120 MHz. Only 133 ps remains before routing. The listed jitter is 155 ps peak to peak. At 118.8 MHz the allowance is about 218 ps. | Peak-to-peak jitter alone gives no shortest period. Bound setup and hold including clock distribution. `sim/rx_switch.py:53–65` prescribes edges. It proves neither divider feedback timing nor an unspecified mixer select rating. The 20 MHz SN74CB3Q3253 cannot cover HIGH. |
| 7. TX-1 pass tests a proxy | `results/rf_module.json:317–339` shows −3.4 dBm at 29.7 MHz with 0.75 V drive. `sim/rf_filter.py:212–214` rounds the needed swing. `sim/rf_module.py:201–206,255–260` accepts ≤0.9 V. | The displayed figures imply 0.75 × 10^(1.4/20) ≈ 0.881 V just to reach −2 dBm. Test both bounds before rounding, including balance, null and measured DAC window. The 0.75 V driver run uses a 372 Ω average load (`results/tx_drive.json:12–26`). |
| 8. RX-6 verdict misses its boundary | `sim/rx_amp.py:38–39,100–112,228–232` checks only 45 MHz / 86 − 100 kHz ≈ 423.26 kHz. The worst low gain sample is −41.4 dB there (`results/rx_amp.json:209–215`). | Sweep from 400 kHz through the stop band and check every folding band at the selected rates. Include the sampled ADC, real gain switch and both gains. |
| 9. RX-3 and LK-1 remain open | `results/rx_switch.json:1319–1325` gives 43.4 and **36.3 dB** at 15 and 100 kHz for 0.5 ns drift. `sim/rx_switch.py:225–247` moves 1 to 1.5 ns. | This sensitivity case exceeds the stated 1 ns skew bound. It proves no drift guarantee. Test both signs and frequencies with independent I/Q errors. `host/qam.py:4–8` ties symbol timing to carrier phase. Separate the loops for the two oscillators. |
| 10. Filter verdicts omit corners | `sim/rf_module.py:32–39,192–219,255–260` starts at 6.78 and 13.56 MHz. It omits 6.765 and 13.553 MHz with the switch. Seven boards use 10 Ω only and one skew. The verdict checks 6 dB only. | Sweep edges and interior at 5/10/15 Ω. Check 2 dB typical on the switch separately. The 5.8 dB combined result leaves 0.2 dB to the module's 6 dB test. RX-8's 34.4/57.2 dB uses five AM points between 50 Ω loads. Verify with the actual mixer. |
| 11. TX-3 and parts model | HIGH has only 1.3 dB to spare at 13.56 MHz (`results/rf_module.json:233–244`). `sim/rf_filter.py:181–186` checks orders 2, 3 and 5 only, at LO multiples ±IF. | Include order 4, actual tone harmonics and nonlinear distortion. Check board coupling, coil self-resonance and jumper parasitics. The assumed 2 pF open pair is significant beside 34 pF. |
| 12. TX-2 and TX-4 verdicts incomplete | `sim/tx_drive.py:91–105` checks only code quantization (−64.9 dBc) and ideal impedance magnitude. Line 52 claims ≥10 kΩ while plan line 171 reports 9.7 kΩ. | Test the missing 50 pF bound. Include leakage, switch injection, glitches, drift and the real null algorithm. `results/tx_mix.json:336–345` shows only 17.34 dB raw image rejection in one case. Fix the wanted sideband before scoring. |
| 13. RX-4/5 evidence stops at the amplifier | `sim/rx_amp.py:191–211,228–230` uses 4.5 dB worst loss, 5–30 kHz noise and a 50 kHz large signal. `results/rx_switch.json:1114–1122` already reaches 4.76 dB. The gate adds ±3 dB and −40 dB distortion tests but never checks the attained amplitude. | The −107.3 dBm estimate excludes actual front-end loss and sampled noise folding. Include both signal paths, filter noise, clamps, real loads and coupling. Measure full-scale swing through 100 kHz. |

TX-5 arithmetic uses 20 log10 of
`[15 / (R − 15)] × abs(H(R − 15) / H(15))`, in kHz, for rate R.
H is the ideal transfer in `sim/tx_drive.py:36–41`. These are hand checks,
not new vendor-model results.

### What the existing comparisons establish

| Evidence | Limit of the comparison |
|---|---|
| RX switch at 30 MHz, 100 Ω, 10 Ω on resistance | `results/rx_switch.json:982–991,1351–1365` gives 1.80 dB typical at 15 kHz but 2.228 dB in SPICE at 100 kHz. RX-2 needs an explicit offset range. |
| Plan line 130 claims agreement within 0.02/0.1 dB | `results/rx_switch.json:1453–1467` shows 2.440 vs 2.233 dB. Only the deck adds 2 pF injection (`sim/rx_switch.py:104–105,187–188`). Symmetric cases hit different numerical image floors. `tests/test_sdr_rx_switch.py:59–68` excludes injection and compares image only below 60 dB. |
| Five SPICE module checks | `sim/rf_module.py:238–251` compares loss and level at 100 kHz. The sweep uses 15 kHz. No harmonic comparison here. `results/rf_filter.json` describes the alternate seven-pole bank. Its RX-1 gate tests only the lowest edge (`sim/rf_filter.py:217–222`). |
| Coil losses | Plan lines 264–266 say Q falls as √f. `sim/rf_module.py:38,65–67` references 330 nH and makes Q **rise** as √f. `sim/rf_filter.py:137–141` fixes resistance at LO for all harmonics. Verify both actual values against part data. |
| Matching | `sim/rx_amp.py:67–80,105–109` gives paired parts one draw per value and all amplifiers one bandwidth. `sim/rx_switch.py:139–141` and `sim/tx_mix.py:85–88` take the larger side as wanted. A reversed Q channel can pass. Test known signed tones and independent mismatch. |

### Cost and fit

[Cost snapshot](bom/cost.md#hf-sdr-shield-cost), lines 5–27, in USD per
board before freight, duty and tax. Domestic conversion and bare board are
estimates. The 213 placements, 36 types and seven Extended types refer to
machine assembly (`bom/cost.py:195–197`). Hand parts are separate.

| Case | 5 | 20 | 100 | Extended | Decision |
|---|---:|---:|---:|---:|---|
| Existing estimate | 15.73 | 10.17 | 8.44 | 7 | Includes 0.73/0.66/0.58 of provisional parts. |
| One part per value | 24.25 | 11.74 | 8.67 | 23 | Reject. This comparison also changes regulator and filter values (`bom/cost.py:50–52,112–127`). |
| Jumper gain only | 15.60 | 10.09 | 8.36 | 7 | No type saved while the port switch remains. |
| Jumper gain and mixer enables only | 14.91 | 9.85 | 8.22 | 6 | Removes C10426. Saves 0.82/0.32/0.22 on paper. See §5. |
| LOW only | 15.07 | 9.55 | 7.94 | 7 | Violates RF-1 and saves no type. |
| MS5351M | 15.47 | 9.90 | 8.22 | 7 | Verify CK-1/2, model and stock before substitution. |

| Check | Finding |
|---|---|
| Basic parts | No qualifying Basic coil identified for 220 or 560 nH in the local list *(check)*. The two Extended 0805 parts C76740 and C275383 cover all inductors. The crystal and beads are listed Basic. All resistors and capacitors use Basic types. Recheck dated domestic listings, tolerance, bias and stock per LCSC number. |
| Actual values | `bom/cost.py:56–57` buys 990 pF, 660 pF and 31.5 kΩ for 1 nF, 680 pF and 31.6 kΩ. `tests/test_sdr_cost.py:35–47` checks closeness and one fold point. The 47 nF C1622 is ±10% (`hardware/afe-proto/v2/jlc-basic.csv:255`), twice the simulated spread. Recheck all limits with fitted parts. |
| Missing parts | `sim/rx_switch.py:47,186` uses four 10 kΩ returns to bias. `bom/cost.py:96–105,129–140` assigns none explicitly to the holds. Reconcile the five bias resistors. Include CLK2 header, control defaults and standoff hardware. Lines 159–162 import stacking headers only. |

The TLV9062 hash in `results/rx_amp.json:4` matches the manifest in
`hardware/afe-proto/models/SOURCES.md:43`. Its licence is flagged there.
Keep the model local. Four dual packages serve RX and two serve TX.
Try the seventh dual's halves as separate RX and TX bias buffers *(check)*.
Compare against one shared buffer for current, stability and coupling.

## 4. Work after this review

| Phase | Work | Gate to leave |
|---|---|---|
| 2. Inputs and budgets | Settle §5. Verify datasheets, pin states, model licences, gains, noise, image, current, timing, fault limits, rate pairs and domestic costs. Compare shared and duplicated filters. | Radio G0/G1. Every requirement has a source, owner, test and nonnegative worst-case budget. Give each model gap a bench test. |
| 3. Circuit and evidence | Capture the candidate in KiCad 10.x. Simulate supply and protection first, then clock, RX, TX, both filter states, wrong shunts, integration and 16-QAM. Include actual BOM, temperature, rail extremes, tolerance, ADC switching, DAC steps and parasitic sensitivity. | G2. Independent calculation or second solver per block. Review exported netlist, model hashes, loads, stimuli and unrounded worst result against every limit. All blocks and complete path pass. Redesign and rerun failures. |
| 4. Due and review | In a separately authorized bench phase prove two independent tagged DAC streams, and A1/A0 capture alone. Sweep rate pairs, compare sent and received samples and byte counts. Review all three tracks. | G3/G4. Record loss-free rates, skew and clocks on identified hardware. Owner accepts reports, exceptions, cost and a decision to start layout. |
| 5. Floorplan | Resolve V03 geometry, connector clearance, controls, test access, edge lanes and supply branches. Generate picture and interface table together. | Before routing, review every fence, crossing and electrical length budget. Demonstrate that the fence check rejects a trespass. |
| 6. Layout and review | Route copies of the full board inside approved fences. One integrator merges and routes interconnects. Extract loading, coupling, loop delays and returns. Rerun affected cases. | Clean ERC, DRC at all severities, §6 checks, netlist comparison and extracted simulations. Verify fit and header continuity on the three Dues before order. Deliver revision package and insulation checklist. Owner decides on an order separately. |
| 7. Build and validate | After approval check unpowered continuity and isolation, then current-limited power, bias, clocks, clamps, RX and streaming. Any TX test needs separate authorization. Start with a terminated, attenuated cable. | Verify per-unit RX correction before TX null and image tests. Check one-board loopback, two independent boards and spectrum with a suitable calibrated instrument. Record serial, assembly, Due, firmware, probes, results and remaining gaps. Owner accepts calibration note and review. |

Run checks of record in the pinned PCB image via `docker/pcb/run.sh`.
Use `hardware/afe-proto/simtools` for every deck. Record image identity,
versions, time and memory bounds. Save machine-written results. Break each
check once on purpose and retain its failure. A missing tool blocks the gate.

## 5. Owner decisions still needed

| Question | Recommendation |
|---|---|
| Which rates must run together, and are these host or pin rates? | Keep the requested ranges at the host. Specify mandatory pairs before G1. Allow host interpolation and decimation only after proving the wire rates. Keep the full RX-3 band and TX-5 limit. |
| What must the RX port survive, and under what conditions? | Specify maximum applied level, duration, source impedance, static exposure, power states and TX load faults. Include the +2 dBm TX endpoint into the stated 50 Ω system in the fault study. Keep external transmitters out of scope. |
| Are the working performance limits the acceptance limits? | Adopt §2. Apply RX-2 across the RX-3 offsets. Set gain tolerance, environment, calibration interval and the required link duration and clock spread before G1. Keep −100 dBm in 25 kHz. Add no preamp unless needed. |
| May manual gain replace electronic selection if it removes a type? | Allow two additional gain shunts only if C10426 disappears entirely and both gains pass. This extends the MC-11 exception. Keep both RF bands. Reject the quoted enable-only routing as proof of simultaneous operation. |
| What is the batch and spending cap? | Compare 5 and 20 first, then 100. Set the cap from the corrected all-in price. Keep the first order at most 20 and later orders at most 100. |

## 6. Layout and silk rules

[AFE §11.1 and D30](../../docs/afe.md) govern. Final D30(1c) supersedes
the keys and the older courtyard test in [version 2 §5](../../docs/afe-v2.md).

| Row | Status | Check on this shield |
|---|---|---|
| LR-1 | applies | One solid B.Cu ground, no split, slot or signal route planned. Stitch top ground. Give each SMD ground pad its own via. Use Basic 0603 0 Ω bridges after lane changes. Record length and crossed net. D24 allows ≤3 mm, two-via hops outside protected areas. Plan zero here. |
| LR-2 | adapted | One contiguous area per block. Follow RX from SMA to ADC and TX from DAC to SMA. Keep holds short. Put long runs on driven nodes. Stitch ground between paths. Keep power by 5V. |
| LR-3 | adapted | Holds, traps and amplifier inputs replace probe dividers. Minimize copper, avoid vias and adjacent traces, guard I/Q, mask leakage paths and shorten clamp returns. Extract stray and mutual capacitance. |
| LR-4 | applies | Feedback and gain selection at the inverting pin. Keep top pour ≥0.5 mm away and plane whole. Local 100 nF with adjacent ground via. Isolation at output. No ADC trace via. Include clamps, stack and V03 trace in the passing load. |
| LR-5 | adapted | Linear regulator candidate has no flying capacitor. Keep its loops local. If switching power is needed, restore the datasheet layout and 10 mm exclusion from converter and flying capacitor to high impedance, ADC and bias nets. |
| LR-6 | applies | Separate filtered branches from output capacitors to RX, TX, mixers and clock. Decouple at loads. Return through one plane. Test TX coupling into RX. |
| LR-7 | adapted | Both DAC feeds stay short. Keep TX load current local. Ground each SMA shell through its legs or several vias. Record lengths and check 50 Ω launches against the actual stack. |
| LR-8 | adapted | No ladder. Take separate quiet bias feeds from the buffer so TX current does not flow in RX bias copper. Group matched parts alike away from heat. |
| LR-9 | applies | SDA, SCL and clocks stay at edges outside analog zones. End divider outputs at mixer boundary pins. Static control only from closest edge to its own block with local RC. No crossing of holds, ADC or other channels. |
| LR-10 | applies | Minimum 0.15 mm track and space, 0.3 mm via drill. Check in KiCad 10.x. |
| LR-11 | adapted | Outline and name §7 blocks. Number by hundreds. Label reachable top test points, LOW/HIGH positions and SMA functions. Generate 1.0 mm Due names beside sockets from the pin table in the two overhang bands. Keep XIO labels beside that row. |
| LR-12 | applies | §11.1 jumps from 11 to 13. Use the implemented decoupling check in `hardware/afe-proto/pcbtools/rules.py:187–193` and `hardware/afe-proto/pcbtools/boards/v2.py:62`. Supply pad to IC pin ≤3.0 mm. |
| LR-13 | applies | 0/45/90° only. Legs ≥0.6 mm except breakouts within 0.8 mm of the same-net fine-pitch pad centre. Enter pads square. No transit over other pads. End and restart at connected pads. Electrical exceptions need a reason and exactly one match. Cleanup consumes no electrical margin. |
| LR-14 | applies | Straight 0/45/90° keep-outs. No slivers, scalloped rows or dead fingers. Top width ≥1.0 mm, clearance 0.3 mm, SMD thermals 0.3 mm gap and spoke. Stitch each island or delete it. Solid bottom width ≥0.5 mm. |
| D30 scope | applies | Only required text, outlines, pin 1 and polarity marks. No QR, arrows, arrowheads or leaders. Check the graphics too. |
| D30(1) | applies | 1.0 mm references at 0° or 90°. Clear pads and other courtyards. The old 0.25 mm preference guides placement only. |
| D30(1a) | applies | Move text alone after routing. Prove copper and footprints unchanged. |
| D30(1b) | does not apply | Superseded. No cluster keys, legend or exception list. |
| D30(1c) | applies | ICs, connectors including shunt headers, test points and diodes always on top first. Search above, sides, below, then turned sides, sliding along each. Others yield to F.Fab. Own body or pad and own text must each be nearer by ≥0.15 mm in both directions. Compare mandatory kinds within kind. |
| D30(1c) boxes | adapted | Plain rectangles, 1.2 mm corner names. A silk rectangle may omit a stray without changing its routing fence. Centre each SMA in an equal-margin box with vertical labels on the west. Separate input and output. There is only one input. |
| D30(2) | applies | Same-type connectors get identical local reference and function orientation and offsets within 0.05 mm, including selector headers. |
| D30(3) | applies | Fabrication script emits one public folder per revision. Include offline single-file interactive HTML BOM with highlighting, assembly PDF with every reference inside its F.Fab outline, BOM and short README naming board, revision and files. Pin and hash InteractiveHtmlBom in the image. |
| D29 identity | applies | One board configuration sets NAME = COPPIA, MODEL = SDR-1, REV = A. Generate all titles and COPPIA-SDR-1-REVA-* names. Top outside blocks and bands, 2.0 mm name, 1.2 mm model and revision, S/N beside filled 10 × 3 mm box. Key calibration by serial. Bottom JLCJLCJLCJLC at 1.0 mm. |

Reuse [pcbkit](../pcbkit/README.md) with one [configuration](../pcbkit/CONFIG.md).
Read pcbnew arrays in the explicit mm, y-up `FRAME`. Call `board.require`
for [added fields](../pcbkit/ARRAYS.md). Use body shapes and pads, excluding
F.Fab text. Record effective settings. Run plane, hops, sensitive nets,
pour gap, keep-out, decoupling, geometry, fill, blocks, test points,
designators and two-way checks. Use the shared labels, pinlabels, outlines,
silk, proof, fab and ibom tools. Add only SDR-specific checks such as
clock paths, bias and supply sharing, identity, crossings and pin ownership.
Check every decidable rule by program. Inspect probe and shunt access on the stack.

## 7. First floorplan and interface list

Top view, adjacency only *(check)*. USB and jack are west, outside the
shield. The RF end projects about 15 mm east of the Due. MC-1 adds the bands
to the 53.34 mm depth in the early AFE sketch.
One filter set serves both directions through the port switch. Its fit is unproved.

```
                        100 mm along the Due
       +----------------------------------------------------------------+
       | 4.5 mm band for Due names                                      |
       | PWMH0                 PWML0              COMMUNICATION0        |
       |----------------------------------------------------------------|
       | identity   | CLOCK    synthesizer and dividers      | X |      |
 west  |            |----------------------------------------| I | RX IN| east
 USB   |            | RX mixer and holds   |                 | O | SMA  |
 jack  |            | RX I/Q               |   FILTER        | 0 |      |
       |            |----------------------|   LOW and HIGH  |   |      |
       | POWER      | ADC clamps  | TX I/Q | and port switch |   |TX OUT|
       | and bias   |             | TX mixer and reservoirs  |   | SMA  |
       |----------------------------------------------------------------|
       | POWER0              ADCL0         ADCH0          standoff      |
       | 4.5 mm band for Due names                                      |
       +----------------------------------------------------------------+
```

Reserve an edge corridor beside XIO0 for the TX divider to meet the
TX mixer. Keep the RX divider at the north edge. The difficult crossing
is the RX launch past the digital corridor. First try placing the
divider above that exit and bring the mixer up to the same boundary.
Reject a clock through the filter. Verify the two RF exits through
XIO0 against actual stack pads, return paths and standoff clearance.
The [V03 table §2](../afe-proto/docs/due-header-table.md) gives
2.54 mm pitch and 1.6764 mm pad diameter on the Due. That leaves
0.8636 mm between pads there. The shield footprint and 50 Ω line
width still need checking.

| Fence and references | Contents and signal order | Labelled top test points |
|---|---|---|
| FILTER 1xx | LOW/HIGH shunts and filters, port switch, both mixer feeds | TP101 RF after selection |
| RX 2xx | Mixer, four holds, paired gain and anti-alias stages, isolation and clamps | TP201 RX_I and TP202 RX_Q at ADC pins |
| TX 3xx | DAC followers and reconstruction, inverses, reservoirs, mixer | TP301 I+, TP302 Q+, TP303 TX_RF before filter |
| POWER 5xx | 5V entry, local regulator, star branches and bias buffer | TP501 5V, TP502 3V3, TP503 BIAS, TP504 GND |
| CLOCK 6xx | Crystal, synthesizer, spare output header and two dividers | TP601 CLK0, TP602 CLK1, TP603/604 RX selects, TP605/606 TX selects |
| EDGE 7xx | Fixed stacking sockets and support hardware. Treat as the integrator's perimeter fence. | TP701 SDA, TP702 SCL |
| RX IN 8xx | J801 SMA, static bleed and limiter | TP801 RX_LIM at protected launch |
| TX OUT 9xx | J901 SMA and shell return | TP901 TX_OUT at connector |

Use pads on the signal path without long stubs. Include probe capacitance
in test cases. Keep both bands clear of top tracks, vias and pour.
Bottom ground extends to edge clearance. Confirm support and cable clearance.

### Proposed crossings

One row per crossing below. Names describe functions. All signals use F.Cu.
The source block owns its exit and the destination owns its entry.
The integrator owns the run between them. No width, bridge or point is
approved yet. Controls depend on the gain and port choice.
CLK0, CLK1 and the CLK2 header stay inside CLOCK. If the bias source
splits, give both outputs their own labelled pad.

| Net | From | To | Constraint |
|---|---|---|---|
| 5V_DUE | EDGE | POWER | Short feed |
| 3V3_RX | POWER | RX | Quiet branch |
| 3V3_TX | POWER | TX | Separate driver current |
| 3V3_RX_MIX | POWER | RX | Switch branch |
| 3V3_TX_MIX | POWER | TX | Switch branch |
| 3V3_CLK | POWER | CLOCK | Keep switching current local |
| BIAS_RX | POWER | RX | Separate bias return to source |
| BIAS_TX | POWER | TX | Include inverter load |
| GND | All | All | Integrator, one B.Cu plane |
| SDA | EDGE | CLOCK | North edge |
| SCL | EDGE | CLOCK | North edge |
| RX_SEL0 | CLOCK | RX | Divider at mixer boundary |
| RX_SEL1 | CLOCK | RX | Check skew against SEL0 |
| TX_SEL0 | CLOCK | TX | Divider at mixer boundary |
| TX_SEL1 | CLOCK | TX | Check skew against SEL0 |
| RX_LIM | RX IN | FILTER | Through XIO0 corridor |
| RX_RF | FILTER | RX | Include protection |
| RX_I | RX | EDGE | A1, driven side |
| RX_Q | RX | EDGE | A0, driven side |
| TX_I | EDGE | TX | DAC0, load budget |
| TX_Q | EDGE | TX | DAC1, load budget |
| TX_RF | TX | FILTER | Local load loop |
| TX_FILTERED | FILTER | TX OUT | Through XIO0 corridor |
| RX_EN *(check)* | EDGE | RX | Static, safe reset state |
| TX_EN *(check)* | EDGE | TX | Default disabled in hardware |
| GAIN *(check)* | EDGE | RX | Both channels together if electronic |

Use [floorplan.py](../afe-proto/kicad/floorplan.py) and its
[table](../afe-proto/kicad/floorplan_table.md) as the contract pattern.
Before routing, one data set must draw all fences, fixed pads, keep-outs
and corridors and emit every crossing's net, endpoint blocks, edge point,
layer, width, bridge, owner and reason. Resolve every pending pin and
split branches into actual net rows. Reject any block edit outside its
fence or inside another. If the two-layer plan fails, show the blocked
lanes, clearances, orientations and bridge attempts to the owner.
No automatic layer change.
