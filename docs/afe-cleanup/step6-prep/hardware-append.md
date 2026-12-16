## AFE measurement baseline

See [AFE requirements](afe-draft.md) AN-6 for per-board data, SC-13 for pin allocation and PA-8/9 for tap reads.

### 4.1 The board

See ADC, Operating point and Channel numbering for resolution, clock limits, channel rates and pin identities. At 90 MHz the two channels total 1,046,510 sps. Use the DAC section’s scope measurements for absolute endpoints and its datasheet note for the unspecified drive impedance.

| Item | Value |
|---|---|
| Board | V03 unmodified, JP101 open and JR1/BR1 untouched |
| AREF | ADVREF comes from 3.3 V through JR1 and bead L3. Sense at POWER0 pin 4, separate from the disconnected stock AREF header ([network](../../../hardware/reference/arduino-due/v03/README.md)). |
| ADC noise | **0.8 codes rms on a held code, DAC0 to A0 on the same board, no scope probes** (about 0.64 mV, 10.5 effective bits): `montreal5` 0.79 to 0.81 (`docs/dac-open-ended-montreal5.md`) and `linux-x1` 0.81 to 0.85 on A0 and 0.87 to 0.88 on A1 (`records/diag-held-noise-samebd-linux-x1.json`, 2026-11-10); a rail-tied divider into A2 read 0.68 to 0.77 (`docs/awg.md`). The spectrum is thermal and white-like, with no 1 kHz or 8 kHz comb; the only lines are fractions of the ADC clock (fs/3, fs/4, fs/6). The same channel read 1.2 to 1.4 with scope probes attached (`montreal5`), and **2.3 to 2.5 when the signal crossed a wire between two Dues** joined by a short ground jumper (`linux-x1`), the extra spread in every frequency band. |
| DAC | At AREF 3.20 V the theoretical window spans 2.13 V. The measured centre is about 1.67 V against mid-AREF 1.635 V. |
| DAC noise | Held-code noise through the DAC (0.8 to 0.85 codes, ADC noise row) is close to the ADC alone (0.68 to 0.77), so the DAC adds at most about 0.5 codes in quadrature at a held code. That comparison is between sessions and is not a controlled A/B. See VT-3 for the external noise test |
| DAC0 through a reset | Measured on `montreal5` (`records/dac0-reset-montreal5.json`, three runs, the first dropped): from a held 1.67 V, DAC0 jumps to about 3.3 V at a full internal reset, falls roughly linearly to about 0 V over about 1.4 s, and then sits at −0.1 to 0.2 V for at least 3.5 s after the firmware has booted, below the DAC window. The pin reaches both rails during reset and boot. Its drive strength in each state is not measured, and a reflash has not been measured |
| Differential ADC mode | A0 and A1 form a pair. Each stays within 0 V to AREF. PGA gain 1 gives full scale ±AREF/2 and gain 0.5 gives ±AREF. Table 44-5 lists AD6–AD7, suggesting A1 is positive *(check)*. See DF-1. |
| Power available | Due 5V and 3.3 V pins only. A0, A1 and the DAC pins are 3.3 V pins |

### 4.2 What equivalent-time capture measured on the Due's own loop

DAC0 driving A0, 2026-11-10, two benches: `montreal5` (one board, scope probes
on) and `linux-x1` (two Dues with independent crystals). Details and every
figure's record are in [ets-pam.md](../../ets-pam.md) and [ets-mode.md](../../ets-mode.md).

| Item | Value |
|---|---|
| Edge floor of the DAC-to-ADC path | 42.4 ns rise, 45.4 ns fall. An upper bound that includes the DAC's own response. About 8 MHz as a single pole (0.35 over 42.4 ns, derived) |
| Time axis of the fold | 0.24 ns standard error of the fitted clock on two independent crystals |
| Levels that pass every gate | PAM4 to PAM32 at 1.0 V and PAM64 at 1.5 V, on both benches. PAM128 at 1.5 V fails with probes on (`montreal5`) and across a board-to-board wire (`linux-x1`), and passes on one board without either. PAM256 at 1.5 V fails |
| Level band | The 0.1% to 99.9% width of each level at the symbol centre, measured as the loss between level spacing and eye height on one `linux-x1` Due, same-board, no probes, 1.5 V swing (`records/diag-samebd-pam-linux-x1.jsonl`): 11.4 codes at PAM64, 8.6 at PAM128 and 11.3 at PAM256, with a level spread of 1.15 to 1.18 codes. PAM64 and PAM128 pass all of A3 to A6; PAM256 fails A6 (eye −4 codes, spacing 7.3). With scope probes on the pins (`montreal5`) the band is 19.5 codes, and across a board-to-board wire (`linux-x1`) 17.4, the same at every level count and both swings. It is not inter-symbol interference, which would scale with the step |
| Level spread (one standard deviation) | 1.4 codes (`montreal5`, probes on) and 2.4 codes (`linux-x1`, across a board-to-board wire), 1.1 to 2.0 mV, against a held-code floor of 0.8 to 0.85 codes without them |
| Ladder straightness | Largest residual from a line 0.3 to 0.5 codes at 64 and 128 levels over a 1.5 V window (0.65 to 2.65 V). Not tested over the ADC's full range |
| Large steps | Steps above about 1.5 V at the DAC pin leave a tail of 7 to 10 codes at the next symbol centre; at 1.5 V it is 3 |
| Symbol rate demonstrated | 1.6 Msym/s, one board and two |

### 4.3 What is not known

| Gap | Closed by |
|---|---|
| Why a board-to-board wire adds noise: the wire, the ground, or the other board's DAC | Not needed by the AFE, whose inputs are its own connectors (MC-10); the band through the AFE is VT-15 |
| The ADC's own input bandwidth | The 8 MHz above is a bound that includes the DAC; the AFE's wide path (VT-16) is the first instrument that can separate them |
| Noise on the Due's own 3.3 V, AREF and 5 V rails. **No measurement of it exists**; PW-2 and PW-4 are limits derived through PSRR, not set against a measured rail | VT-8 with the AFE disconnected first, then connected |
| ADC input capacitance and resistance, DAC output impedance, noise on AREF | The SAM3X datasheet |
| The Due's own supply current in idle, capture, loop and playback | Budgeted from the datasheet with headroom (D7, 300 mA); not measured. An inline USB meter reading would replace it |
| Channel memory and crosstalk at 90 MHz | VT-10 under SC-9 |
