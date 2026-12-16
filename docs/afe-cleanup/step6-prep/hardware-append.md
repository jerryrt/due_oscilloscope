## AFE measurement baseline

Capture mode limits are in [AFE requirements](afe-draft.md).

The Due is the fixed part of this design, and it has been characterised to its
limits. This section is its baseline: facts the requirements below rest on,
each with its source. A figure with no record behind it says so. See AN-6 for the three boards.

### 4.1 The board

| Item | Value |
|---|---|
| Board | Arduino Due (V03 reference), unmodified. JP101 open, JR1/BR1 untouched |
| AREF | In this document AREF means the converters' reference, the SAM3X's ADVREF. On a stock Due it is the board's 3.3 V rail through JR1 and the bead L3, about 3.27 V on the measured board; the AREF header pin is not connected to it (PA-7, [the Due reference network](../../../hardware/reference/arduino-due/v03/README.md)). The 3.3 V sensing point is POWER0 pin 4. See PW-1 and AN-6. |
| ADC | 12-bit. 22.5 MHz clock on the 90 MHz build, 19.5 MHz on the in-spec 78 MHz build |
| ADC noise | **0.8 codes rms on a held code, DAC0 to A0 on the same board, no scope probes** (about 0.64 mV, 10.5 effective bits): `montreal5` 0.79 to 0.81 (`docs/dac-open-ended-montreal5.md`) and `linux-x1` 0.81 to 0.85 on A0 and 0.87 to 0.88 on A1 (`records/diag-held-noise-samebd-linux-x1.json`, 2026-11-10); a rail-tied divider into A2 read 0.68 to 0.77 (`docs/awg.md`). The spectrum is thermal and white-like, with no 1 kHz or 8 kHz comb; the only lines are fractions of the ADC clock (fs/3, fs/4, fs/6). The same channel read 1.2 to 1.4 with scope probes attached (`montreal5`), and **2.3 to 2.5 when the signal crossed a wire between two Dues** joined by a short ground jumper (`linux-x1`), the extra spread in every frequency band. |
| One channel | 1,022,727 sps (90 MHz build), 886,363 sps (78 MHz build) |
| Two channels | 1,046,510 sps in total, 523,255 per channel (90 MHz build); 453,488 per channel (78 MHz build) |
| DAC | 12-bit. Drive strength not specified: the datasheet gives no output impedance. Output 0.578 to 2.771 V with a scope on the pin (`docs/hardware.md`); theory is 1/6 to 5/6 of AREF, a span of 2.13 V at AREF 3.20 V. Window centre about 1.67 V against a mid-AREF of 1.635 V |
| DAC noise | Held-code noise through the DAC (0.8 to 0.85 codes, row above) is close to the ADC alone (0.68 to 0.77), so the DAC adds at most about 0.5 codes in quadrature at a held code. That comparison is between sessions and is not a controlled A/B. The DAC's own noise over DC to 1 MHz is still measured with an external instrument (VT-3) |
| DAC0 through a reset | Measured on `montreal5` (`records/dac0-reset-montreal5.json`, three runs, the first dropped): from a held 1.67 V, DAC0 jumps to about 3.3 V at a full internal reset, falls roughly linearly to about 0 V over about 1.4 s, and then sits at −0.1 to 0.2 V for at least 3.5 s after the firmware has booted, below the DAC's 0.578 V window. So the pin reaches both rails during reset and boot. Its drive strength in each state is not measured, and a reflash has not been measured |
| ADC pins | See SC-13 for the allocation and PA-8 and PA-9 for tap reads. |
| Differential ADC mode | A0 and A1 form one pair (AD7 and AD6). Each pin stays between 0 V and AREF. PGA gain 1 gives full scale ±AREF/2, gain 0.5 gives ±AREF. Table 44-5 lists AD6–AD7, suggesting A1 is positive *(check)*. See DF-1. |
| Power available | Due 5V and 3.3 V pins only. A0, A1 and the DAC pins are 3.3 V pins |
| Client data | See AN-6 for the per-board inputs and client deliverables. |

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

One list, and the only one: these are the Due's gaps that no document can close
by deciding. Each says how it is closed.

| Gap | Closed by |
|---|---|
| Why a board-to-board wire adds noise: the wire, the ground, or the other board's DAC | Not needed by the AFE, whose inputs are its own connectors (MC-10); the band through the AFE is VT-15 |
| The ADC's own input bandwidth | The 8 MHz above is a bound that includes the DAC; the AFE's wide path (VT-16) is the first instrument that can separate them |
| Noise on the Due's own 3.3 V, AREF and 5 V rails. **No measurement of it exists**; PW-2 and PW-4 are limits derived through PSRR, not set against a measured rail | VT-8 with the AFE disconnected first, then connected |
| ADC input capacitance and resistance, DAC output impedance, noise on AREF | The SAM3X datasheet |
| The Due's own supply current in idle, capture, loop and playback | Budgeted from the datasheet with headroom (D7, 300 mA); not measured. An inline USB meter reading would replace it |
| Channel memory and crosstalk at 90 MHz | SC-9's test (VT-10); `docs/hardware.md` lists it as unmeasured |
