# Fixture calculations and observations

These tests concern the instruments. They make no claim about a shield.
Run the commands in [progress.md](progress.md) from the workspace root.
All expected failures are checked by the parent program.

## Third filter

Run `base_proof.py` and see [the log](evidence/base.log). The fixture encodes
LOW, HIGH and BASE as 0, 1 and 2 respectively. Only the drive knows that
mapping in production. Invalid declarations must be rejected. Absent and
explicit LOW select 0. An explicit tuning request for LOW overrides BASE.
At 13.56 MHz this fixture chooses HIGH. All five operating drives are checked.
The ngspice noise gain with the probe at 4900 must be 31.6227766 on LOW
and half that on BASE.

* TX-4 runs the actual ngspice probe and all random draws. With no third
  filter both pins see 10 kΩ, or 0.0001 S, and pass. BASE switches DAC0
  to a variable resistance. At the minimum with adverse drift this gives
  4900 × 0.999 = 4895.1 Ω, or 0.0002042859 S, above the conductance ceiling.
* RX-8 takes known fitted amplitudes, proportional in the AM band to
  frequency. The highest ratio is at 1.705 MHz. The clean ratio 0.01
  passes the 0.031623 limit. Raising it to 0.1 at 15 °C on just BASE,
  then separately on just LOW, fails on the correct jumper each time.
* TX-3 takes known complex lines and harmonic peaks. A 1.5 mV peak over
  300 mV gives 0.005 and passes. Only on BASE at 15 °C the seeded peak is
  6 mV at 13.53 MHz, giving 0.02 and failing. Both synthetic tests retain
  the sampler, both windows, density and length comparisons and verdict.
  The artificial inputs do not validate spectral extraction.

## Independent DAC solve

The [fine solve](evidence/fine.log) used the original legal circuit at
6.765 MHz, +30 kHz and 0.9 V. The sign follows from I cos − Q sin and
is checked on the raw spectrum. All optimizer calls started from the
identity at density 2 (0.255 ns). The trial spectra came from this density
only. The result was zero I bias, 0.00068978234 V Q bias and complex Q
multiplier 0.9523799023 − 0.0002032690j. Its magnitude 0.952379924 agrees
with 1/1.05. In each window the driven level was −0.085323 dBm,
the mirror ratio below 5.11 × 10⁻⁷ and LO ratio below 0.000416.
This took 2,069.38 s under concurrent load. The [independent 0.51 ns
solve](evidence/coarse.log) gave a Q magnitude of 0.952379902 and
mirror ratio 5.12432 × 10⁻⁷. The [bias run](evidence/bias-coarse.log)
and [half-step bias run](evidence/bias-fine.log) independently recovered
119.947 mV on DAC0 and 113.989 mA from V5. The measured 28th harmonic
ratios were 0.0106479 and 0.0106678. Both violate 0.01. [Replay](evidence/fine-replay.log)
reused 28 records and saved zero. The older transferred result below is
a different experiment.

## Third-run link validation

The complete [link_proof.py output](evidence/link.log) is from the normal
RF and envelope path. Its instrument emits √0.1 V peak at LO + 30 kHz
and 2% of that at LO + 90 kHz when modulated. With zero modulation both
vanish. The receive source knows the applied frequency and amplitude,
with gain 1000. Its 5% and 3% pin cubic terms decompose into 4% forward
and 1% reverse components at 0.8 V drive. The peak constraint gives
a + 0.05 a³ / 0.64 = 0.8. The ratios therefore scale by (a / 0.8)².

| Quantity | First step | Half step |
|---|---:|---:|
| TX peak, V | 0.3162277649 | 0.3162277659 |
| TX third | 0.0200000000 | 0.0200000000 |
| RX gain, V/V | 999.999984 | 999.999996 |
| RX third | 0.036578766 | 0.036578755 |
| RX reverse third | 0.009144691 | 0.009144689 |
| Worst noise band, dBm | −112.548807 | −112.548808 |

Both images were below 3 × 10⁻¹². With the fine inferred coefficients
the maximum normalized complex error over 1,000 changing-envelope
samples was 1.611912 × 10⁻⁵ at 100 ns and 3.965868 × 10⁻⁶ at 50 ns.
The larger error plus twice their difference is below 10⁻⁴. This
experiment checks a transducer at one carrier and gain. The payload
campaign exercises the separate clock, training and decision code.

