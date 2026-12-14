# Coverage and evidence

The 22 result IDs include V5. The delivery check is separate. See [proofs](proofs.md)
for calculations and [problems](problems.md) for the evidence boundary. All
fixtures are instruments. A successful fixture cannot establish a shield's
performance.

The tables describe implemented procedures. Execution evidence is recorded
separately in [progress](progress.md) and [the review response](../reviews/response.md).
No table entry implies that a full delivery has passed.

## What the proof drivers exercise

| Entries | Input to the real verdict path |
|---|---|
| CO-1, CK-1, RX-9 | Disposable CSV and drive-file changes, with delivery validation and the prescribed tuning requests |
| TX-4 | Actual ngspice probe currents in both receive gains and transmit, both pins, including random draws |
| RX-1, RX-3, RX-5, RX-6, RX-10 | Known translating pin waveforms on the measurement grid, including gain, polarity, saturation, excursion and flatness reductions |
| RX-4 | Same analytic signed pin gains plus real ngspice AC and noise analysis, folded bands, random draws and referral |
| RX-7, RX-8 | Known recovery and filter voltages. Real window fits, gain selection, neighbours and limits |
| TX-1, TX-2, TX-3, TX-5, TX-6, TX-7 | Synthetic real RF voltages with known lines. Real spectrum extraction, calibration calls, sweeps and comparisons. These generators ignore trim and share identical spectra across equal stimuli |
| TX-8, V5 | Known inactive waveforms on two ports and constant currents. Named line fits, residual FFT integration and mode comparison, with a separate ngspice current regression |
| PR-1 | Piecewise linear terminal voltages and currents for every sequence. Actual extrema and sliding integrals. Separate ngspice pulse and powered-ramp regressions |
| LK-1 | Extracted TX and RX coefficients, actual ngspice noise, real seeded payloads and receiver. Independent ngspice validation in link_proof.py |

circuit_proof.py also runs the full RX-1 and RX-4 procedures without waveform
substitution. Timing projections, quick screens and grouped-tone
diagnostics are excluded from the full evidence.

## Interface note for CK-1

`header.csv` directions are relative to the Due. `out` means the Due drives
a shield input, `in` means a shield output enters the Due, and `inout`
means either. Every out or inout needs a clocks.csv rating, including a static
control at zero. A shield output alone requires no rating here. A source
driving a declared Due input at the top carrier contradicts that declaration.
Indirect connections that the check cannot resolve require review. Reset
pull-ups are not firmware drives.

## Test and bench plan

