# Coverage and evidence

Every ID has a test entry. Only the five cheap entries completed their full
stand-in selection in results.json. No full transient campaign is certified.
A proof here means the measurement distinguished good and broken fixtures.
It does not establish design compliance or prove the whole sampler on that ID.

| IDs | Evidence from this run | Time basis |
|---|---|---|
| interface, CO-1, CK-1, RX-9, TX-4 | Good and broken delivery, arithmetic, drive and AC fixtures. Full stand-in selection passed. A separate 1 kΩ sampled failure reached JSON. | 1.32, <0.01, <0.01, 15.44, 11.44 s respectively under load |
| RX-1, RX-3, RX-4, RX-5, RX-10 | Translated circuit pass and fail screens. RX-3 uses a drifting Q channel. RX-4 changes noise resistance. RX-10 also has FFT tests below. | RX trace, plus AC and noise for RX-4 |
| RX-6 | Analytic and circuit pass and fail, 9.95 mV and 1.387 V on circuit. | 11 traces per gain beyond reference gain |
| RX-7, PR-1 | Both circuit screen outcomes. RX-7 quick uses one sign pair. PR-1 quick exercises one port, tone and powered order plus both off probes. | Recovery and protection rows below |
| RX-8, RX-10 groups | Clean and broken analytic FFT sweeps at both steps. Both ngspice outcomes and comparison to singles on fixture. | Group rows below |
| TX-1, TX-2, TX-3, TX-5, TX-6, TX-7 | Analytic pass and fail through shared spectra. Clean injected-line ngspice screens passed. Broken circuit run stopped during calibration. | Spectrum and TX sweep rows below |
| TX-8, V5 | Analytic pass and fail. Startup and supply endpoint regressions. After export reduction the stand-in gave 5 mA in TX and RX and zero RX port power. | Four inactive traces and a raw TX tone shared |
| LK-1 | Only a clean analytic link with circuit noise ran to zero errors. No validated worst pair or pass verdict. | Includes RX, TX and noise. Decoder time unknown |

The following are measured **seconds per deck** on the stand-in at
13.56 MHz. A campaign multiplies these by its selected corners and
stimuli. Actual times for full limits are unknown. See timing.txt for
counts and parallel estimates.

| Deck | CPU seconds | Elapsed seconds |
|---|---:|---:|
| RX trace / RX-10 group | 1.66 / 2.47 | 3.28 / 4.42 |
| RX-4 noise per pin / gain | 0.10 / 0.016 | 0.29 / 0.07 |
| RX-7 overload / reference | 14.13 / 2.40 | 27.38 / 3.15 |
| RX-8 single / AM group | 3.74 / 4.24 | 6.55 / 6.90 |
| TX spectrum / sweep / low offset | 12.17 / 2.57 / 7.20 | 15.70 / 3.56 / 10.80 |
| Inactive | 19.72 | 28.18 |
| PR-1 powered / off voltage / clamp | 7.86 / 3.10 / 11.41 | 11.07 / 6.72 / 22.80 |

## Test plan

C denotes the three carriers, G both gains and F ±10, ±30 and ±100 kHz. A denotes
the full interface corner sequence on three supply rails, with 200 additional draws only for RX-4 and TX-4. Quick uses
nominal 25 °C, 5 V only and reduces all transient campaigns to the first
carrier. Quick RX-7 uses low gain and positive offsets. Except LK-1, full transient campaigns repeat nominal and worst cases at half step and transfer calibration from the same unit at
25 °C. See problems.md for unresolved coverage.

Bench plans only. Use cabled, terminated connections, with owner approval before
any transmission. Repeat at C, both supply endpoints and the three temperatures
where applicable. Use the same unit's 25 °C calibration throughout. Bench samples
cannot establish all tolerance extremes. Equipment costs below come from the
requirements (check). Two Dues and scope on hand. Station R adds an HF-capable
RTL-SDR (~$40), attenuators and SMA cables (~$15). Calibrate receiver gain,
frequency response, noise floor, attenuation and own spurs before comparing lines.
Station S uses the second shield characterized first with R (same cost).
Check dynamic range and frequency coverage before relying on either.

