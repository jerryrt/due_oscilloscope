# COPPIA SDR-2 REV A · VHF/UHF shield · Phase 1

**Reject the LTC5584, ADL5385 and LMX2571 combination.** At 5 V the
receiver IC alone needs at least 174 mA against 100 mA for the shield.
Both RF ICs need at least 4.75 V. The Due may supply 4.50 V.
Keep two layers. No evidence yet requires four.

Start with a self-contained receiver for 2 m and 70 cm. Compare lower-power
I/Q receivers with a pair of passive mixers and an on-board quadrature
oscillator. Neither route has passed. The Due streams the two analog
channels. The host does the signal processing. Transmit is in scope and follows
receive.

The [radio brief](../../docs/sdr-shield-vhf.md) sets the interface and test
order. The [link study](../../docs/rf-link.md) explains why samples must
pass through the Due. The [HF brief](../../docs/sdr-shield.md) is context
only. Nothing is designed or measured here. *(check)* marks a proposal,
estimate or unverified input.

## 1. What carries over

[AFE decisions](../../docs/afe.md#16-decisions-for-the-owner) and
[version 2](../../docs/afe-v2.md) apply by function. Where a row mixes a
general rule and a scope value, the last column gives the boundary.

| Decision | Status | Consequence |
|---|---|---|
| D1 | Does not apply | D18 dropped the narrow scope range. |
| D2 | Does not apply | RX needs analog anti-alias filtering. |
| D3 | Does not apply | Scope bandwidth says nothing about RF or I/Q bandwidth. |
| D4 | Does not apply | No AWG bypass. Reconstruct DAC signals if TX is fitted. |
| D5 | Does not apply | No precision channel or tee calibration. |
| D6 | Applies | Leave AREF, JR1 and BR1 alone. No reference feed. |
| D7 | Applies | Reserve 300 mA for the Due. This is a budget. |
| D8 | Conflicts | Use edge SMA for RF in place of three BNCs. Keep the end away from USB. |
| D9 | Does not apply | Radio modes determine rates. |
| D10 | Applies | JLC assembles the electronics. Price headers and mechanical work too. |
| D11 | Does not apply | No tap ladder. Leave spare analog pins free. |
| D12 | Applies | Two layers from the first round. Prove any impasse. |
| D13 | Applies | Cheapest compliant part. The 10 MHz ceiling belongs only to the AFE. |
| D14 | Applies | Edge buses. Only static selects may enter their own block directly. |
| D15 | Applies | Basic passives carry over. No ADS1115 or scope accuracy changes. |
| D16 | Applies | Share a dual across I/Q only after checking coupling. No 5 MHz slew target. |
| D17 | Applies | Count all noise reaching the sampling capacitor, including folding. |
| D18 | Does not apply | Scope range removal sets no RF gain range. |
| D19 | Does not apply | No scope drift or differential accuracy allocation. |
| D20 | Applies | Specify analog bandwidth at the ADC pin. Check sampled response separately. |
| D21 | Does not apply | No staircase or ladder warm-up test. |
| D22 | Does not apply | AWG noise gives no TX noise limit. |
| D23 | Does not apply | No precision converter to synchronise. |
| D24 | Applies | Exhaust lane and orientation choices before a crossing. See LR-1. |
| D25 | Does not apply | No ratio jumper. SDR-1's filter jumper exception does not transfer. |
| D26 | Applies | Add common errors linearly. Combine independent errors by root sum square and show the linear total. Never discount hard ratings. |
| D27 | Applies | Single Basic before extra placements. Reuse types before adding Extended. |
| D28 | Does not apply | No fixed capacitor count or approved radio substitution. |
| D29 | Applies | One identity source for every output. |
| D30 | Applies | Use the final silk rule and revision package in section 6. |
| V2-1 | Does not apply | No scope or AWG negative rail requirement. Make any rails locally. |
| V2-2 | Applies | Dual op-amps only. Check recommended supply limits and explain spare halves. |
| V2-3 | Applies | Check Basic status and actual tolerance for each passive. |
| V2-4 | Applies | Compare costs by block at 20 and 100. |
| V2-5 | Applies | Calibration only. Any wire must be safe in every position and verified by the host. None assumed. |
| V2-6 | Does not apply | Scope and AWG ranges are unrelated to RF levels. |
| V2-7 | Applies | Start without analog switches. Compare fixed filtering first. Bring any unavoidable RF selector and its cost to review. |
| V2-8 | Does not apply | No separate DC converter. |
| V2-9 | Applies | Price to the agreed band and mode limits only. See D13. |
| D-V2-1 | Applies | Owner sets the radio target against a priced comparison. |
| D-V2-2 | Does not apply | No hardware scope subtraction. |
| D-V2-3 | Does not apply | Determine I/Q drift and recalibration from radio errors. |
| D-V2-4 | Does not apply | No 51 Ω concession for an RF launch. |
| D-V2-5 | Does not apply | No sense ratio wire. |
| D-V2-6 | Does not apply | No reference ADC. |
| D-V2-7 | Does not apply | No AWG short rating to inherit. |
| D-V2-8 | Does not apply | No AWG swing target. |
| D-V2-9 | Does not apply | No 1 MΩ input. |
| D-V2-10 | Does not apply | No mandated REF3030E bias. |
| D-V2-11 | Applies | Cost and proven dual sharing carry over. See D13. |
| D-V2-12 | Applies | Protect pins through reset in hardware. No inherited AWG fault waiver. |
| D-V2-13 | Does not apply | No ladder checks or fit. |
| D-V2-14 | Does not apply | No sense pair. Prove any assumed I/Q tracking independently. |
| D-V2-15 | Does not apply | No AWG offset return. Check oscillator coupling instead. |
| D-V2-16 | Does not apply | No locked rail capacitor. Compare effective capacitance, loss and cost. |
| D-V2-17 | Does not apply | No scope compensation pair or AWG range. |
| D-V2-18 | Applies | Fabrication changes advance the letter. BOM-only changes advance the assembly suffix. |

## 2. Requirements and header pins

| ID | Limit or test | Basis |
|---|---|---|
| R1 | One shield on one stock Due. Zero SDR-1, AFE or external IF stages. | Same converter pins. Swap shields. |
| R2 | Cover 130–175 and 420–450 MHz *(check)*. Start at 435 MHz. | Radio §1, §8. Exact edges open. |
| R3 | One 50 Ω RX SMA. Clamp and limit before gain. Select the band, convert to two analog channels, filter and scale to 0 V through actual AREF. | Radio §3. Check 3.20–3.30 V AREF corners. |
| R4 | Two 12-bit samples per I/Q pair. At 90 MHz, 523,255 pairs/s is the converter ceiling. About 500 kHz complex span *(check)* before filter losses. | AFE §4 and radio §4. Measure usable span. |
| R5 | Start 10–20 kHz off the local oscillator (LO) *(check)*. Host removes DC and corrects gain, phase and about 0.95 µs skew per tuning. | Radio §4. Verify both sides of the LO. |
| R6 | One direction active at a time. RX first. TX uses two DACs, about 0.55–2.75 V, reconstruction, differential drive as needed, RF filtering, pad and separate 50 Ω SMA. | Radio §1–3. Correct Q's one-trigger delay on the host. No inherited HF output power. |
| R7 | Zero sample accesses by the CPU. DMA throughout. Flag every gap. Keep all three firmware tracks equivalent. | [Architecture](../../docs/architecture.md) and project invariants. |
| R8 | Only 4.50–5.25 V at 5V. Zero load on 3V3, IOREF and AREF. Zero Due changes. | PW-1, PW-5, PW-6. Include USB path drop and fuse derating. |
| R9 | At most 100 mA shield input in normal operation. Design for 400 mA total. Combined ceiling 450 mA. | PW-1, D7. Check each active mode with all other loads present. |
| R10 | At most 20 mV ripple at amplifier supply pins. Added noise at Due 3V3 and AREF at most 0.3 mV rms over DC–1 MHz. Use the square root of the difference of squared readings. | PW-2, PW-4. Fix or filter switching lines and count their residue at the converters. |
| R11 | Keep converter pins within −0.2 to 3.45 V through reset, brownout and power-off. Driver supplies at most 3.45 V. Zero valid samples before bias and lock settle. | PR-2, PW-7. No 15 s scope timer or PW-3 AWG short spec. |
| R12 | Two layers. One continuous bottom ground. 100 × 62.34 mm shield with two 4.5 mm bands free of top copper and vias. | MC-1 amended, MC-3. See section 7. |
| R13 | Pass every edge pin through stacking sockets. Zero hidden connections or blocked sockets. Check continuity and mating geometry on all three Dues before ordering. | MC-4, MC-5, MC-7, MC-9. Inspect actual fit and repeat electrical checks on each Due after assembly. |
| R14 | All external connections on shield. Zero normal jumpers or Due loop wires. Optional parts have unfitted footprints or Due control. | MC-10, MC-11. Use a protected external RF cable for any later loop. |
| R15 | One JLC assembly side, passives ≥0603, zero BGA. At most two dual op-amp types, prefer one. | MC-12, V2-2. |
| R16 | Zero Extended passives where Basic can meet the requirement. Price 20 and 100 complete units on JLC domestic service. | MC-12, V2-3/4, D27. |
| R17 | KiCad 10.x and matching libraries. Zero unlicensed model copies. Record source, licence, hash and validation for each model. | MC-6. Only redistributable models in tree. Document fitted data and license project models CC BY-SA 4.0. |

**First pin table.** [V03 header extraction](../afe-proto/docs/due-header-table.md)
gives the mating names. Confirm against the [reference](../reference/arduino-due/v03/)
and physical boards. These assignments stand alone.

On the analog header the V03 net names are Due labels, not ADC channel numbers:
A0 is `ADCL0.1`. Check a pad by its SAM3X port.

| Header.pad | Due label | Shield use |
|---|---|---|
| POWER0.5 | 5V | Sole feed |
| POWER0.6, .7, PWMH0.7, XIO0.35, .36 | GND | Common plane |
| ADCL0.2 | A1 / AD6 | RX I first |
| ADCL0.1 | A0 / AD7 | RX Q second |
| ADCH0.5 | DAC0 | TX I |
| ADCH0.6 | DAC1 | TX Q |
| PWML0.6 | D5 | Software SPI clock *(check)* |
| PWML0.7 | D6 | Software SPI data out *(check)* |
| PWML0.8 | D7 | Software SPI select *(check)* |
| PWML0.5 | D4 | Lock or readback *(check)* |
| POWER0.2, .4, PWMH0.8 | IOREF, 3V3, AREF | Pass only |
| All remaining edge pads including XIO0.1/.2 | Due names | Pass only, including unused options |

Hardware SPI is on the interior six-pin SPI0. Leave it unmated under MC-1.
Check 3.3 V logic thresholds, startup states, pin conflicts and timing before
freezing the edge bus. Expand every pass-through row for the silk generator.
If the receiver needs a different bus, revise this table before any wiring.
Any additional enable or band select needs its own pin row and reset state.

## 3. Conflicts and risks, worst first

| Rank | Evidence | Decision or proof needed |
|---|---|---|
| 1. Power fails in RX | [LTC5584 p. 3](https://www.analog.com/media/en/technical-documentation/data-sheets/5584f.pdf#page=3) needs 4.75–5.25 V. At 5 V with trims off it draws 174/194/214 mA minimum/typical/maximum. With trims on, 180/200/220 mA. The brief's 180 mA is no budget. | At 4.50 V the feed is 0.25 V short. At 5 V even 300 + 174 = 474 mA exceeds 450 before the LO. Even perfect conversion of 4.50 V × 100 mA gives only 0.45 W against 5 V × 174 mA = 0.87 W. Reject even RX-only. |
| 2. TX independently fails | [ADL5385 pp. 1, 6](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5385.pdf) needs 4.75–5.5 V and 215 mA typical, 240 mA maximum. | 300 + 215 = 515 mA before LO, even with RX off. |
| 3. Converter exposure | With 100 Ω pull-ups the LTC5584 outputs sit near 5 − 1.5 = 3.5 V, already 0.20 V above 3.30 V. ADL5385 inputs want 0.50 V bias, below even the nominal DAC low end. | No direct connections. Budget differential swing, level shift, DC error, clamps, overload, reset and unpowered injection for each replacement. Require an agreed RF overload level. |
| 4. Layer claim unproved | Radio §5 assumes four layers. Its 50 Ω estimate is about 3 mm on 1.6 mm two-layer FR4 *(check)*. V03 XIO0 pitch is 2.54 mm. Even the bare 3 mm line exceeds the pitch. | Keep launches, preselection and conversion together east of XIO0 if they fit. Test a thinner two-layer stack and grounded coplanar lines with the actual SMA, mask, tolerances and pour rules. Width alone proves no need for four. |
| 5. Cost unproved | Radio §2 quantity-one USD *(check)* gives 19.31 + 16.42 = 35.73 RX and +17.26 = 52.99 with TX. Two or three distinct IC types before filters, LNA, reference, regulators, drivers or PCB. | Reject as a cost baseline for production. These are distributor snapshots. Neither the link study's $20 parts-and-PCB goal nor AFE pricing binds SDR-2. No JLC class or landed saving follows from them. |
| 6. LO plan incorrect | ADL5385 divides by 2. TX needs 260–350 and 840–900 MHz, RX near 1×. [LMX2571](https://www.ti.com/product/LMX2571) covers 10–1344 MHz. | Retuning fits these bands in principle. 1.1 GHz TX needs 2.2 GHz and fails. Verify reference, LO drive, phase, harmonic filtering, lock and leakage. |
| 7. Window and images | 523,255 pairs/s gives ±261.63 kHz. A centred 500 kHz span leaves only 11.63 kHz each side to Nyquist. Moving that whole span up 20 kHz puts its edge at 270 kHz. Skew at 250 kHz gives 360 × 250,000 × 0.95 µs ≈ 85.5°. | Specify useful span and alias rejection before choosing filters. Offset the wanted channel within the window. Host correction cannot undo aliasing. Verify gapless 2 × 2 × 523,255 ≈ 2.09 MB/s RX payload. Independent dual DAC streaming still needs proof. |
| 8. Satellite near DC | Radio §6 gives 435.075 and 435.175 MHz *(check)*, 100 kHz apart. Predicted Doppler ±10.2 kHz at up to 145 Hz/s *(check)* exceeds a fixed 10 kHz offset. | Compare both with RTL-SDR first. Try 20 kHz offset and host tracking. Only 9.8 kHz remains to DC at worst before occupied half-width and LO error. Measure flicker noise and drift. |

For scale, assume a local linear regulator and the 39 mA LO example below
*(check)*. With the Due allowance, typical RX reaches 300 + 194 + 39 =
533 mA. TX reaches 300 + 215 + 39 = 554 mA. Both exclude baseband,
reference and regulator overhead. The 500 mA USB fuse rating in PW-1
does not increase the 100 mA allocation.

**Standalone route screen.** Every candidate must include its own clock,
conversion, protection, gain and baseband on this shield.

| Route | Disposition |
|---|---|
| Radio §9 converter feeding SDR-1 | Exclude. A 28 or 14 MHz IF still needs the absent HF mixer, oscillator and I/Q stages. The same applies to the 407 MHz LO proposal for 70 cm. The shared pins prevent stacking. Rebuilding all those stages here would be a new two-conversion design. |
| HF switch clock copied locally | Exclude. Four times 145 MHz is 580 MHz, above the cited Si5351 ceiling of about 200 MHz. |
| RTL-SDR and FM module, or packet radio | Exclude as signal paths. Zero analog I/Q pairs through the Due. Keep RTL-SDR as an independent check. |
| Other integrated options in radio §2 | The quoted 180 mA ADL5387 and 350 mA at 3.3 V ADRF6850 *(check)* also fail the direct or energy budget. Check lower-power parts from primary data before costing. |
| Two passive mixers per direction | Compare for RX first. Two ADE-1s at $13.46 total *(check)* reuse one type. The 870 MHz ÷ 6 phase plan addresses 145 MHz only. A direct 435 MHz Si5351 output is out of range. |
| Standalone dual-band comparison *(check)* | Screen an integrated low-power analog I/Q receiver against two passive mixers with a local LO at twice RF and a quadrature divider. 260–350 and 840–900 MHz fit the LMX range. Prove divider speed, balanced drive at both mixers, loss, noise and total current. No reliance on a harmonic or an HF board. |

**What could fit instead?** These are tests for phase 3, with no part selected.

| Candidate | First calculation | What could rule it out |
|---|---|---|
| Passive pair | [ADE-1+](https://www.minicircuits.com/WebStore/Mixers.html) covers 0.5–500 MHz with IF down to DC. Two +7 dBm drives need about 10 mW total at the ports before losses. | [LMX2571 pp. 4–5](https://www.ti.com/lit/ds/symlink/lmx2571.pdf#page=5) needs a local 3.15–3.45 V supply. At 480 MHz the four example settings draw 39–51 mA typical. With linear regulation that leaves 49–61 mA before regulator losses *(check)*. Include divider, LO buffers, LNA, reference and I/Q drivers. No guaranteed maximum follows from those examples. |
| Integrated RX | [CMX994 family pp. 54–55, 61](https://cmlmicro.com/Content/Downloads/CMX994_994A_994E_994G_ds.pdf#page=54) lists 80 mA maximum RX plus up to 3.5 mA bias at 25 °C. Linear regulation leaves at most 16.5 mA in that budget before oscillator and external loads. | Adding even a 39 mA synthesizer to those allowances gives 122.5 mA. Evaluate its internal PLL option and all support currents first. Check coverage, control bus, package and stock. The example 88 kHz post-mixer corner is too low for ±250 kHz. Verify filter options. |

At the brief's single-unit prices the passive pair plus synthesizer would
be $13.46 + $16.42 = $29.88 *(check)*. Only $5.85 separates that from
the rejected RX pair before extra drive and divider parts. Verify the
exact mixer suffix. Neither comparison establishes a production price.

**Price gate.** For each block list fitted count, distinct LCSC numbers,
dated JLC page, stock, Basic/Extended class and price. Deduplicate fees
across blocks. Include PCB, setup, stencil, placements, headers, SMA and
support hardware. Try one Basic value, then Basic combinations. Reuse
existing types before a new Extended type. No passive has yet been shown
to lack a Basic solution. Check RF inductors for Q and self-resonance,
capacitors for loss and bias, and any balun, resonator or SAW for availability.
Show the failed Basic alternatives before asking for an exception.
Check more than price. A series combination that meets nominal value
can fail from pad capacitance at 450 MHz.

| Possible owner change *(check)* | Types it could remove | Evidence still needed |
|---|---|---|
| R2, two bands to 420–450 MHz only | VHF-only filter values and band selector if otherwise unique | Compare both bills and lost coverage. No saving claimed for shared types. |
| R4, about 500 kHz to the selected modes' measured span | A faster second dual type or extra filter values only if the comparison shows it | Report new span, alias limits, removed part numbers and net savings before a decision. |

## 4. Work after Phase 1

Follow the [AFE gates](../../docs/afe-plan.md) for each round. A failed
simulation changes the circuit. Rerun it against the same limit.

| Phase | Work | Gate |
|---|---|---|
| 2. Inputs | Set band, modes and acceptance limits. Obtain Due windows, load models, noise, skew, reset and pin data. Validate RF data, stack and model licences. | Every input has units, source and test. Pin the KiCad 10.x, ngspice and Python image by checksum. Smoke-test models. |
| 3. Architecture | Compare standalone candidates. Calculate worst-case gain, noise, blockers, images, LO, ADC settling, filter loss, current and type costs by script. | Every ID allocated. No negative budget. Owner resolves scope and any priced relaxation. |
| 4. Circuit and simulation | Simulate supply, control and LO, RF protection and filtering, conversion, I/Q and any approved TX. Then integrate. Include tolerances, temperature, coupling, aliasing, transient loads, faults and power sequences. | Before placement, review each block and the whole. Record netlists, models, tools, stimuli, worst results and limits. Independently rerun corners plus a new case. Name a bench test for each model gap. No skipped block passes. |
| 5. Contract | Generate the scaled floorplan and crossing table from one data set. Check access, impedance, isolation, mating and return paths. | Reviewed fences and complete interfaces before routing. Demonstrate a failing fence check. |
| 6. Layout and review | Route within fences. Integrate. Extract parasitics including SMA launches, pads and headers. Rerun affected simulations. Generate revision package and unpowered checklist. | All-severity ERC/DRC clean, LR and fence checks pass, simulations pass, V03 continuity confirmed. Review actual stack, price and fit before any order. |
| 7. RX validation | After approval, check insulation, then current-limited power, rails, lock, baseband DC and I/Q. Use a calibrated source for sensitivity, overload, image and gain. | Log serial, assembly, Due, firmware, probes and setup. Verify each band and each Due. Compare RTL-SDR and shield on JAMX01 after bench limits pass. |
| 8. Review and TX | Deliver host calibration by serial, results and residual risks. Then build and check TX: phases 2–6 and independent DAC playback first. | RX accepted independently. Owner's word and the licence rule of radio brief §7 before TX construction or operation. No transmission in this plan. |

Radio §8 proposes a scope for baseband and a Pluto source at 435 MHz.
Its stated 325 MHz lower edge leaves 2 m uncovered. Borrow a suitable
calibrated VHF source. Check LO leakage, harmonics and spurs with a
protected receiver. Verify the proposed 20–30 dB attenuation *(check)*
against actual levels and receiver limits first. A comparison receiver
alone cannot certify absolute levels.

## 5. Owner choices

| Question | Recommendation |
|---|---|
| Which coverage earns its cost? | Compare both R2 bands first. Keep 435 MHz reception essential. Drop 2 m only on a priced owner decision. Defer continuous 50 MHz–1.1 GHz. |
| What should count as useful reception? | Prioritise FM voice, Robot 36 SSTV and 9600 baud BPSK. Decide whether both satellite channels must fit at once. Prefer one at a time unless simultaneous capture matters. |
| What signals must it tolerate and resolve? | Name the weakest wanted signal, strongest local interferer and maximum antenna input for the intended site. Use a recorded RTL-SDR comparison there to set sensitivity, blocking, image, leakage and spur limits before design. |
| What assembled price and run size are acceptable? | Set the ceiling from the cheapest compliant RX comparison at 20 and 100. Require a separate TX increment and vote on each type-saving change. |

## 6. Layout and silk

[LR source](../../docs/afe.md#111-layout-and-routing), [version 2 §5](../../docs/afe-v2.md#5-layout-and-routing)
and D30 (1c) govern. Distances below are in mm.

| Rule | Status | SDR-2 implementation and check |
|---|---|---|
| LR-1 | Applies | One uncut B.Cu ground, no split. Stitch top ground and give each SMD ground pad its own via. Start with zero bottom signals. After placement options, bridge a crossing over sensitive copper on top with Basic 0603 0 Ω. Elsewhere only, D24 allows ≤3 mm and two vias outside fences without cutting returns. Log every length and crossed net. |
| LR-2 | Adapted | Run each direction once through contiguous blocks. Short RF paths and guarded I/Q lanes. Long runs only on buffered nodes. Keep power at 5V and shield LO separately from mixers. |
| LR-3 | Adapted | No scope divider. Keep high-impedance filter and mixer nodes small, guarded, via-free and away from neighbours. Mask leakage paths. Minimise clamp loops. Extract stray and mutual capacitance. |
| LR-4 | Applies | Feedback at the inverting pin, shortest node, ≥0.5 top ground setback, solid plane. 100 nF at each amplifier supply with adjacent ground via. Output isolator at pin. No ADC vias beyond header. Rerun with clamp, header, trace and Due load. |
| LR-5 | Adapted | If switching, follow vendor loop placement. Keep high impedance, ADC and reference copper ≥10 from switcher and flying capacitor. Check RF spurs from all converters. |
| LR-6 | Applies | Star each supply at output capacitors. Separate filtered branches to LO, RF and each baseband load. No shared TX load path. One plane for all returns. |
| LR-7 | Adapted | Short DAC paths and local TX loop. Terminate at the SMA. Ground shells locally with multiple vias or plated legs. Record lengths and model 50 Ω RF lines and launches. The AWG lumped-line assumption fails here. |
| LR-8 | Does not apply | No ladder, precision ADC or AREF feed. If a bias is shared, give sense and load separate paths. |
| LR-9 | Applies | Clock and data stay by edge sockets or bare edge outside analog areas and LR-5. Only static control enters its own zone directly with local RC. Never cross ADC or sensitive nodes. LO is a shielded RF path. |
| LR-10 | Applies | ≥0.15 trace and space, ≥0.30 via drill. Check JLC process and RF package escape at these limits. |
| LR-11 | Applies | One named and outlined area per function. Number and probe by block. Generate 1.0 Due pin names beside each long-edge socket in the bands. Label XIO0 locally. See D30. |
| LR-12 | Applies | [Checker alias](../afe-proto/pcbtools/README.md) for LR-4 decoupling. Section 11.1 skips this number. Use [AFE's 3.0 maximum](../afe-proto/pcbtools/boards/v2.py) from capacitor pad to supply pin. Check RF data sheets for tighter limits. |
| LR-13 | Applies | 0/45/90° copper. Legs ≥0.6 except fine-pitch breakout within 0.8 of same-net pad centre. Enter pads square. End and restart at connected pads. No foreign pad crossing. Each electrical exception must match exactly one finding with a reason. No margin spent on cleanup. |
| LR-14 | Applies | Straight 0/45/90° keep-outs over clusters. No slivers, clearance scallops or dead fingers. Top ≥1.0 wide with 0.3 clearance and 0.3 thermal gap and spoke. Stitch each island or remove it. Solid bottom ≥0.5 wide. Include fill in RF extraction. |
| D30 scope | Applies | Only block boxes and names, references, pin 1 and polarity marks, connector, pin and TP labels and identity. No arrows, arrowheads, leaders or QR. Check graphics too. |
| D30 (1) | Applies | Designators 1.0 high, 0° or 90°, clear of pads and other courtyards. The old 0.25 courtyard preference guides placement. Final test below. |
| D30 (1a) | Applies | Move text only after routing. Prove identical copper, parts and netlist. |
| D30 (1b) | Does not apply | Superseded. No cluster keys, legends or named label exceptions. |
| D30 (1c) | Applies | Always print IC, connector, test point and diode references on top silk. Place these first. Others go to F.Fab if ambiguous. Check both text to part and part to text against bodies and pads by ≥0.15. Mandatory kinds compete only within kind. Search above, sides, below, then rotated sides, sliding on each. |
| D30 (1c) blocks | Applies | Plain rectangles with 1.2 corner names. Break lines cleanly around pads and markings. A silk rectangle may omit a part within its routing fence. No stray inside another block. |
| D30 (2) | Adapted | Centre each SMA in an equal-margin box. Put reference and RX IN or TX OUT vertically in its west margin. Separate input and output. Match orientation and local offsets to 0.05 for every connector of one type. |
| D30 (3) | Applies | Fabrication script builds one public folder per revision. Include offline self-contained clickable HTML BOM, assembly PDF with every reference inside its F.Fab outline, BOM and short README naming board, revision and files. Pin and hash InteractiveHtmlBom in the image. No build-time fetch. |

**Identity.** One board configuration supplies `NAME`, `MODEL`, `REV`
to both title blocks, silk, reports and file names. Use `COPPIA-SDR-2-REVA-*`.
Outside blocks and bands print COPPIA at 2.0 mm, SDR-2 REV A at 1.2 mm
and S/N beside a filled 10 × 3 mm box. Key calibration to that serial.
Bottom silk takes `JLCJLCJLCJLC` at 1.0 mm. Copper, drills, outline, mask
or silk changes advance the letter, skipping I, O, Q, S, X and Z.
Value or BOM changes alone use `ASSY_REV` A.1, A.2 and so on.

## 7. First block floorplan

Top view, relative positions only *(check)*. Use MC-1's amended outline
over V03. Leave the USB and jack end clear. Support the far overhang
at the nearest Due mounting hole. The drawing includes the TX blocks.

```text
            north overhang · Due pin names · no top copper
       +-------------------------------------------------------------+
       | PWM and communication sockets    EDGE control      |        |
       |                digital lane along north edge       | LO     |
 USB   |                                                    |        |
 jack  |   identity       RX BASEBAND        I/Q       XIO0 | RX RF  | RX IN
 clear |                  near A1 A0                   2x18 |        |
       |   POWER                         TX BASEBAND        | TX RF  | TX OUT
       |   near 5V                       near DAC0 DAC1     |        |
       | power sockets        analog and DAC sockets        |        |
       +-------------------------------------------------------------+
            south overhang · Due pin names · no top copper
```

XIO0 runs north to south. The first trial keeps carrier lines on its east
side. That strip is tight. With the [AFE outline example](../afe-proto/kicad/floorplan.py)
ending at 117 mm and the outer XIO0 column at 96.52 mm, only 20.48 mm
remains from pad centres to edge before socket, labels and SMA bodies.
At 1.6764 mm reference pad diameter, the nominal gap between rows is
2.54 − 1.6764 = 0.8636 mm. Subtract two 0.15 mm clearances and only
0.5636 mm remains for a trace. Recompute with actual stacking pads.
Test low-frequency lanes there, including return continuity and coupling
to unused digital pins. Keep the bus at the north end. If this fails,
reorient parts and compare alternative two-layer launches and placements.
Show failing widths, lengths, clearances, return discontinuities or
isolation against limits and cost to the owner before any layer change.

| Fence and range | Contents in signal order | Labelled top test points with shield fitted |
|---|---|---|
| RX RF 1xx | RX SMA, limiter, preselector, gain if needed, quadrature conversion, local buffering | TP101 RX I and TP102 RX Q at buffered exit |
| RX BASEBAND 2xx | Differential conversion as needed, matched gain and anti-alias filters, isolation and clamps | TP201 A1, TP202 A0 |
| LO 3xx | Local reference, synthesizer, harmonic filtering, quadrature or differential drive as needed | TP301 lock or buffered reference monitor |
| POWER 4xx | 5V entry, local regulation, star outputs | TP401 5V, TP402 local rail, TP403 GND, one more per extra rail |
| EDGE 5xx | Stacking sockets and north control lane | TP501 select |
| TX BASEBAND 6xx | DAC buffers, reconstruction and bias | TP601 TX I, TP602 TX Q |
| TX RF 7xx | Modulation, output filter, pad and TX SMA | TP701 filtered output before pad |

Keep probe pads in line. Model pad loading. Leave probe access outside
any shield lid. The edge sockets are fixed mating features. Give the
control lane its own contiguous fence and treat sockets as boundary ports.

**Provisional crossings.** Use the passive pair to test space for two
LO phases. The divider belongs to LO. Each signal uses
F.Cu, ground uses B.Cu. No bridge is assumed. The named owner specifies
the interface. One integrator alone routes between fences.

| Net | From | To | Owner |
|---|---|---|---|
| 5V_DUE | EDGE | POWER | POWER |
| GND | All | All | Integrator |
| V_LO | POWER | LO | POWER |
| V_RX_RF | POWER | RX RF | POWER |
| V_RX_BB | POWER | RX BASEBAND | POWER |
| SCLK | EDGE | LO | EDGE |
| SDATA | EDGE | LO | EDGE |
| SELECT | EDGE | LO | EDGE |
| LOCK | LO | EDGE | LO |
| LO_RX_I | LO | RX RF | LO |
| LO_RX_Q | LO | RX RF | LO |
| RX_I | RX RF | RX BASEBAND | RX RF |
| RX_Q | RX RF | RX BASEBAND | RX RF |
| A1 | RX BASEBAND | EDGE | RX BASEBAND |
| A0 | RX BASEBAND | EDGE | RX BASEBAND |
| V_TX_BB | POWER | TX BASEBAND | POWER |
| V_TX_RF | POWER | TX RF | POWER |
| DAC0 | EDGE | TX BASEBAND | TX BASEBAND |
| DAC1 | EDGE | TX BASEBAND | TX BASEBAND |
| TX_I | TX BASEBAND | TX RF | TX BASEBAND |
| TX_Q | TX BASEBAND | TX RF | TX BASEBAND |
| LO_TX_I | LO | TX RF | LO |
| LO_TX_Q | LO | TX RF | LO |

Before routing, split every differential leg, select, enable, rail branch
and repeated exit into its own row. Add actual edge point, layer, width,
bridge and owner from the same data that draw the fences and corridors.
Use the [AFE contract](../afe-proto/kicad/floorplan_table.md) as the format.
Route each block inside its fence on a copy of the full board. Reject changes
outside it. Merge once, then check the integrated board again.

**Verification.** Reuse [pcbkit](../pcbkit/README.md) with one
[configuration](../pcbkit/CONFIG.md). Read pcbnew arrays in the explicit
mm, y-up frame. [Require each added field](../pcbkit/ARRAYS.md) before
use. Check plane, hops, sensitive nets, pour gap, keep-outs, decoupling,
blocks, test points, geometry, fills, pin labels and two-way readability.
Use the shared placement, proof, render and fabrication tools. Add only
board-specific checks for the fence contract, signal flow, stars, edge
lanes, RF geometry, access and identity. Automate every decidable rule.
Break each check once deliberately and require the expected failure.
Record effective settings, image, time and memory limits. Missing fields,
skipped tools and stale exceptions block acceptance. Review physical
access, shielding and return paths on the render and fitted board.
