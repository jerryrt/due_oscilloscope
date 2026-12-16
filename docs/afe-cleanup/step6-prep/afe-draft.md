# AFE requirements

> Review draft · AFE-3a and AFE-3b · No release or order authority. Documentation continues during the design pause and J602 order hold (D35, D39). AFE-1 and AFE-2 remain frozen.

The Due supplies the 12-bit ADC and DAC. Its shield adds two protected, DC-coupled scope inputs, bipolar output from DAC0, and a precision calibration channel. These requirements govern design, simulation, build and verification.

## 1. How this document set is organised

The **client** is the project owner. The contractor designs and documents the shield. Each requirement is stated once in its canonical row. The [build plan](../../afe-plan.md) and tests cite its ID without restating the requirement. The [log](../../afe-decisions.md) records decisions, and the [common rules](rules-draft.md) govern layout. The [V2 index](v2-draft.md) points here for the folded requirements.

Read [related work](../../related-work.md) before hardware work. Draw each contractor package from the current requirements. See the [PCB project](../../../hardware/afe-proto/README.md), [Due V03 reference](../../../hardware/reference/arduino-due/v03/README.md) and [measurement record](../../hardware.md). A figure marked *(check)* still needs verification.

## 2. Requirement IDs

Read an umbrella with every listed part. A pending amendment has no effect until its decision closes. Follow moved rows by the same ID. Withdrawn numbers stay retired. Source locations A and V refer to the [original A](../../../hardware/afe-proto/frozen/afe.md) and [original V2](../../../hardware/afe-proto/frozen/afe-v2.md). See the [ledger](../../afe-ids.txt) for issue history.

| Prefix | Meaning | Section |
|---|---|---|
| SC | Scope input | 6 |
| SM | Capture modes | 5 |
| DF | Differential mode | 7 |
| AW | AWG output | 8 |
| PA | Phase 3 precision channel | 9 |
| PR | Protection | 10 |
| PW | Power | 10 |
| CA | Calibration | 10 |
| EN | Environment | 10 |
| MC | Construction | 11 |
| LR | Layout and routing | 11.1 |
| VT | Verification test | 12 |
| AN | Analysis | 13 |
| V2 | Folded cost and architecture rules | 5, 8–11 |
| D, D-V2 | Decision references | 16 and V2 index |

## 3. Scope and phasing

| id | requirement | source | status |
|---|---|---|---|
| MC-13 | Build Phase 1 (two single-ended scope channels, host-selected differential mode and one AWG output) and Phase 3a and 3b (reference, bare test pad, AREF route and precision ADC) into the same PCB design for each of AFE-3a and AFE-3b. Build in rounds using unfitted footprints where applicable. | D5, MC-11 | live |
| MC-14 | The contractor chooses topology, values and parts within these constraints. Replace derived arithmetic estimates with the design’s own figures and identify assumptions. Refer disagreements to the client and keep the published requirement in force until a decision. | A:48–59, V:26–30, D37 | live |

## 4. The Due as measured