|ID|Layer, sweep and corners|Bench procedure and incremental equipment|
|---|---|---|
|interface|file. Presence, schemas, subcircuit ports, circuit parameters, five drive states, price reconciliation.|Inspect delivery and compare SMA count and jumper labeling to declarations.|
|V5|long. A, all C. Mean supply current in TX +30 kHz and four inactive states.|Measure series supply current in each mode and with modulation. Current meter cost (check).|
|RX-1|long. A × G. Reported LO error and ±10 kHz pin gain.|S, inject known tones ±10 kHz at C, verify tuning and recovered signed frequency on each gain.|
|RX-3|long. A × G × F. Correct sampled phasors with 0.95 µs skew and complex Q multiplier, compare mirror to wanted at −20 dBFS.|S, set −20 dBFS at ±10, 30, 100 kHz on both gains. Compare desired and mirror complex Fourier bins after fixed correction, accounting for source image.|
|RX-4|long. A high. Compare noise and circuit gain at 10, 30, 100 kHz to 1 dB. Integrate four prescribed bands and aliases to 10 MHz at 1 kHz resolution, add 0.38 mV per pin and refer to port.|50 Ω terminator (~$3). High gain, record complex samples, calibrate to input power with measured conversion gain, integrate PSD in sliding 25 kHz windows on each side, retain maximum including ADC noise.|
|RX-5|long. A × G, ±10 kHz pin gain, ±100 kHz full scale per small-signal gain, compression and RMS residue, per pin.|S, ±10 kHz, both gains. Compare each pin peak to calibrated matched peak. Ramp to full scale, inspect slopes and amplitude compression on scope. At 100 kHz measure compression and RMS residual after removing DC and the fundamental.|
|RX-6|long. A × G. Subtract silent trace, compare peak at ±400, 500, 1000, 2000, 5000 kHz to 16 mV at 10 kHz full-scale drive.|S, set matched source level for full scale at ±10 kHz per gain, hold it through ±0.4–5 MHz. Measure peak difference from silence relative to full scale before aliasing. Unreachable tones design only.|
|RX-7|long. A × G. Compare ±30 kHz pin fits in 15 windows 1–2 ms after ±20 kHz overload vs no overload.|Second shield and scope, both gains and signs. Switch 10 ms 0 dBm at 20 kHz to −20 dBFS at 30 kHz. Compare pin envelope in each 66.7 µs window from 1 to 2 ms with settled envelope.|
|RX-8|long. A × G. Declared filter, five AM tones and adjacent midpoints against carrier, two 1 ms transient fits.|Scope at FILT, sweep AM and repeat carrier reference for each jumper at equal matched drive. Check source coverage and probe loading (check), additional RF source cost unknown if needed.|
|RX-9|calculation. Both ranges, endpoints and 20 seeded points each with 500 Hz increments, error and step.|S, verify known received offsets across tuning commands including endpoints and adjacent settings. Check gaps against synthesizer datasheet.|
|RX-10|long. A × G × 5 kHz spaced offsets in band and adjacent midpoints, raw pin levels relative to same-side 10 kHz.|S, sweep ±10–100 kHz on both gains at fixed matched level. Compare uncorrected pin magnitudes to same-side 10 kHz.|
|TX-1|long. A × F, wanted peak squared into 50 Ω converted to dBm.|R into 50 Ω through pad, refer wanted line power back to connector across band.|
|TX-2|long. A, ±30 kHz. LO/wanted ratio after null.|R, ±30 kHz. Freeze DAC null and compare LO line to wanted line.|
|TX-3|long. A × F. Interpolated spectral peak within ±2 MHz of each harmonic through 200 MHz.|R, sweep offsets and scan harmonics and adjacent sidebands through 200 MHz including LOW second harmonic, compare largest spur to wanted.|
|TX-4|short. A × C in TX and both RX gains. Each pin at 1.65 V, Re(Y) and Im(Y)/2πf from 1–250 kHz by 1 kHz.|Design only per owner.|
|TX-5|long. A × F, largest k × 500 kHz ± f image either side through 2 MHz.|R, sweep wanted offset through ±100 kHz, measure replicas at multiples of 500 kHz plus and minus modulation through 2 MHz offset.|
|TX-6|long. A. Raw relative and corrected absolute power every 5 kHz in band plus 1, 2, 5 kHz and midpoints.|R, sweep both sides to 100 kHz. Compare raw power to 10 kHz then corrected absolute power.|
|TX-7|long. A. Corrected mirror ratio every 5 kHz in band and adjacent midpoints.|R, sweep ±10–100 kHz after correction, ratio of mirror and wanted lines.|
|TX-8|long. A all C. Sum per-port 10 kHz–200 MHz line powers over 1 ms in reset, idle and both RX gains.|R, terminate other port if present. Integrate calibrated power over nonoverlapping bins 10 kHz–200 MHz on each port during reset, idle and both RX gains. Verify low-end receiver coverage (check).|
|CO-1|calculation. Sum six cost entries at 5 and 20. Limit at 5, stock divided by ref count per distributor number.|Reconcile quotes for five assembled boards including all fees and connectors before excluded charges, no bench gear.|
|CK-1|calculation. Listed input frequencies at top C vs both ratings.|Design only. Compare fastest drive rate on every input with rated maximum at top carrier.|
|PR-1|long. C and C + 10 kHz, each port +10 dBm, A, four power states and four ramp sequences. 1 MΩ voltage loads, sliding mean off-state clamp current over 100 µs.|Scope on all four analog pins through power transitions with each port driven up to 0 dBm. Sum currents into unpowered Due with current instrumentation (check cost). Higher levels design only.|
|LK-1|long. Nominal and worst × G × four clock pairs, provisional 30 kHz model and worst noise band. Gray 16-QAM, 1000 pilots, 100000 payload bits, RRC span 8, timing and gain tracking.|S, cable boards, set peak to half scale for each gain and C. Send 100,000 known bits at 100 ksym/s 16-QAM RRC 0.35 for all four ±30 ppm clock sign pairs. Align and count bit differences, check means of setting clock errors (check).|