C denotes all three carriers, G both gains and F ±10, ±30 and ±100 kHz.
All operating measurements including noise, calibration, link, supply,
reset and protection use the filter in `operating_filters` in results.json.
At 6.765 MHz this is `filter_6p765` (LOW by default, or BASE), at
13.56 MHz it is `filter_13p56`, and at 29.7 MHz it is HIGH. RX-8 adds
a separate LOW comparison when BASE is selected. RX-9 always explicitly
requests LOW and HIGH on their original ranges. BASE has no tuning range.
A denotes nominal, every individual value and drift screen, each distinct
joint vector at all nine temperature and supply pairs, plus 200 seeded draws
only for RX-4 and TX-4. The same physical case can serve equal draws. Sweeps
screen at 10, 30 and 100 kHz. Every transient score is compared at both time steps and both
record lengths. Fixed-duration tests extend their steady references only.
The uncertainty check uses twice the sum of the step change, duration change
and disagreement between windows, per signed margin. It retries insufficient
separation and withholds a verdict on a sign reversal. The random noise
draws have their own frequency integration checks. Each draw also tests
the lower and upper estimates for the minimum referral gain, including
the transient uncertainty at the contributing corners. Calibration transfers from the same physical unit at 25 °C and
5 V. Quick mode reduces transient campaigns to the first carrier at nominal,
uses smaller sweeps and limits the overload and power sequences.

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
|interface|file. Presence, schemas, subcircuit ports, circuit parameters, five drive states at all three carriers, extra LOW receive drives with BASE, price reconciliation.|Inspect delivery and compare SMA count and jumper labeling to declarations.|
|V5|long. A, all C. Highest mean current in four inactive states and corrected TX at both signs of every TX-6 grid point and possible midpoint.|Measure series supply current in each mode and with modulation. Current meter cost (check).|
|RX-1|long. A × G. Reported LO error and complex driven gain at ±10 kHz after subtracting the silent response.|S, inject known tones ±10 kHz at C, verify tuning and recovered signed frequency on each gain.|
|RX-3|long. A × G × F. Force solver points at the ADC instants. Correct sampled phasors with 0.95 µs skew and complex Q multiplier, compare mirror to wanted at −20 dBFS.|S, set −20 dBFS at ±10, 30, 100 kHz on both gains. Compare desired and mirror complex Fourier bins after fixed correction, accounting for source image.|
|RX-4|long. A high. Compare noise and circuit gain at 10, 30, 100 kHz to 1 dB. Integrate four prescribed bands and aliases to 10 MHz on nested grids with local refinement around poles of the expanded linear network, add 0.38 mV per pin and refer to port.|50 Ω terminator (~$3). High gain, record complex samples, calibrate to input power with measured conversion gain, integrate PSD in sliding 25 kHz windows on each side, retain maximum including ADC noise.|
|RX-5|long. A × G, ±10 kHz pin gain, ±100 kHz full scale per small-signal gain, compression and time-weighted RMS residue at native time points, per pin.|S, ±10 kHz, both gains. Compare each pin peak to calibrated matched peak. Ramp to full scale, inspect slopes and amplitude compression on scope. At 100 kHz measure compression and RMS residual after removing DC and the fundamental.|
|RX-6|long. A × G. Subtract silent trace, compare peak at ±400, 500, 1000, 2000, 5000 kHz to 16 mV at 10 kHz full-scale drive.|S, set matched source level for full scale at ±10 kHz per gain, hold it through ±0.4–5 MHz. Measure peak difference from silence relative to full scale before aliasing. Unreachable tones design only.|
|RX-7|long. A × G. Compare ±30 kHz pin fits in sliding two-cycle windows 1–2 ms after ±20 kHz overload vs no overload.|Second shield and scope, both gains and signs. Switch 10 ms 0 dBm at 20 kHz to −20 dBFS at 30 kHz. Compare pin envelope in each 66.7 µs window from 1 to 2 ms with settled envelope.|
|RX-8|long. A × G. Each required filter separately, five AM tones and adjacent midpoints against carrier, two transient fits of at least 1 ms with the no-input line subtracted.|Scope at FILT, sweep AM and repeat carrier reference for each jumper at equal matched drive. Check source coverage and probe loading (check), additional RF source cost unknown if needed.|
|RX-9|calculation. Both gains and ranges, endpoints and 20 seeded points each with 500 Hz increments, error and step.|S, verify known received offsets across tuning commands including endpoints and adjacent settings. Check gaps against synthesizer datasheet.|
|RX-10|long. A × G × 5 kHz spaced offsets in band and adjacent midpoints, raw pin levels relative to same-side 10 kHz.|S, sweep ±10–100 kHz on both gains at fixed matched level. Compare uncorrected pin magnitudes to same-side 10 kHz.|
|TX-1|long. A × F, driven wanted peak squared into 50 Ω converted to dBm.|R into 50 Ω through pad, refer wanted line power back to connector across band.|
|TX-2|long. A, ±30 kHz. LO/wanted ratio after null.|R, ±30 kHz. Freeze DAC null and compare LO line to wanted line.|
|TX-3|long. A × F. Joint fits of explicit lines and interpolated residual spectral peak within ±2 MHz of each harmonic through 200 MHz.|R, sweep offsets and scan harmonics and adjacent sidebands through 200 MHz including the second harmonic on the selected 6.765 MHz filter, compare largest spur to wanted.|
|TX-4|short. A × C in TX and both RX gains. Each pin at 1.65 V, Re(Y) and Im(Y)/2πf from 1–250 kHz with nested grids and pole refinement.|Design only per owner.|
|TX-5|long. A × F, largest k × 500 kHz ± f image either side through 2 MHz.|R, sweep wanted offset through ±100 kHz, measure replicas at multiples of 500 kHz plus and minus modulation through 2 MHz offset.|
|TX-6|long. A. Raw relative and corrected absolute power every 5 kHz in band plus 1, 2, 5 kHz and midpoints.|R, sweep both sides to 100 kHz. Compare raw power to 10 kHz then corrected absolute power.|
|TX-7|long. A. Corrected mirror ratio every 5 kHz in band and adjacent midpoints.|R, sweep ±10–100 kHz after correction, ratio of mirror and wanted lines.|
|TX-8|long. A all C. Sum per-port 10 kHz–200 MHz line powers over at least 1 ms, fitting explicit edge lines before integrating residual power, in reset, idle and both RX gains.|R, terminate other port if present. Integrate calibrated power over nonoverlapping bins 10 kHz–200 MHz on each port during reset, idle and both RX gains. Verify low-end receiver coverage (check).|
|CO-1|calculation. Sum six cost entries at 5 and 20. Limit at 5, stock divided by ref count per distributor number.|Reconcile quotes for five assembled boards including all fees and connectors before excluded charges, no bench gear.|
|CK-1|calculation. Listed inputs at top C vs ratings and simple source timing. Independent circuit and rating review required.|Design only. Compare fastest drive rate on every input with rated maximum at top carrier.|
|PR-1|long. C and C + 10 kHz, each port +10 dBm, A, four power states and four ramp sequences. All independent Due sources ramp upstream of passive loads. TX uses the corrected offsets as for V5. 1 MΩ voltage loads, sliding mean off-state clamp current over 100 µs.|Scope on all four analog pins through power transitions with each port driven up to 0 dBm. Sum currents into unpowered Due with current instrumentation (check cost). Higher levels design only.|
|LK-1|long. Nominal and worst × G × four clock pairs, signed 30 kHz model and worst noise band after replay of all transient prerequisites. Decision margins checked. Gray 16-QAM, 1000 pilots, 100000 payload bits, RRC span 8, timing and gain tracking.|S, cable boards, set peak to half scale for each gain and C. Send 100,000 known bits at 100 ksym/s 16-QAM RRC 0.35 for all four ±30 ppm clock sign pairs. Align and count bit differences, check means of setting clock errors (check).|