The [board data, loop measurements and unresolved questions](hardware-append.md#afe-measurement-baseline) distinguish the three Dues and the test conditions. AREF means the SAM3X converter reference ADVREF. See [noise](../../noise.md), [folding](../../ets-mode.md) and [PAM measurements](../../ets-pam.md).

| id | requirement | source | status |
|---|---|---|---|
| SC-13 | In every mode use A0 for CH1 and A1 for CH2 (J602 pins 1 and 2), VREF on pin 3 and TAP5 through TAP1 on pins 4 through 8. Reserve A2 through A9 for the ladder and use no other ADC inputs, leaving A10 and A11 free. Read taps for calibration, PA-8 tracking and PA-9 checks only, subject to PA-16. | D35, A:81, V:108 | live |
| AN-6 | The client supplies every per-board value, including AREF and DAC-window measurements for each of the three Dues, plus firmware, host software, differential-mode selection and ADC acquisition settings. Use the unmodified V03 board with JP101 open and JR1 and BR1 untouched. | A:65–84, PW-5 | live |

## 5. Capture modes

| id | requirement | source | status |
|---|---|---|---|
| SM-3 | Use one unfiltered wide path for both modes, with at least 8 MHz bandwidth at the Due ADC pin, confirmed by simulation at G1 including the divider at SC-10 impedance. This is a floor with no target above it. Fold known repeating signals by symbol phase for equivalent-time capture, and sample any single shot at the Due rate in real time. | D3, D18, D20, SC-6 | umbrella: SM-9 |
| SM-9 | Real-time capture aliases signals above Nyquist. The host cannot detect or remove this aliasing. State that limitation in the documentation and on the host display. | D2, A:130 | live |
| SM-6 | Use ADC differential mode in real time under DF-3’s uncalibrated limits. Do not subtract single-ended samples taken about 0.95 µs apart. Equivalent-time capture folds each channel on its own time axis, so host skew correction is possible but undemonstrated. | D19, D39 Q-B | live |
| SM-7 | The client’s tracker locks to a known repeating template for eye, edge and level measurements (NRZ and PAM). Unknown content has no demonstrated host path and single shots cannot be folded. Follow the rate-pair rule in [ets-mode](../../ets-mode.md) to avoid degraded lock, using odd DAC and even ADC constants on two boards or coprime constants on one. | A:132, D9 | live |
| SM-8 | The wide path can be exercised by the Due's own DAC through the unfiltered AWG output and an external cable (AW-3, MC-10), so it is verifiable without an external source | D4, AW-3, MC-10 | live |
| V2-9 | Choose the cheapest part that meets the requirement without buying unasked margin. No frequency requirement extends above 10 MHz, including SC-9 and AW-3. The AN-1 phase margin and SC-6 noise integration still apply. | <a id="v2-9"></a>D13, D17, D31 | live |

Real-time capture has no symbol-rate target. The demonstrated 1.6 Msym/s fold is evidence, not an AFE rate limit (D9). A ×1 probe reads 3.3 V and 5 V logic directly, and ×10 extends the ±5 V span to ±50 V at the probe tip. The AWG guarantee spans about 880 codes on this input at AREF 3.25 V (V:80).

The following estimates use the 8.6 to 11.4 code band measured on one board without probes and the 3.5 to 4 mV step, equivalent to 30 to 46 mV at the input. The eye closes when peak-to-peak amplitude divided by one less than the level count falls below the band. These are derived for ±5 V, not measured through the AFE (V:80).

| Signal, peak to peak | Levels that fit | Result |
|---|---|---|
| 0.5 V | 12 to 17 | PAM8 passes (71 mV spacing), PAM16 (33 mV) is on the limit |
| 1 V | 23 to 34 | PAM16 passes (67 mV), PAM32 (32 mV) is on the limit |
| 2 V | 45 to 67 | PAM32 passes (65 mV), PAM64 (32 mV) is on the limit |
| 5 V | 111 to 167 | PAM64 passes (79 mV), PAM128 (39 mV) is on the limit |
| 10 V, the full ±5 V | 220 to 333 | PAM128 passes (79 mV), PAM256 (39 mV) is on the limit |

## 6. Scope input (CH1 to A0, CH2 to A1)

| id | requirement | source | status |
|---|---|---|---|
| SC-1 | Default: two independent single-ended DC-coupled channels | A:158 | live |
| SC-2 | Each input accepts ±5 V and remains usable to ±6 V. Keep the pin inside 0 to AREF with ≥80 mV on each side at AREF 3.20 V, across AREF 3.20 to 3.30 V, component tolerances and ±30 mV centring error. Analyse the spread and measure each board as found without varying AREF. | D-V2-17, VT-13, [corners](../../../hardware/afe-proto/v2/sim/scope/range5v.md) | live |
| SC-3 | Use a compensated divider for ×1 and ×10 probes with nominal input resistance within 1% of 1 MΩ from Basic values, allowing the 1% part spread on top. Capacitance including wiring is at most 30 pF. Adjust compensation per channel, allowing probe trim or host frequency calibration for the static step error. | D-V2-9, D-V2-17 | live |
| SC-4 | At most 4 mV per ADC code at the input. ±5 V occupies 70 to 75% of ADC full scale at nominal AREF, and up to about 76% at AREF 3.20 V. At 70% the step is 3.5 mV, and the 75% end leaves about 10% of full scale at ±6 V | V:71, D-V2-17 | live |
| SC-5 | Use no low-pass filter beyond the stages’ own bandwidth and document that the path provides no anti-alias filtering. Meet SC-6 and AW-6 with the parts’ own noise at full stage bandwidth without adding a band limit. Correct gain error across the band by host calibration. | D2, SM-3 | live |
| SC-6 | Limit AFE noise at the ADC pin to 0.2 mV rms across the whole wide path and state its density at the pin. Show it by AN-5 and, where available, an external instrument in VT-3 and VT-16. Measure its effect in VT-15. | D17, A:163 | umbrella: SC-14 |
| SC-14 | Integrate the noise reaching the sampling capacitor through the stage, isolation resistor, pin and ADC input network, including the input switch at worst-case resistance. Apply no 10 MHz cutoff to noise. | D17 | live |
| SC-7 | After host calibration, hold DC accuracy to ±0.5% of reading ±5 mV for the mean of at least 1024 samples. With PA-2 this holds without individual meter calibration. | D26, D39 C8 | umbrella: SC-15, SC-16 |
| SC-15 | Sum common-cause terms linearly, then combine independent groups at their worst-case bounds by root-sum-square. Judge both SC-7 limits on that result. Report the plain worst-case sum alongside it for information. | D26 | live |
| SC-16 | Allocate 0.1% to the tee fit including AWG sense. The modelled 0.120% overrun is accepted within the complete stack, with VT-23 still required. If worst-case drift would break SC-7, VT-12 sets a tighter recalibration threshold without widening the accuracy limit. | A:164, D-V2-17, D39 C8 and Q-C | live |
| SC-8 | Before host calibration, keep gain within 5.5%, offset within the SC-2 centring allowance at the ADC pin and channel bandwidths matched within 10%. Calibrate gain and offset per channel. | D19, D39 C4 | live |
| SC-9 | With one input at full scale and the other shorted, the latter’s reading may change by at most 2 LSB for DC, a step or a sine through 10 MHz. Test at 1,022,727 sps with one channel and 523,255 sps per channel with two at the configured acquisition settings. Apply the same limit to AWG coupling while DAC0 plays. | D13, D16, V:79 | umbrella: SC-17 |
| SC-17 | Share one dual amplifier between the channels only with evidence that SC-9 holds. Confirm on the first boards by VT-10. On failure, give each channel its own dual carrying only its stages. | D16, D-V2-11, V2-2 | live |
| SC-10 | Source impedance at the ADC pin at most 5 kΩ, so the ADC settles to within 0.5 LSB inside its configured acquisition window and not the sample interval. The basis is the datasheet's 12-bit track time of 0.054 ns per ohm plus 205 ns *(check)* and 15 ADC clocks at 22.5 MHz (667 ns), which gives about 8.6 kΩ before margin | A:167 | live |
| SC-11 | Second single-ended range removed in every version. | D18 | withdrawn (D18) |
| SC-12 | Pass a full-scale sine without slew distortion through at least 5 MHz. Show this from the amplifier slew rate at the required output swing and measure it in VT-1. | D16 | live |
| SC-18 | Centre each channel nominally at 0 V input from REF3030E through its input resistors, without a buffer or divider off +3.3 V. Exact centring is unnecessary within SC-2’s ±30 mV allowance, with offset calibrated under SC-7. Show the reference can sink current with an input clamped past +4 V *(check)* and meet SC-7 while the precision ADC reads it under signal load. | D-V2-10, V:70, V:78 | live |

## 7. Differential mode

| id | requirement | source | status |
|---|---|---|---|
| DF-1 | Select CH1 − CH2 in host software with no jumper or analog path change. The client confirms the differential input polarity of AD7 and AD6 from the datasheet *(check)*. Negate the result if CH2 is positive. | A:82, A:176 | live |
| DF-2 | Use firmware PGA gain 1 and 0.5 for ±5 V and ±10 V difference respectively, at most 4 and 7.5 mV per code respectively. State exact ranges and demonstrate each ADC pin stays within 0 to AREF and the differential common-mode window for every stated combination *(check final divider)*. | D39 C5, A:82 | umbrella: DF-5 |
| DF-5 | Both inputs must stay within SC-2. Document and observe the limits, including the small common-mode allowance at large differences (about ±1 V at ±10 V difference, *(check)*). Beyond them the stage can clip without warning. | A:177, V:74 | live |
| DF-3 | For CMRR drive both inputs from sources ≤100 Ω matched within about 10 Ω. Document equal drive, for example via two identical cables. Demonstrate by analysis and VT-2 without a trimmer. | A:178, D19 | umbrella: DF-6, DF-7 |
| DF-6 | Every unit provides at least 25 dB DC and 18 dB at 10 kHz before host calibration. Hardware differential mode is held only to these figures. | D15, D19, D39 Q-B | live |
| DF-7 | After host per-channel gain correction hold at least 42 dB DC for up to 10 K since calibration. | D19, D39 Q-A | live |
| DF-4 | After host calibration hold ±0.5% of reading ±1 code on the single scope range for the mean of at least 1024 samples. Apply SM-3 bandwidth and SC-6 noise. | D18, V:75 | live |

## 8. AWG output (one channel, single-ended, from DAC0)

| id | requirement | source | status |
|---|---|---|---|
| V2-6 | Use the single SC-2 range without range switching or switched feedback. Use unity followers. Guarantee AW-1 by hardware at both loads. | <a id="v2-6"></a>D18, D-V2-17 | live |
| AW-1 | Guarantee a DC-coupled ±1.5 V into high impedance and ±0.75 V into 50 Ω over AW-7 tolerances and AREF 3.20 to 3.30 V. Retain the 92% DAC window usage limit. Report available swing into 50 Ω with the selected amplifier, without a new rail. | D-V2-8, D-V2-17, V:87 | umbrella: AW-11 |
| AW-11 | Set the window top by the indefinite short at minimum termination resistance including maximum quiescent current within the supply-pin rating (60 mA for the selected stage). Never rely on a firmware clamp. The host measures and reports each board’s actual top at calibration, with no guaranteed reach beyond AW-1. | D-V2-7, D-V2-12, [reach](../../../hardware/afe-proto/v2/sim/awg/design.md) | live |
| AW-2 | Nominal step at most 1.5 mV per code. The Due DAC’s differential nonlinearity (±3 LSB *(check)*) is outside the AFE limit. The host calibrates it if needed. | D39 C3 | live |
| AW-3 | Drive the output from DAC0 without reconstruction filtering through a stage of at least 7 MHz so the 1.6 Msym/s test patterns are not shaped. The scope’s 8 MHz floor does not apply. Correct gain error across the band by host calibration. | D31, D36 | umbrella: AW-10 |
| AW-10 | Match or exceed the DAC edge slew (about 6 V/µs at the pin *(check)*) times the gain. A full-scale 10 MHz sine sets no slew requirement. Images are unattenuated (first about 19 dB down at 100 kHz and 1 Msps, derived) and the host reduces them by oversampling up to 1.39 M updates/s. | D13, D36 | live |
| AW-4 | Back-terminate after the output stage with a Basic value or combination giving 50 Ω ±1%, rated for the short. Drive every load from 50 Ω up and survive an indefinite short to ground. Meet AW-1 and PW-3. | D39 Q-E, V:133 | umbrella: AW-12 |
| AW-12 | State AW-7 accuracy into high impedance. Into 50 Ω the termination tolerance adds up to about 0.5% of amplitude, which host calibration may correct. | A:189 | live |
| AW-5 | Draw at most 0.1 mA from the DAC pin at the DAC’s own output codes. | D-V2-12 | live |
| AW-6 | Limit added output noise to 0.3 mV rms across the full output-stage bandwidth, stated as a density. Replace DAC0 by a quiet DC source at the same level to measure it at the output. Verify as for SC-6 by AN-5 and VT-3. | D22 | umbrella: AW-13 |
| AW-13 | Measure and report the DAC’s own noise before accepting AW-6. Also measure and report total noise with DAC0 driving, without a guarantee on that total. | A:191 | live |
| AW-7 | After calibration hold ±0.5% ±5 mV with host gain and offset correction from precision readings. As built, meet AW-1 with gain and offset tolerances including 1% parts. Derive the offset from REF3030E, available fast enough at power-up for AW-8, without requiring AREF tracking. | D-V2-12, D39 C7 | live |
| AW-8 | During Due reset or boot with DAC0 anywhere from 0 to 3.3 V, stay within AFE rails (about −2.02 to +3.41 V at the design corners). Stay inside those rails while returning to command when firmware drives DAC0. Warn that attached equipment may see this excursion. | D39 Q-G | live |

## 9. Phase 3: a precision reference and a slow precision ADC

Adopt both the precision reference (3a) and the slow precision ADC (3b). DC calibration cannot measure flatness. Check frequency response by external AWG-to-scope cable with the precision ADC judging only within its bandwidth. Above a few hertz measure noise by the Due on the reference or an external instrument.

| id | requirement | source | status |
|---|---|---|---|
| V2-7 | Fit no analog switch, including the TMUX1119. Use PA-4’s ratio jumper only for calibration. Digital pins 38, 39 and 40 are freed from range and ratio control. | <a id="v2-7"></a>D18, D25, V:23, V:72, V:106 | live |
| V2-8 | Use the ADS1115 for DC only, including slow precision measurement and calibration. Take each precision reading as a ratio to REF3030E measured in the same session. Show from datasheet linearity, noise and short-term drift that the converter meets its fit allowance *(check)*. | <a id="v2-8"></a>D15, D39 Q-D, V:56 | live |
| PA-1 | Budget the 16-bit converter as 15 bits single-ended on ±4.096 V *(check)*. State averaging and measurement bandwidth at the slow rate and meet SC-7’s fit share for the averaged converter reading. Supply from +3.3 V analog and keep every input from ground to that rail in normal operation, with PR-4 for unpowered and forced cases. | D15, V2-8 | live |
| PA-2 | Use a common low-drift 3.0 V REF3030E with ±0.1% initial accuracy and ≤15 ppm/K drift, with a test point. Fit no precision DAC. Check thermal hysteresis using the standard grade’s 100 ppm assumption where unspecified *(check)*. | D5, A:164, A:210 | live |
| PA-3 | Use one precision ADC IC with internal multiplexer and no external mux. Firmware selects one input at a time by hardware TWI or software bus over two ordinary edge-header pins, never SPI0. Use the four inputs in PA-10. | D15, D21, D23 | umbrella: PA-10, PA-11, PA-12, PA-13, PA-14, PA-15, PA-16 |
| PA-10 | Assign AIN0 to the reference, AIN1 to the check tap near two thirds of full scale, AIN2 to the AWG sense tap and AIN3 to the divider bottom via a resistor matching AIN2 source impedance. Read the first two single-ended and the ratio pair differentially as AIN2−AIN3. No input is spare. | D-V2-14, V:115–124 | live |
| PA-11 | Tee the AWG to both inputs by BNC. At each DC level measure the AWG at its BNC after termination via the divider, using the precision ADC as accuracy reference instead of DAC0. The host fits each channel’s gain and offset including its divider. | D5, A:211 | live |
| PA-12 | State the number of fit points needed for the allowance, ≥256 per channel on the 1024-point staircase. Allow extrapolation at both ends (about 37% span coverage at the low window top, 30% commanded). Check the INL assumption by VT-1 and measure residuals by VT-23. | D-V2-17, D39 C8, SC-16 | live |
| PA-13 | Use one continuous host-fed staircase, never one capture per level. The Due sequences each step and holds it through a single-shot conversion polled at 400 kHz over I²C, with no ready line or host timing needed. Keep this calibration firmware off the sample path. | D21, D23 | live |
| PA-14 | Before calibration require both the die and tap to settle. Read CTL_OP_TEMP on every track between captures, never while armed, and require a change below 0.1 K per minute. Comparing Due and ADS1115 readings of the same measured tap, require drift below one third of 0.1% per minute (about 0.0333% per minute), independently of fit performance. | D21, [D40](decisions-append.md#d40) | live |
| PA-15 | If either reading is unavailable, warm up for 15 minutes and test sufficiency by VT-18. Repeat warm-up at first use and after a temperature change greater than 10 K. Observe any earlier recalibration under EN-1. | A:211, D21 | live |
| PA-16 | Never calibrate during AWG signal playback. Do not let the Due read any ladder tap during precision conversion. | A:211, V:108 | live |
| PA-4 | Measure the sense-divider ratio at every calibration by moving its bottom node with one jumper. No switch, direct sense input or other path from the AWG node to a precision input is allowed. Use Basic 1% parts and show session drift within the fit share. | D25, D-V2-5, V:107 | umbrella: PA-17, PA-18, PA-19, PA-20, PA-21 |
| PA-17 | Fit the wire with the tee and remove it with the tee, with no second touch of the board requested by any procedure. The host prompts for both, takes all readings in one session (wire-off before fitting or after removal) and verifies position by measurement. Never use the loaded tap as a Due calibration point. | V:105, VT-22 | live |
| PA-18 | Tie the divider bottom permanently to REF3030E through a resistor in both wire states. Choose that default and the second node so hardware alone keeps the tap between ground and ADC supply over the full −1.68 to +2.23 V window. Restate the bounds for the chosen k (design 0.4) and read the loaded node in place. | D-V2-5, V:105 | live |
| PA-19 | Survive every possible wrong header position passively without relying on software, including unpowered protection per PR-4. Keep the tap in range, clamp currents inside ratings and other readings undisturbed *(check SBAS444E 7.3.1)*. Passive protection may be added. | V:105, VT-22 | live |
| PA-20 | At one AWG level use the two positions with ΔV_tap = (1 − k) × ΔV_bottom. Measure both bottom voltages or include the default resistor drop explicitly and show which method applies. Rebuild reference scale on the same pair with the wire off. | D-V2-14, V:118 | live |
| PA-21 | Keep the ratio contribution to 0.05% on the tracking basis. Verify the assumed common-mode impedance tracking by VT-21 *(check)*. If it fails investigate lower source impedance within the reference load limit without an Extended part. | D-V2-14 | live |
| PA-5 | Calibration stays in host software (CA-1). Optionally the board holds its reference's measured value | CA-1 | live |
| PA-6 | Absolute accuracy is claimed only as far as it can be verified against a better standard. Linearity and noise are verified with a borrowed 6.5-digit meter and a stable reference | A:214 | live |
| PA-7 | Route the reference to the shield’s AREF header pin via a series 0 Ω part omitted from normal assembly. This is a BOM option, never a jumper. The stock Due does not use it and JR1 and BR1 stay untouched. | D6, PW-5 | umbrella: PA-22 |
| PA-22 | Driving ADVREF would require a separate client decision and Due rework. Fit the series part only after continuity checks confirm the rework avoids a short to 3.3 V. | D6, [network](../../../hardware/reference/arduino-due/v03/README.md) | live |
| PA-8 | Run the ladder unbuffered from the reference. Its top tap connects directly to a spare Due ADC input without cable or switch for noise floor, gain and host AREF tracking. Use that tracking for SC-7. | A:216, V:108 | umbrella: PA-23, PA-24 |
| PA-23 | For a DC mean, stop capture and read the tap immediately before and after the measurement, about 64 samples each. Interpolate between the two readings without interrupting a running capture. | A:216 | live |
| PA-24 | During streaming, track AREF only with the tap enabled as a third channel at reduced per-channel rate (ceiling unmeasured). Never insert tap reads into a running two-channel sequence. Otherwise gain carries drift since the last reading, logged by VT-18 *(check)*. | A:216 | live |
| PA-9 | Use six unswitched Basic 1% taps from near ground to the reference, leaving A10 and A11 free. At every tap keep source impedance within SC-10 and leakage error below 0.5 LSB for up to 0.5 µA over temperature. The minimum measured set is two taps plus ground. | D15, D-V2-13, D-V2-14 | umbrella: PA-25, PA-26 |
| PA-25 | Re-read the top and the tap near two thirds at each calibration. Use them as warm-up, gain, offset and fault checks between calibrations, never as fit anchors. Report disagreement beyond expected ratio drift (about 0.13% over 10 K) as a fault, without charging the drift to SC-7 or using it to trigger recalibration. | V:108 | live |
| PA-26 | The four remaining taps are unmeasured by the precision ADC. Use their approximate 1% ratios to check Due pins for faults and as quiet DC sources across the range for Due noise measurements, never as calibration points. | V:108 | live |

## 10. Protection, power and environment

| id | requirement | source | status |
|---|---|---|---|
| PR-1 | Both scope inputs together survive continuous ±12 V, powered or unpowered, including application before Due configuration. Above that level damage must stay on the shield and spare the Due. | A:235, V:76 | umbrella: PR-7 |
| PR-7 | Show where the input voltage is clamped and demonstrate that clamp leakage stays within the SC-7 budget and clamp capacitance within SC-3’s divider compensation. | V:76, D-V2-17 | live |
| PR-2 | A0, A1 and the DAC pin stay between −0.2 V and 3.45 V in every supply and power-off state. This is a conservative limit against the pin's datasheet absolute maximum of −0.3 to +4.0 V *(check)*. Any driver of these pins is supplied at no more than 3.45 V | A:236 | live |
| PR-3 | With the Due unpowered and ±12 V on both scope inputs at once, the current into the Due supply pins is at most 100 µA and the rails stay below 0.5 V | A:237 | live |
| PR-4 | Keep the AW-4 termination. With power on or off, survive a forced output voltage for ≥10 s and recover without damage up to the level set by the amplifier supply-pin current rating. Document that level including the AW-8 excursion and identify reference points and polarity *(check)*. | D-V2-12, D39 C6, D41 | umbrella: PR-5, PR-6 |
| PR-5 | For forced levels up to ±5 V any damage stays on the shield. Protect the Due and meet PR-3 back-feed limits when unpowered. Keep combined current within 450 mA during these faults, which are exempt from PW-3 and the normal 400 mA target. | A:238, PW-1 | live |
| PR-6 | If a forced voltage drives an unpowered part outside its pin rating, rely on current limiting only where its datasheet permits this and stay within that allowance. Otherwise clamp the pin. | A:238 | live |
| PW-1 | Draw power only through the Due 5V pin and generate local rails on the shield (USB supply, with barrel-jack ripple covered by PW-6). Never load the Due’s 3.3 V pin, which supplies AREF. For centring, that pin may be sensed as AREF at microamps, never the disconnected stock AREF header pin. | <a id="pw-1"></a>D7, A:239 | umbrella: PW-8 |
| PW-8 | Draw at most 100 mA in normal operation with any permitted load and keep Due plus shield within 450 mA. Budget 300 mA for the Due and design for 400 mA combined. Check the 500 mA USB polyfuse derating *(check)*. | D7, PW-6 | live |
| PW-2 | Any negative or extra rail is made on the shield, with ripple at amplifier supply pins ≤20 mV. Include ripple and harmonics reaching the ADC pin or AWG output through frequency-dependent supply rejection in SC-6 and AW-6. | <a id="pw-2"></a>A:240, AN-5 | umbrella: PW-9 |
| PW-9 | Choose and state each switching frequency for the wide path. The contractor either places it where filtering and layout meet the noise limits or fixes it so the residual line can be identified and does not move. Show the residual at the ADC and AWG by AN-5. | A:240 | live |
| V2-1 | Take USB 5 V through the Due 5V pin alone (for barrel-jack power see PW-6) and make one +3.3 V analog rail and exactly one shared negative rail for scope and AWG. Sense AREF at the Due 3.3 V pin at microamps, using REF3030E for both offsets. Choose the negative voltage, show the savings and prove PR-2 at A0, A1 and DAC in every state including a stage driven to the negative rail. | <a id="v2-1"></a>A:225–228, V:51, D37, D39 C7 | umbrella: PW-10 |
| PW-10 | With both loads apply PW-1, PW-2 and PW-7. Count shared-rail coupling in both directions against SC-9 and AW-6 and confirm by VT-20. Use LR-6 branches on the shared rail. | V:51, V:141–143 | live |
| PW-3 | Survive an indefinite AWG short to ground without damage or a current limiter and within all amplifier ratings including supply-pin current. Set the top end by AW-11. The short alone is exempt from the 100 mA shield limit but the combined 450 mA limit stands. | D-V2-7, D39 C6, VT-6 | live |
| PW-11 | Treat a short coincident with reset above the DAC window as the separately accepted transient double fault. Verify its duration and current against the reset trace *(check)*. Do not extend this disposition to ordinary shorts. | D-V2-12 | live |
| PW-4 | The rms noise on the Due 3.3 V pin and AREF rises by at most 0.3 mV over DC to 1 MHz when the AFE is connected. AREF noise enters every reading in proportion to the code, so 0.3 mV is at most 0.15 mV at mid-scale, below SC-6. The rise is calculated as sqrt(on² − off²) | <a id="pw-4"></a>A:242 | live |
| PW-5 | No Due modification | <a id="pw-5"></a>A:243 | live |
| PW-6 | **Input voltage range (2026-11-10, minimum 2026-11-11).** The AFE meets every requirement with the Due's 5V pin anywhere from the minimum to 5.25 V. **The minimum is 4.50 V (2026-11-11)**: 3.20 V plus the worst-case dropout of the Due's 3.3 V regulator. The owner's boards carry an AMS1117, whose datasheet gives 1.3 V maximum at 0.8 A and no figure at lighter load; the V03 board file's NCP1117 needs less (1.20 V maximum at 800 mA). The minimum is lowered only if a Due's 3.3 V pin reads at least 3.20 V with a lower voltage fed into its 5V pin, so that AREF stays inside SC-2's 3.20 to 3.30 V across the whole range; SC-2 is not relaxed for a low 5V pin. USB 2.0 allows 4.75 to 5.25 V at a host port and as low as about 4.4 V at a bus-powered device after the cable; on the Due the path from a USB port to the 5V pin is a 500 mA polyfuse and a P-MOSFET (FDN340P, T1 and T2 in the V03 board file), and the contractor computes its drop at the budgeted current. The Due's 3.3 V, which is its AREF, comes from an NCP1117 linear regulator on that 5 V rail; it needs about 1 V of headroom *(check)*, so AREF leaves regulation as the 5V pin falls toward 4.3 V and follows it down from there; the contractor computes the minimum from the regulator's dropout at the Due's load. On barrel-jack power the Due's 5 V comes from its LM2734Y switching regulator (IC2) instead, and its ripple counts under PW-2. Below 4.4 V the AFE may stop meeting its limits but keeps PR-2 | <a id="pw-6"></a>D39 Q6, A:244 | live |
| PW-7 | Scope centring must settle within about 15 s of power-on. The firmware or host flags earlier readings as not ready and never presents them as valid. | A:245, D39 C7 | live |
| CA-1 | Calibrate gain, offset, frequency response and common-mode error in host software without dependence on a particular calibration instrument. Use trimmers only where stocked parts cannot otherwise meet a requirement, set once at build and minimising types. DF-3 explicitly excludes one. | A:246, MC-12 | live |
| EN-1 | From 15 to 35 °C exclude Due drift and limit uncalibrated gain drift to 0.34% over 20 K and offset drift to 3 mV. Hold DF-3, SC-7 and AW-7 for up to 10 K since calibration and recalibrate beyond that. Tighten the recalibration threshold per VT-12 if needed to keep SC-7. | D19, D39 Q-C | live |

## 11. Construction

| id | requirement | source | status |
|---|---|---|---|
| MC-1 | Use a custom shield stacked on the Due with stacking headers passing every pin through at the Due V03 positions. Use only the edge headers and leave the separate six-pin SPI0 header disconnected. The shield rests on the stacking sockets alone, with no mounting hole and no standoff. | <a id="mc-1"></a>D35, A:254, [V03](../../../hardware/reference/arduino-due/v03/README.md) | umbrella: MC-15, MC-16, MC-17 |
| MC-15 | Keep the base within 100 × 53.34 mm with equal bands along both long edges (J601–J603 and opposite). Fit the longest 1.0 mm pin label between edge and pads, rounding required overhang up to the next 0.5 mm. The reference calculation gives 4.5 mm per side and 100 × 62.34 mm within the 100 × 100 mm price tier. | A:254, LR-11, [v2_layout.py](../../../hardware/afe-proto/pcbtools/boards/v2_layout.py), [sizing](afe-draft.md#band-sizing) | live |
| MC-16 | Allow only silk on the band tops, with no tracks, vias, pour, pads or parts. Use the analog edge band and far edge band F.Cu rule areas for tracks, vias and pour. Leave the bottom free of rule areas and fill both bands with ground up to the copper-to-edge clearance. | A:254, D37 | live |
| MC-17 | Cover every Due header but leave the header-free USB and power-jack end clear of the shield, including the 11 mm jack. Overhang the opposite end about 15 mm for the connectors. | A:254, MC-8 | live |
| MC-18 | Create a new KiCad project under hardware/afe-proto. The reference layout runs the AWG supply and offset lanes under the analog-header socket row outside the band. Use the edge bus specified by PA-3. | A:254 | live |
| MC-3 | Use a custom two-layer PCB with a ground plane, surface-mount parts wherever possible and board-house assembly. The equivalent-time path needs controlled layout and cannot use a proto board. | <a id="mc-3"></a>D10, SM-3, MC-12 | live |
| MC-4 | Take header positions and names from the Due V03 KiCad reference. Before ordering round one, verify each pad’s position and identity by continuity on the client’s boards (A0 to PA16, A1 to PA24, DAC0 to PB15). Resolve names by chip pin, never from a table or net-name token. | <a id="mc-4"></a>D35, A:256 | live |
| MC-5 | The design records which header pin every net uses, in a table, and passes KiCad 10.x's electrical and design rule checks | <a id="mc-5"></a>A:257 | live |
| MC-6 | Use KiCad 10.x and record simulation model provenance and hashes. Commit only redistributable models. Fetch a restricted vendor model locally with a script pinning its hash and never commit it. | <a id="mc-6"></a>A:258 | umbrella: MC-19 |
| MC-19 | Fit project behavioural models to datasheet figures. State the figures and sources and license the models under CC-BY-SA 4.0 with a licence file in the models folder. | A:258 | live |
| MC-7 | Fit and the AREF-spread conditions are demonstrated on the client's three Dues: fit by inspection, electrical performance by VT-1 and VT-6 repeated on each board as found | A:259 | live |
| MC-8 | Use three right-angle BNCs of one 50 Ω part number, two probe and cable inputs and one AWG output. Place all on the overhanging edge opposite the USB connectors and power jack for client hand soldering. Use matched 50 Ω BNC cable for loopback and tee calibration. | D8, SC-3, AW-4 | live |
| MC-9 | Pass every unused Due pin through unchanged and connect only pins listed in MC-5. Cover no header socket with a part or wire and leave every exported pin reachable from above. Verify assignments by continuity. | <a id="mc-9"></a>D35, A:261 | live |
| MC-20 | List A2 through A9 for the ladder and mark AREF used even though its series link is normally absent. Check these assignments by continuity. | SC-13, PA-7, MC-9 | live |
| MC-10 | Make all external connections on the shield and wire nothing to the Due’s own headers while it is installed. No loopback jumper of any kind (including DAC0 to A0) may be wired with the circuit fitted. Loop back by an external cable from the output connector to an input connector. | <a id="mc-10"></a>A:262 | live |
| MC-11 | Give every optional part an unfitted footprint option. Carry undecided choices on the same PCB across rounds as Due-pin-controlled switches where permitted by V2-7 or as unfitted BOM options, never as jumpers or solder jumpers. The temporary calibration wire is governed by V2-5. | A:263, V:136 | live |
| V2-5 | Only for AFE calibration, removable wires on pass-through pins may replace permanent wiring or parts to save a part or free a pin as an exception to MC-10 and MC-11. Put each node on a labelled header pin or pad beside its Due pin. Name each wire in the procedure, remove it afterwards and keep all normal paths permanently wired. | <a id="v2-5"></a>V:55, V:136, D-V2-5 | umbrella: MC-21 |
| MC-21 | Before using readings the host distinguishes each position by measurement and stops with a message for absent or misplaced wires. Carry only local signals (reference, ladder, sense divider, DAC0 or DAC1) within 0 to AREF. Maintain PR-2 in every specified position and with the wire off. | V:55, VT-22 | live |
| MC-12 | Minimise distinct part types as the deciding build cost. For each proposed relaxation to eliminate a type, list the requirement, new value, types removed and savings. The client decides each proposed relaxation. | <a id="mc-12"></a>A:264, D10, D27 | umbrella: MC-22, MC-23, MC-24, MC-25 |
| MC-22 | Reuse part numbers wherever their function permits. For an Extended part, first use more placements of types already in the BOM in series or parallel and add a new Extended type only when no combination meets the requirement. Prefer one new Basic type over extra placements combining existing types. | D27 | live |
| MC-23 | Board area within the outline is not a constraint. Allow extra placements, larger packages and space between fast paths and noisy parts. Saving area at the cost of a part type or any margin is not wanted. | A:264 | live |
| MC-24 | Minimise board-house assembly cost using the service’s own stock, one populated side, no BGA and standard passives at least 0603 (normally unfitted parts may be larger). Minimise distinct part numbers. The service sets the part-size and stock limits *(check)*. | D10, A:264 | live |
| MC-25 | The contractor lists stock status for every part and counts unique parts. At design review justify any part the service lacks and price every hand-fitted item. Use the basic library for nonprecision parts subject to the defined exceptions. | A:264, V:134 | live |
| MC-26 | Hand-fit only the BNCs and stacking headers. The client buys a generic Mega stacking set separately from the assembly service and solders the headers and connectors. Fit Phase 3 on every board and choose precision ICs such as reference and converters for accuracy first. | D8, D10, D15, A:264 | live |
| MC-27 | Limit the first order to 20 boards and later orders to 100. The live first-batch target is about $35 per board including PCB on the board house’s China-domestic service. Accepted figures including PCB and hand-fitted parts remain $37.0–37.4 at 20 and $31.5–31.7 at 100. | D39 Q-F, A:264 | live |
| MC-28 | Set a replacement target only after pricing the AFE-3 BOM. Until then MC-27 applies. | D-V2-1, D39 Q-F | pending D-V2-1 |
| V2-4 | Reduce cost against version 1. At review report domestic per-board cost including PCB at 20 and 100 in the [original BOM](../../../hardware/afe-proto/whatif/bom.md) format and show differences by block, including setup, stencil and type loading fees. Recheck prices before ordering. | <a id="v2-4"></a>V:32–45, V:54 | live |
| V2-2 | Use only dual op-amps, at most two types and preferably one. Dedicate one dual to the AWG and meet AW-7 and AW-8 with its halves and passives. Identify each unused half and allow it only where it has no function to serve. | <a id="v2-2"></a>D16, V:52, SC-17 | umbrella: MC-29 |
| MC-29 | Verify the supply across every op-amp against its recommended operating rating at both rails’ worst tolerances. Absolute maximum alone is insufficient. Retain SM-3, SC-6, SC-9, AW-6 and AN-1. | V:52 | live |
| V2-3 | Use JLC Basic resistors and capacitors only, without loading fees or Extended passives (no domestic Preferred tier). Try one Basic value first, then Basic combinations. List any requirement still unmet for the client without substituting an Extended passive. | <a id="v2-3"></a>D15, D27, V:53 | umbrella: MC-30 |
| MC-30 | List every passive’s LCSC number and dated Basic status from the board house’s own page, never a third-party list. Recalculate former 0.1% and temperature-coefficient assumptions with actual datasheet values. ICs, diodes and hand-fitted items are outside this passive rule but remain subject to type minimisation. | V:53, V:134 | live |
| MC-31 | Key per-board calibration to the serial number. Use each board configuration’s name, model and revision on silk, schematic and PCB titles, review package and fabrication and assembly names. Start at REV A and advance the ASME Y14.35 letter for any copper, drill, outline, mask or silk change, skipping I, O, Q, S, X and Z. | D29, D-V2-18 | live |
| MC-32 | For a BOM or value change alone keep the fabrication letter and record the assembly suffix (for example A.1 or A.2) in BOM and order files via ASSY_REV. See LR-11 for markings. | D29, D-V2-18 | live |

### Band sizing

MC-15 follows the clearance-aware calculation in v2_layout.py (lines 61–95) and [required_overhang](../../../hardware/pcbkit/pcbkit/pinlabels.py). A:254 abbreviates this to rounding the ink length. CANRX ink measures 4.824 mm. Adding 0.35 mm edge margin and 0.70 mm pad gap and subtracting 1.69 mm of inset gives 4.184 mm, rounded up to 4.5 mm. Rounding the ink alone would give 5.0 mm. Keep the recorded 4.5 mm reference bands.

### Assembly and silk index

These IDs preserve the V2 handoff. Follow the common rules for their current wording.

| id | requirement | source | status |
|---|---|---|---|
| MC-33 | Apply the common block and outline rule. | LR-32 | live |
| MC-34 | Apply the common designator class and numbering rule. | LR-33 | live |
| MC-35 | Apply the common two-way designator test. | LR-34 | live |
| MC-36 | Apply the common legibility and placement sequence. | LR-35 | live |
| MC-37 | Apply the common test-point and calibration label rule. | LR-36 | live |
| MC-38 | Apply the common edge-band pin labelling rule. | LR-37 | live |
| MC-39 | Apply the common silk content restrictions. | LR-38 | live |
| MC-40 | Apply the like-connector alignment rule. | LR-39 | live |
| MC-41 | Apply the configured identity and serial marking rule. | LR-40 | live |
| MC-42 | Supply the per-revision documentation package. | LR-41 | live |

### 11.1 Layout and routing

Follow each ID into the [common rules](rules-draft.md). LR-12 is the checker label for LR-4 decoupling. The layout and extracted simulation use the values of the stage that owns each limit.

| id | requirement | source | status |
|---|---|---|---|
| LR-1 | [Rule](rules-draft.md#lr-1) | LR-1 | moved to afe-rules.md#LR-1 |
| LR-2 | [Rule](rules-draft.md#lr-2) | LR-2 | moved to afe-rules.md#LR-2 |
| LR-3 | [Rule](rules-draft.md#lr-3) | LR-3 | moved to afe-rules.md#LR-3 |
| LR-4 | [Rule](rules-draft.md#lr-4) | LR-4 | moved to afe-rules.md#LR-4 |
| LR-5 | [Rule](rules-draft.md#lr-5) | LR-5 | moved to afe-rules.md#LR-5 |
| LR-6 | [Rule](rules-draft.md#lr-6) | LR-6 | moved to afe-rules.md#LR-6 |
| LR-7 | [Rule](rules-draft.md#lr-7) | LR-7 | moved to afe-rules.md#LR-7 |
| LR-8 | [Rule](rules-draft.md#lr-8) | LR-8 | moved to afe-rules.md#LR-8 |
| LR-9 | [Rule](rules-draft.md#lr-9) | LR-9 | moved to afe-rules.md#LR-9 |
| LR-10 | [Rule](rules-draft.md#lr-10) | LR-10 | moved to afe-rules.md#LR-10 |
| LR-11 | [Rule](rules-draft.md#lr-11) | LR-11 | moved to afe-rules.md#LR-11 |
| LR-13 | [Rule](rules-draft.md#lr-13) | LR-13 | moved to afe-rules.md#LR-13 |
| LR-14 | [Rule](rules-draft.md#lr-14) | LR-14 | moved to afe-rules.md#LR-14 |

## 12. Verification

All tests use calibrated sources and instruments with uncertainty no greater than one third of the tolerance. For DC this means about ±0.17% ±1.7 mV and for DF-4 ±1.1 mV. Require a noise floor at most one third of the limit. The instrument targets are about 0.07 mV rms across the wide-path bandwidth for SC-6, 0.03 mV rms for AW-6 and 0.1 mV rms from DC to 1 MHz for PW-4. Neither the Due ADC nor the client’s 8-bit scope suffices. The client lends instruments and the procedure lists them. If suitable noise instruments cannot be borrowed, use AN-5 and the measured effect in VT-15 for SC-6 and AW-6.

| id | requirement | source | status |
|---|---|---|---|
| VT-1 | Check DC accuracy on each channel, the INL assumption in the fit and full-scale sine slew. | SC-2, SC-4, SC-7, SC-12, PA-12 | live |
| VT-2 | Differential accuracy, sign, ranges and CMRR | DF-2 to DF-4 | live |
| VT-3 | Measure noise at the ADC pin and AWG output with an external instrument and remeasure DAC noise from DC to 1 MHz. | SC-6, AW-6 | live |
| VT-4 | Check frequency response of both scope and AWG, with the scope at several DC offsets across the range. | SC-5, SM-3, AW-3 | live |
| VT-5 | Test overload, fault and unpowered states. Include DAC0 held at 3.3 V into the unpowered shield (3.8 mA bound) and DAC0 through power-up *(check)*. | PR-1 to PR-4, PR-5, PR-6, PR-7, AW-8 | live |
| VT-6 | Verify AWG range, step, load, short, DAC current and accuracy. Confirm the indefinite short on the first board with package temperature logged. | AW-1 to AW-7, PW-3 | live |
| VT-7 | Report external cable loopback from AWG to scope at DC and with a sine for information only, without a pass limit. | none | live |
| VT-8 | At PW-6 minimum and 5.25 V on the 5V pin measure current, ripple and noise returned to 3.3 V and AREF, idle and driving full scale into load. For rail noise compare the Due alone first, then with the shield. Include positive rail load regulation with the AWG driving 50 Ω. | PW-1, PW-2, PW-4, PW-6, AW-1 | live |
| VT-10 | Check resistance, capacitance, matching, source impedance and crosstalk including AWG to scope. Also measure crosstalk on the same Due with the AFE removed and judge the difference. | SC-3, SC-8, SC-9, SC-10 | umbrella: VT-24 |
| VT-24 | Measure the AWG coupling prediction (1.52 LSB, 0.48 LSB headroom) and underlying REF3030E output impedance at Rvr 150 Ω. The board measurement decides compliance because the graph is for a different reference *(check)*. | D-V2-15, D-V2-17, SC-9 | live |
| VT-11 | Differential-mode setting (DF-1), and that the analog path is unchanged | DF-1 | live |
| VT-12 | Test temperature drift. Set a tighter recalibration threshold if needed to preserve SC-7. | EN-1, SC-7, D39 Q-C | live |
| VT-13 | Analysis (section 13), by simulation and then measurement | AN-1 to AN-5 | live |
| VT-14 | Inspect and check continuity. Include construction children, header identity and the actual fitted options. | PW-5, CA-1, MC-1, MC-3 to MC-12 | live |
| VT-15 | Run PAM16 on ±5 V with tools/ets_pam.py through the AFE, three runs dropping the first on each of the three Dues. Compare the level band with the Due alone and report it without a pass limit. | SC-6, SC-2, AW-6, D18 | live |
| VT-16 | Equivalent-time path: bandwidth and noise density at the ADC pin with an external instrument. It is the first measurement that can separate the ADC's bandwidth from the DAC's | SM-3, SC-6 | live |
| VT-17 | The unfiltered AWG path: feed PRBS and PAM from the Due's DAC through the AWG output and an external cable to a scope input, and read it with the equivalent-time capture | AW-3, SM-8 | live |
| VT-18 | From cold start log calibrated gain for 60 minutes, three runs dropping the first on each of three Dues. Find when gain stays within one third of 0.1% (about 0.0333%) of its 60-minute value, independent of fit residual. Compare with PA-3 including the fallback and log PA-24 drift. | D21, D40, PA-3, SC-7, EN-1 | live |
| VT-19 | Extract divider parasitics, coupling between high-impedance sides, each inverting node, ADC trace and supply branch. Rerun scope, AWG and power simulations with them and require passes, including the hop evaluation in the common rules. | SM-3, SC-5, SC-9, D38 | umbrella: VT-25 |
| VT-25 | Sign off each applicable layout rule and its parts in a table, using the board check for LR-13 and LR-14. Verify LR-11 blocks, outlines, designators and test points on rendered silk. | LR-1 to LR-11, LR-13, LR-14 | live |
| VT-20 | Coupling through the shared negative rail: the AWG stepping full scale into 50 Ω while each scope channel holds a DC input, and the reverse, each reading's change against SC-9 and AW-6 | <a id="vt-20"></a>V2-1, SC-9, AW-6 | live |
| VT-21 | The jumper ratio measurement: the ratio from the jumper's two positions against the same ratio read by an external meter, three times with the wire removed and refitted between them | <a id="vt-21"></a>PA-4, V2-5, SC-7 | live |
| VT-22 | Any calibration jumper the procedure names: left off, in each wrong position the headers allow, and in the right one, each with the AWG at both ends of its window and the host taking no protective action; the pins stay inside PR-2 and the sense tap inside the precision ADC's input range in every case, and the host then stops on each wrong case | <a id="vt-22"></a>V2-5, PR-2, PA-4 | live |
| VT-23 | After calibration sweep DC across each channel’s range in steps ≤10 mV, reusing the data calibration collects. Report each channel’s residual after PA-3’s fit and require it within SC-7’s 0.1% allocation. | SC-7, PA-3, D-V2-17, D42 | umbrella: VT-26 |
| VT-26 | Include the last 0.3 V below the TPH2502 input limit V+ − 0.1 V (input +5.2 to +6 V, node 2.85 to 3.05 V). Repeat at measured +3.3 V_A and 0.1 V lower on a bench supply, in ≤10 mV steps with the same residual limit at both. Report any step with its rail *(check near-rail CMRR)*. | V:166, SC-2, SC-7, PA-3 | live |

## 13. Analysis the contractor must demonstrate

| id | requirement | source | status |
|---|---|---|---|
| AN-1 | Demonstrate ≥45° phase margin with real parasitics. Use the study’s 10 pF case pending a justified pin-plus-pad capacitance. The 5.3° discrepancy against the 48.8° record remains unexplained *(check)*. | D32 | live |
| AN-2 | The ADC input settles to within 0.5 LSB inside the configured acquisition window (SC-10) | SC-10 | live |
| AN-3 | The DAC load is within the DAC's drive limits (AW-5) | AW-5 | live |
| AN-4 | Show offset and gain drift against AREF from 3.20 to 3.30 V for references derived from 3.3 V. For the offsets now provided by REF3030E, account for drift in the existing SC-7 and AW-7 accuracy analyses. | SC-2, SC-7, AW-7, D39 C7 | live |
| AN-5 | Show noise densities at the ADC pin on the full single range and at the AWG output over the stage bandwidths. Include resistor, amplifier, reference and supply-ripple contributions. | SC-6, AW-6, PW-2 | live |

## 14. Deliverables and process

| id | requirement | source | status |
|---|---|---|---|
| MC-43 | Deliver schematics, simulation files, BOM with alternates, assembly drawing, test procedure and results report, and written calibration instructions for the client’s host software. Deliver simulation reports before any assembly. Supply the revision package in the common rules. | A:337–345, D30 | live |
| MC-44 | Pass simulation review for each stage before assembly and hold a design review after each phase’s test report. Keep the J602 order hold and the design pause until their separate release conditions are met. | [Build plan](../../afe-plan.md), D35, D39 | live |

## 15. Out of scope

| id | requirement | source | status |
|---|---|---|---|
| SM-10 | Exclude single-ended input range switching, AC coupling, differential AWG, anti-alias and reconstruction filtering from the AFE. Firmware and host software are client deliverables. The precision reference belongs to Phase 3. | A:346–350, D18, SC-5, AW-3 | live |

## 16. Decisions for the owner

The [decision log](../../afe-decisions.md) retains the original rows, later decisions, provenance and open issues. This index preserves the original section’s IDs. The [V2 index](v2-draft.md) covers the other board generation.

| id | requirement | source | status |
|---|---|---|---|
| D1 | [Decision](../../afe-decisions.md#d1) | D1 | moved to afe-decisions.md#D1 |
| D2 | [Decision](../../afe-decisions.md#d2) | D2 | moved to afe-decisions.md#D2 |
| D3 | [Decision](../../afe-decisions.md#d3) | D3 | moved to afe-decisions.md#D3 |
| D4 | [Decision](../../afe-decisions.md#d4) | D4 | moved to afe-decisions.md#D4 |
| D5 | [Decision](../../afe-decisions.md#d5) | D5 | moved to afe-decisions.md#D5 |
| D6 | [Decision](../../afe-decisions.md#d6) | D6 | moved to afe-decisions.md#D6 |
| D7 | [Decision](../../afe-decisions.md#d7) | D7 | moved to afe-decisions.md#D7 |
| D8 | [Decision](../../afe-decisions.md#d8) | D8 | moved to afe-decisions.md#D8 |
| D9 | [Decision](../../afe-decisions.md#d9) | D9 | moved to afe-decisions.md#D9 |
| D10 | [Decision](../../afe-decisions.md#d10) | D10 | moved to afe-decisions.md#D10 |
| D11 | [Decision](../../afe-decisions.md#d11) | D11 | moved to afe-decisions.md#D11 |
| D12 | [Decision](../../afe-decisions.md#d12) | D12 | moved to afe-decisions.md#D12 |
| D13 | [Decision](../../afe-decisions.md#d13) | D13 | moved to afe-decisions.md#D13 |
| D14 | [Decision](../../afe-decisions.md#d14) | D14 | moved to afe-decisions.md#D14 |
| D15 | [Decision](../../afe-decisions.md#d15) | D15 | moved to afe-decisions.md#D15 |
| D16 | [Decision](../../afe-decisions.md#d16) | D16 | moved to afe-decisions.md#D16 |
| D17 | [Decision](../../afe-decisions.md#d17) | D17 | moved to afe-decisions.md#D17 |
| D18 | [Decision](../../afe-decisions.md#d18) | D18 | moved to afe-decisions.md#D18 |
| D19 | [Decision](../../afe-decisions.md#d19) | D19 | moved to afe-decisions.md#D19 |
| D20 | [Decision](../../afe-decisions.md#d20) | D20 | moved to afe-decisions.md#D20 |
| D21 | [Decision](../../afe-decisions.md#d21) | D21 | moved to afe-decisions.md#D21 |
| D22 | [Decision](../../afe-decisions.md#d22) | D22 | moved to afe-decisions.md#D22 |
| D23 | [Decision](../../afe-decisions.md#d23) | D23 | moved to afe-decisions.md#D23 |
| D24 | [Decision](../../afe-decisions.md#d24) | D24 | moved to afe-decisions.md#D24 |
| D25 | [Decision](../../afe-decisions.md#d25) | D25 | moved to afe-decisions.md#D25 |
| D26 | [Decision](../../afe-decisions.md#d26) | D26 | moved to afe-decisions.md#D26 |
| D27 | [Decision](../../afe-decisions.md#d27) | D27 | moved to afe-decisions.md#D27 |
| D28 | [Decision](../../afe-decisions.md#d28) | D28 | moved to afe-decisions.md#D28 |
| D29 | [Decision](../../afe-decisions.md#d29) | D29 | moved to afe-decisions.md#D29 |
| D30 | [Decision](../../afe-decisions.md#d30) | D30 | moved to afe-decisions.md#D30 |
| D31 | [Decision](../../afe-decisions.md#d31) | D31 | moved to afe-decisions.md#D31 |
| D32 | [Decision](../../afe-decisions.md#d32) | D32 | moved to afe-decisions.md#D32 |
| D33 | [Decision](../../afe-decisions.md#d33) | D33 | moved to afe-decisions.md#D33 |