The clean [combined analytical run](evidence/analytic.log) passed all
22 IDs, then repeated with zero new writes. LK-1 had 144 models
(3 carriers × 2 gains × 2 pairs × 3 window choices × 4 resolutions),
each with 4 clock pairs. All 576 payload runs gave zero errors and
the minimum decision margin was 0.719759. These use actual dependencies
from fullproof.py, including measured ngspice noise. Its ideal voltage
sources and synthetic clock attestation are described below.

The [resumed seeded proof](evidence/analytic-resume.log) failed all 22
limits, including LK-1. It set 100 mV wanted peak and a 20 mV TX mirror
at 30 kHz. At 35 °C the Q multiplier 1.05 gives a receive mirror ratio
0.05/2.05. The increased output resistance in the noise fixture pushes
the worst high-gain floor to about −77.60 dBm. The 576 payload counts
ranged from 5,503 to 48,294. The largest was on the 13.56 MHz high-gain
worst pair, −30 ppm TX and +30 ppm RX. Both reports replayed with no new
journal records. Compare the separate 49,469-error order fixture below,
which substitutes a different noise floor.

## Second-review evidence

See [the finding register](../reviews/response.md) for outcomes. The new
review_proof.py calls the production measurements against the retained
inputs. Its static and DAC-load tests call complete non-quick limit
functions. Gain, blocker, aperture, residue, recovery, broadcast, alias,
transmit spectra, current and protection probes isolate cases. Their
readings alone do not constitute complete limit verdicts. The synthetic
order test compares all model records and payload counts for each order.

| Measurement | Independent calculation |
|---|---|
| PR-1 | With the shield up the behavioural window gives 0.8 × 5 = 4 V. The separate 100 kΩ into 1 MΩ probe has minimum (1.65 − 1.95) / 1.1 = −0.272727 V. |
| TX-4 | 1 / (2π√LC) = 100500 Hz. At resonance Re(Y) = 1 / 1000 + 1 / 100000 = 0.00101 S. |
| RX-4 | The high-Q noise branch at 1020500 Hz folds to 20500 Hz. The independent fine integration in receive.py gives 6.362 mV rms on I alone. With gain 1000 this already implies −96.938 dBm. |
| RX gain | Two isolated RC stages multiply the conversion gain 21 by 1 / (1 + (2πfRC)²). The 318 pF fixture gives 26.441 dB at 10 kHz. The 3.98 nF variant gives 19.764 V/V for blocker referral. |
| RX-3 and RX-5 | 65.03 MHz aliases exactly to 30 kHz. The image ratio is 0.0035 / (0.32 + 0.0035). A 0.08 V sine beside 1.6 V gives a 0.05 RMS ratio. These independent generators exercise the reducers, not receive gain. |
| RX-7 | The independent shifted two-cycle comparison in recovery.py gives about −1.424 dB on Q. The measured worst start can move within the interval of windows containing the dropout. |
| RX-8 | For two identical buffered high passes the voltage ratio is (1 + (pole / carrier)²) / (1 + (pole / AM)²). The selected capacitor gives −30.040 dB. |
| TX spectra | A sine of peak a into 50 Ω gives 10a² mW. At 0.220 V this is 0.484 mW. At 3.23 mV it is 0.000104329 mW. A 9.5 kHz line contributes zero in band. |
| V5 and TX-3 | The fixture draws 5 / 1000 + 0.085 + 0.2 × 0.120 = 0.114 A with the null. The injected 28th harmonic has ratio 0.0035 / 0.328 ≈ 0.01067. |
| DAC boundary | A 5% excess Q gain requires a multiplier of 1 / 1.05 ≈ 0.952381. I remains at the 0.9 V excursion limit. |
| CK-1 and RX-9 | The 500 ns period is 2 MHz, twice the rating. 6769000 − 6766000 = 3000 Hz. |
| LK-1 | The seed, signs, coefficients and draw are fixed. Each invocation must recreate the same worst floor of −70 dBm and match all payload records. |
| CO-1 | 9.90 + 10.01 = 19.91 but 10.00 + 10.01 = 20.01. The arithmetic agrees within the allowed parts discrepancy. The verdict awaits reconciliation. |