### Reproducible cabled LK-1 procedure

1. Obtain owner approval before any transmission. Use a shield on each Due
   in half-duplex roles with a cabled, attenuated 50 Ω path. Verify termination,
   isolation, maximum safe levels and the actual attenuation before enabling
   the source. Measure each board's reference error independently. Without a
   way to set and verify the four clock pairs, record those cases as not run.
   A reference or frequency counter and its cost are unverified.
2. For each carrier select the declared filter. At 25 °C and 5 V measure
   the TX null, signed image calibration and both gain-specific RX corrections.
   Save the settings by unit. Hold them through changes of supply and
   temperature. Record signed ±30 kHz reference levels, mirrors and thirds.
   Terminate the RX input and measure its band noise separately.
3. Use link_model.symbols_and_pulse for the exact seed, Gray mapping, pilot,
   and 100 ksym/s, five-samples-per-symbol RRC waveform. Apply the saved TX
   correction and verify the DAC headroom. Capture A1 and A0 at the interface
   rate and skew. Adjust the pad until the larger signal peak is 0.8 V about
   its own DC level. Check unclipped operation at both pins. Save the pad
   and scope record for each gain.
4. At each carrier and gain exercise (−30,−30), (−30,+30), (+30,−30) and
   (+30,+30) ppm in TX,RX order. Log actual clock errors. Capture the pilot,
   25,000 payload symbols and tail. Apply the fixed RX correction including
   sampling skew. Align acquisition to the pilot, then use link_model.receive
   with only the first 1,000 symbols known. Compare the remaining 100,000 bits
   to the seed-1 payload. Keep the capture, calibration, environment and
   count. Any payload error fails that measured case. Lost synchronization
   or missing data must not be reported as zero errors.
5. Repeat with roles exchanged where both boards are available. Report
   measured boards separately from the synthesized worst pair. Real captures
   already contain noise. Do not add the seed-2 model noise to them.