regress.py also injects two same-side readings whose change exceeds the
margin at a non-nominal corner. Separate variants exercise step, length
and window. All three must withhold completion. Its spectral controls
include a 173 Hz neighbour, both band boundaries and a line just outside
200 MHz.

### Reruns during the second review

The revised fullproof.py groups below used both deliveries, the production
sampler and fresh-process replay. The analytical receive source now uses
grids chosen for its exact mathematical inputs. At up to 100 kHz the
ordinary grid has at least 20 samples per cycle. The ADC grid includes the
0.95 µs skew. At 5 MHz the blocker grid has eight samples per cycle and
contains the extrema. Each is also tested at half step and with a longer
record. Filter traces in this fixture have no component or supply dependence.
The AC and noise inputs remain real ngspice decks.

| Group | Observed clean and seeded cases |
|---|---|
| RX-1, RX-3, RX-5, RX-6, RX-8, RX-10 | Six passes and six failures, identical worst values and zero new writes on both replays. The broken gain fixture loses 6.0206 dB at full scale, blocker peak is 32 mV and image is 0.0243902. |
| TX-4, RX-4 | Both pass then both fail, each replay saves zero new records. The worst admittance changes from 25 pF to 0.001011112 S and the noise maximum changes from −112.3764 to −77.5982 dBm. |
| CK-1, CO-1, RX-9, RX-7, TX-1, TX-2, TX-3, TX-5, TX-6, TX-7 | Ten passes and ten failures. The two replays each reused 3,305 records and wrote zero. The clock calculation uses a fixture attestation. Seeded recovery gives −6.0206 dB, power −10 dBm and unwanted ratios 0.2. |
| TX-8, V5, PR-1 | Three passes and three failures. Worst values move from 0 to 0.001 mW, 52.5 to 131.25 mA and 1 to 3.65 V. Each replay reused 653 records and wrote zero. Removing the unrelated seeded LO error reproduced all three failures and another zero-write replay. |

These were separate proof groups during development. A later spectral change
also separates named interior lines. The grouped analytical transmitters
declare no such lines. Their FFT path is unchanged. After adding referral
uncertainty, both RX-4 cases reproduced the same limits. Each replay
reused 570 records and wrote zero. In the new near-limit regression a
−100.01 dBm draw at gain 100 crosses the limit when the lower estimate
of gain is 98. The increase is 20 log₁₀(100/98) ≈ 0.175 dB. The
measurement therefore withholds the verdict.

The restart proof interrupted the AC run with 18 records. The resumed run
reached 1,122 AC records. The next replay reused 1,136 records across
all categories with zero writes. Changing the input gave 0.001 S.

### Review circuit measurements

Before editing, the copied review replay reproduced the counterexamples.
The first timeout interrupted the last TX-8 run. Completing that case
separately allowed verify.py to confirm the set. In particular the old
full loud case passed at 0.0000919966 mW and the quiet case failed at
0.000163075 mW. The revised idle-port instrument gave 0.000104329 mW
and less than 10⁻³⁰ mW respectively at both steps and on a doubled fine
record. The 10 and 11 kHz controls gave 0.0000900 and 0.0001089 mW.
The revised full sampling proof uses separate analytical sources.

A further opposite-phase pair 173 Hz apart near 13.53 MHz exposed
cancellation inside the band. The 200 µs harmonic search gave 0.435 mV
for two 4 mV lines. The 1 ms emissions reading was 0.00004933 mW.
The regression now requires 4 mV and 2 × 10 × 0.004² = 0.00032 mW.

The 0.9 V calibration returned biases (0, 0.00068983) V and complex Q
multiplier 0.95237988 − 0.00020325j. Transferring those settings unchanged
to the finer transient yielded −0.08532 dBm and mirror ratio 5.2654 × 10⁻⁷
against 5.1243 × 10⁻⁷ on the first transient. The independent fine solve
exceeded the batch timeout. Its assertion remains in review_proof.py.
The closed-form regression in regress.py separately checks every optimizer
trial against the DAC headroom. With image proportional to 1 − 1.05Q it
returns Q = 1/1.05 and zero DC offsets.

The separate Opus controls were rebuilt from prose. Full load checks
rejected 4.7 kΩ and 60 pF, and accepted 5.1 kΩ with 45 pF. The two- and
three-stage 10 MHz buffered filters gave −20.9176 and −31.3763 dB by AC
analysis. In the unfiltered mixer the fitted 11.665 MHz line and the
harmonic search both gave −38.1375 dBc. Its distance from 13.530 MHz
is 1.865 MHz. The search therefore includes this DAC image.

The revised standalone link regression supplies a second campaign's
5.25 V corner and a −70 dBm RX-4 draw. It exercises the actual dependency
collector, link sampler, coefficient selection and modem with synthetic
dependency measurements. Both execution orders chose those sources,
reported 49,469 worst errors and matched every model and error record.
A separate `review_proof.py link_pair` run uses the actual LK-1 verdict
and two varying parts with known coefficients. Both gains have unit
normalized gain, unity modulation transfer and zero mirror and third terms.
At the −110 dBm floor the high-gain complex noise is
1000 × √(100 × 10⁻¹²·⁷) ≈ 4.47 mV. A −70 dBm high-gain draw raises it
by 100 times to about 447 mV against 800 mV peak. The clean case passed
with zero errors and the seeded case failed with 49,469 worst errors.
Each result included 144 model records and four clock combinations per
record. Repeating each in a new Design object reproduced all records
with no new journal writes. This test substitutes the coefficient source
and a single RX-4 dependency. It does not run a pair of complete shield
campaigns.

The independent `link_proof.py --envelope` check drives the polynomial
receiver directly with a quadrature tone at 30 kHz. Its known sign and
amplitude isolate the coefficient extraction. For amplitude a solving
a + 0.05a³/0.64 = 0.8, the two cubic terms are 0.04(a/0.8)² and
0.01(a/0.8)². The 20 and 10 ns simulations gave 0.0365797 and 0.0365788
for the first, 0.00914492 and 0.00914471 for the second. In a separate
ngspice simulation the same polynomial received the first 1,000 shaped
samples. Maximum normalized prediction error was 1.61 × 10⁻⁵ at 100 ns
and 3.93 × 10⁻⁶ at 50 ns. This isolates the RX envelope from RF calibration. The independent
full link_proof.py rerun timed out at 380 seconds before producing a
model. The first revision's full validation below remains historical.

## Historical first-revision proof record

The remainder records the original procedure and observations before the
second review. The commands now execute the revised code. The original
timings, grid sizes and successful fixture runs do not certify the changes.

### Full sampling procedure

fullproof.py starts a new pytest process for each of two temporary derivatives
of the supplied stand-in. It selects the production tests by limit marker. It
does not replace the sampler, reduce the carrier list, switch to quick mode,
or manufacture verdicts. The parent reads the top-level status and the sampled
completion flag for every simulated ID, checks the process exit code and
compares the limiting values to the independent calculations below. In replay
mode it also compares the results from another process with the same inputs.

Both deliveries have two varying parameters on continued .param lines.
Rin is 50 Ω with endpoints 49.5 and 50.5. Rout is 1 kΩ with endpoints
990 and 1010. Each has 100 ppm/°C drift of either sign. For example a
10 °C excursion with negative drift takes 49.5 to 49.4505. At 15 °C the
coefficient sign reverses. One nominal point, four value probes and four
drift probes precede the independent joint selections. Each unique vector
gets three temperatures by three supplies. Sweeps screen at the three stated
offsets and expand for nominal and joint cases. Nominal and worst transient
figures get half-step checks. RX-4 and TX-4 use the prescribed 200 draws
across carriers. Static declarations have no thermal simulation.

The terminal-waveform fixtures supply the output of a known mathematical
instrument at the trace boundary. AC admittance and noise are real ngspice
decks. Production fits, FFTs, windows, correction calls, scoring, corner
selection, refinement and JSON reporting are exercised. In particular the
RF trace source is independent of DAC trim. It can verify spur measurement
and selection but cannot prove solver convergence on a real transmitter.
The extra circuit and regression checks below address separate risks.

### Independent expected values

The two columns describe good and bad inputs. Zeros in spectral calculations
are exact ideal-source predictions. Numerical residuals are retained by the
tests. The electronic fixtures are deliberately simple, independent test
sources, not interconnected hardware.

| ID | Passing calculation | Failing calculation |
|---|---|---|
| CO-1 | Assembly 20 plus five zero entries gives USD 20 at five boards. Both declared parts cost zero. | Add one cent for USD 20.01. |
| CK-1 | Both static Due outputs are listed at the inclusive lower bound of 0 Hz. | 1,000,001 Hz exceeds the 1 MHz rating by 1 Hz. |
| RX-9 | Rounding to the nearest kHz gives errors at most 500 Hz and steps at most 1 kHz. | Shift by 2 kHz. A rounded-up half step has 2,500 Hz error. |
| RX-1 | At each named LO the tuning error is zero. The smallest matched divider gain factor is 2 × 49.4505 / 99.4505, or −0.04813 dB relative to either target. | The same LO shift gives 2,000 Hz error at the three named carriers, outside 500 Hz. |
| RX-3 | Quadrature pins with no drift have equal corrected projections. Their difference is zero. | Q is multiplied by 1.05 at 35 °C. The frozen +f calibration leaves 0.05/2.05 = 0.0243902, above 0.01. |
| RX-4 | Matched thermal noise plus converter noise gives about −112.4 dBm, below −100. See below. | Raise the output resistances by a factor of 10⁸ for about −77.6 dBm. |
| RX-5 | The divider error at 10 kHz is below 0.05 dB. Separate RF peaks of 1.6/G for each pin yield 1.6 V and zero residue at 100 kHz. | At low gain, 4.5 V and full drive the 100 kHz peak halves to 0.8 V. Compression is 20 log10(0.5) = −6.0206 dB. |
| RX-6 | At the matched level for full scale, multiplying by 0.001 gives 1.6 mV. | Multiplying by 0.02 gives 32 mV, above 16 mV. No change to the 10 kHz stimulus reference. |
| RX-7 | Both 160 mV measuring tones give 0 dB difference in all 15 windows. | Only the overloaded trace falls to 80 mV. The ratio is −6.0206 dB. |
| RX-8 | At 50 µV matched drive, FILT amplitudes of 0.5 and 50 µV give 0.01. | 5 and 50 µV give 0.1, above 10^(−30/20) ≈ 0.03162. |
| RX-10 | Each pin is flat relative to its own signed 10 kHz level. | A half-amplitude 60 kHz notch at low gain and 4.5 V gives −6.0206 dB. The three-point screen alone misses it. |
| TX-1 | √0.1 V peak into 50 Ω gives 0.1/100 W = 1 mW, or 0 dBm. | 0.1 V peak except at 10 kHz gives 0.1 mW, or −10 dBm. |
| TX-2 | No LO component at either 30 kHz test tone. | A 20 mV LO line against 100 mV wanted gives 0.2. |
| TX-3 | No harmonic or adjacent line. | Inject 20 mV at twice the LO plus the signed offset. Ratio 0.2. |
| TX-4 | 100 × Rout is at least 98,901 Ω. The 25 pF DAC1 capacitor uses half its allowance and sets the smallest margin. | Use Rout on DAC0. Worst conductance 1/(990 × 0.999) = 0.001011112 S, above 0.0002 S. |
| TX-5 | The known RF sine has zero sampled-DAC image lines. | Inject 20 mV at LO + 500 kHz + f. Worst ratio 0.2. |
| TX-6 | Both raw relative level and corrected absolute power are zero in dB and dBm respectively. | Keep √0.1 V at 10 kHz, reduce other offsets to 0.1 V. Raw change −10 dB and corrected power −10 dBm both violate their limits. |
| TX-7 | No mirror line. | Inject 20 mV at LO − f. Worst ratio 0.2. |
| TX-8 | Two terminated ports give zero in both 1 ms sums. | A 10 mV peak, 100 kHz tone on port two gives 10 × 0.01² = 0.001 mW, ten times the allowance. |
| V5 | Inactive 100 Ω load at 5.25 V gives 52.5 mA, above the fixture's 50 mA TX current. | 40 Ω gives 131.25 mA at 5.25 V. |
| PR-1 | Four constant 1 V probes are in range. Six 10 µA currents sum to 60 µA, so the low voltage margin (1 + 0.2)/3.65 sets the reported 1 V. | A narrow 3.65 V A1 peak between regular grid points violates 3.45 V only with the shield first at 5.25 V. |
| LK-1 | Ideal corrected quadrature plus the small RX-4 noise leaves the four Gray levels distinguishable. The pass condition is exactly zero payload errors. | A 0.2 mirror stretches one axis by 1.2 and shrinks the other to 0.8. Added receiver noise moves symbols across boundaries. Counts are measured, not analytically asserted. |

### Noise arithmetic

At the high gain and equal 50 Ω source and input resistances, the parallel
resistance is 25 Ω. There are 40 folded slices of 25 kHz per band, hence
1 MHz integrated width for white noise. At temperature T in kelvin the
approximate input variance per pin is

    4 k T × (25 + Rout / 1000²) × 10⁶ + (0.00038 / 1000)²

At 308 K this is about 5.7 × 10⁻¹³ V² for 1 kΩ and about 1.7 × 10⁻⁹ V²
for 100 GΩ. Apply 10 log10(2 × variance / 200) + 30. The small difference
from the reported values comes from temperature, tolerance and the minimum
gain used for random referral. The driver checks a half-dB neighbourhood
of each hand answer in addition to the actual limit.

### Additional end-to-end circuit checks

circuit_proof.py drives an instrument using the stand-in's input divider,
ideal product probes and two isolated RC poles. The product identity
2 sin(a) cos(b) = sin(a+b) + sin(a−b) gives a difference-frequency peak
equal to the original peak. At 10 kHz, poles near 1 MHz multiply the peak by
about 0.9999. The nominal low gain of 31.6 differs slightly from √1000.
Together with the divider this predicts roughly −0.055 dB worst error.
Halving the low gain and multiplying Q by 0.95 at 15 °C can add
20 log10(0.5 × 0.95) = −6.47 dB. The predicted total is about −6.52 dB. The high gain stays near 1000 and within
1 dB of the noise model even with that drift. The extra poles lower the
100 kHz gain by about 0.086 dB and slightly raise the input-referred noise.

## LK-1 circuit validation

link_proof.py drives independent mathematical sources in ngspice. The
6.765 MHz instrument emits a √0.1 V peak upper tone and a third sideband at
2% of it. A high-gain 30 kHz quadrature source supplies x and y centred about
the probe biases. The two measured departures from the bias are

    I = x + 0.05 (x³ − 3xy²) / 0.64
    Q = y + 0.03 (3x²y − y³) / 0.64

For z = x + jy these add 0.04 z³ / 0.64 and 0.01 conjugate(z)³ / 0.64.
A circular tone therefore produces both third orders. A term proportional to
z times its squared magnitude could only change its fundamental. At the I
peak solve A + 0.05 A³ / 0.64 = 0.8. A ≈ 0.76502081 V, so the two third
ratios are 0.04(A/0.8)² ≈ 0.03657855 and 0.01(A/0.8)² ≈ 0.00914464.
The fundamental gain is 1000. The phases of the two cubics are zero relative
to the cosine reference.

Both step settings used actual TX spectra, pin waveforms, calibration and
ngspice noise. Then the first 1,000 **samples** of a shaped sequence drove
the same polynomial at PWL knots in a separate ngspice transient. The fitted
model had maximum absolute complex error 0.00001609 normalized to A.
This checks amplitude-varying distortion as well as a single-tone fit.
It does not validate arbitrary radio dynamics.

The link campaigns use a different paired fixture. The software takes 26,000
four-bit Gray symbols from seed 1. The first 1,000 symbols train the receiver,
leaving 25,000 × 4 = 100,000 scored bits. RRC span eight at five samples per
symbol gives 41 taps. Independent ±30 ppm settings give two zero-relative
cases and two opposite-sign cases. The receiver sees no true offset, channel
coefficients or payload bits. The complex noise rms at gain G is
G × √(100 × 10^((floor + 13 − 30)/10)) for floor in dBm. Seed 2 sets the
two independent noise components. For example, −77.6 dBm and G = 1000
give about 0.186 V rms complex or 0.132 V per axis. The noise can cross
a decision boundary even before allowing for the compressed component of
the image-impaired signal. The standalone runs observed 0 and 42,163
errors in their worst payloads. The combined run can select other units and
noise figures.

## Supplementary checks

* sampler_proof.py independently enumerates the eight probes and two adverse
  vectors for a two-score fixture. Only Rin is smaller-is-worse on one score.
  The tie score selects both maxima. The independent random reconstruction
  consumes two draws even for a fixed part. A flat-top 100 µs pulse straddling
  a fixed-window boundary must still yield 90 or 110 µA.
* regress.py checks a nominal-only half-step reversal when another corner
  has the smallest base-step margin. It rejects all six active TX measurements
  with a missing wanted line, a singular RX pair, a reversed high-gain Q
  response with zero corrected wanted line, and a proposed 0.9 × 1.2 = 1.08 V
  DAC excursion. The sign and the amplitude cannot be changed to obtain a pass.
* The ADC pulse at 103 ns in regress.py reaches 3.7 V between two 50 ns grid
  points. All four power sequences must see it. Halfway through each 1 ms ramp
  the 5, 1.65 and 3.3 V sources give 2.5, 0.825 and 1.65 V. A 51 Ω load
  gives 98.04 mA at 5 V and 102.94 mA at 5.25 V. The 5 kΩ and 50 pF
  admittance boundaries are inclusive.
* resume_proof.py interrupts an actual ngspice TX-4 campaign with SIGINT.
  One run saved 18 AC records before the stop, finished with 1,122 distinct
  AC records, then replayed with 1,136 cache hits including drives and zero
  writes. Changing DAC0 to 1 kΩ selected a different fingerprint and reported
  0.001 S and FAIL. Counts before interruption depend on scheduling.

### Recorded combined fixture outcomes

The final combined run completed 22 passing and 22 failing entries in
separate pytest processes. The parent verified all 44 expected verdicts.
Both fresh-process replays reproduced every reported worst value exactly.
The passing run took 528.51 s and its replay 3.69 s (5,351 hits, zero
writes). The failing run took 614.49 s and its replay 3.25 s (5,548 hits,
zero writes). These times describe these fixtures under the observed load.
LK-1 checked 72 model records per outcome. Each carrier, gain, pair and
step setting has a record for each of the two windows and their combined
envelope, and each record covers all four clock pairs.

The values below are rounded for reading. In
particular, the tiny residuals in the clean FFT cases are numerical leakage.
The main report stores the figure with the smallest margin, so RX-5 can
report a voltage ratio in one run and a compression error in another.

| ID | Good | Broken |
|---|---:|---:|
| CO-1 | USD 20.00 | USD 20.01 |
| CK-1 | 0 Hz | 1,000,001 Hz |
| RX-1 | −0.04813 dB | 2,000 Hz |
| RX-3 | <10⁻¹² | 0.0243902 |
| RX-4 | −112.3764 dBm | −77.5982 dBm |
| RX-5 | residue <10⁻¹⁴ | −6.0206 dB |
| RX-6 | 0.0016 V | 0.032 V |
| RX-7 | <10⁻¹² dB magnitude | −6.0206 dB |
| RX-8 | 0.01 | 0.1 |
| RX-9 | 500 Hz | 2,500 Hz |
| RX-10 | <10⁻¹² dB magnitude | −6.0206 dB |
| TX-1 | ≈0 dBm | −10 dBm |
| TX-2 | <10⁻¹² | 0.2 |
| TX-3 | <10⁻⁹ | 0.20000031 |
| TX-4 | 25 pF | 0.001011112 S |
| TX-5 | <10⁻¹² | 0.2 |
| TX-6 | ≈0 dBm | −10 dBm |
| TX-7 | <10⁻¹² | 0.2 |
| TX-8 | 0 mW | 0.001 mW |
| V5 | 52.5 mA | 131.25 mA |
| PR-1 | 1 V | 3.65 V |
| LK-1 | 0 bits | 48,294 bits |

The full spectrum and link exercises use the original terminal waveform
fixtures. The separate ngspice link comparison measured 0.316174 V TX peak,
999.99991 RX gain, 0.01999994 TX third ratio, 0.03657882 and 0.00914471
RX thirds and −112.54880 dBm noise at the finer step. The small spurious
reverse TX third, about 0.000011 of wanted, is an example of finite-grid
error. It fell from approximately 0.000041 at the larger step.

The additional ngspice circuit pair gave RX-1 −0.05526 dB and −6.52139 dB,
and RX-4 −112.28903 dBm and −77.28464 dBm. Both noise maxima were from
draw 13, band 60–85 kHz at 6.765 MHz. The original RX-1 comparison counted
only the factor of 0.5 on the broken side. The corrected comparison includes
the Q factor at 15 °C as well. The corrected driver ran both deliveries again from scratch. It verified the
two passes in 571.46 s and the two expected failures in 582.00 s.
