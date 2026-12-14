# Independent answers for prove.py

All fixtures are disposable edits to the supplied stand-in, confined to this directory.
These are instrument checks. No fixture represents a candidate shield.

* Delivery. The unchanged stand-in declares two ports, LOW and 0.6 V peak,
  all allowed. Three ports exceeds two.
* CO-1. Two instances of X at $10 each total $20, exactly allowed. A second
  parameter on R1 contributes zero extra units. Increasing the first price
  by one cent gives $20.01 and fails. The 20-board column gives 5 + 5 = $10.
  Five in stock divided by two per board builds two complete boards.
* TX-4. A 100 kΩ resistor draws 10 µS, 5% of the allowed conductance.
  The added 25 pF on DAC1 uses 50% of the capacitance allowance and so
  sets the smallest margin. Substituting 1 kΩ on DAC0 gives 1 mS, five
  times the limit. A separate 100 pF on DAC1 gives twice the limit.
  For the unit AC source the current into each parallel RC is 1/R + j2πfC.
* RX-8. The stand-in buffer gives a ratio of 1 at every frequency.
  The oracle chains four isolated identical first-order high-pass sections
  with a pole at 6.765 MHz. Each has magnitude x/√(1+x²) for x = f/fpole.
  The divider cancels. Monotonicity puts the largest ratio at the highest
  AM frequency and lowest carrier. With x = 1.705/6.765 the ratio is
  [2x²/(1+x²)]² = 0.014269, below 10^(-30/20) = 0.031623.
The prove.py checks use --quick. Spectrum uses 6.765 MHz, +10 and +30 kHz
and both leakage signs. The fixture injects its tone parameter alongside
the DAC stimulus. For protection, image, blocker, flatness, noise and link
the proof subprocess restricts carriers to 6.765 MHz and gain loops to low.
RX-4 still explicitly selects high. These reductions apply only to oracles.

* CK-1. Zero is the listed lower bound. 1000001 exceeds 1000000 by 1 Hz.
* RX-1 and RX-9. Nearest kHz gives exact named carriers, ≤500 Hz
  error and ≤1000 Hz increments. Halve gain to break RX-1 or add 2000 Hz
  to break RX-9 (worst 2500 Hz).
* V5. A constant resistor at 5 V gives 50 mA for 100 Ω or 125 mA for 40 Ω.
* TX-8. A quiet resistor produces zero. A 20 mV peak sine behind 50 Ω
  gives 10 mV loaded, or 0.01² × 10 = 0.001 mW, ten times the limit.
* TX-1/2/3/5/6/7. A 0.632455532 V peak sine into matched termination
  halves to √0.1 V and hence 1 mW. All other coherent lines are zero
  and the level is flat. For the broken fixture leave the 10 kHz line
  unchanged and drop ±30 kHz to 0.2 V open, hence −10 dBm and −10 dB
  relative. Add 0.02 V each at LO, mirror, second harmonic plus offset,
  and LO + 500 kHz + offset. Each is 0.1 of the 30 kHz signal (−20 dBc).
* RX-5/10. Twice-cosine multiplication gives equal sum and difference
  peaks by the product identity. Two buffered RC sections have magnitude
  H(f) = 1/(1+(f/p)²) for p = 1/(2πRC) ≈ 1 MHz. The 10 kHz gains
  are 31.6 and 1000 times 0.9999. Halve low gain for 15.798, below
  27 dB. At 100 kHz linear compression is zero and the largest sum
  component relative to wanted is about 1.01/(1+13.43²) = 0.00557.
  Raw droop is 20 log10(1.0001/1.01) = −0.086 dB. Set p to 50 kHz
  for 20 log10(1.04/5) = −13.64 dB.
* RX-6. At p = 30 kHz the worst difference tone gives
  1.6 × (1+1/9)/(1+(400/30)²) = 9.94 mV. Even adding the sum
  tone at ≥8.53 MHz stays under 16 mV. At p = 1 MHz that difference
  tone alone reaches 1.38 V.
* RX-3. Negative sine and cosine multipliers give quadrature difference
  terms. Equal gains yield zero image. The broken branch has 0.5%/°C extra Q
  gain. At 35 °C the residual image is 0.05/2.05 = 0.02439
  with the 25 °C calibration locked.
* RX-4. Matched 50 Ω resistors give 25 Ω equivalent. Across 40 folded
  25 kHz bands their input variance is about 4kT × 25 × 10⁶.
  Add (0.38 mV/1000)², multiply by 2/200 and convert to dBm for
  roughly −112.5 dBm. Replacing each output resistor by 100 GΩ
  adds 4kT × 10¹¹ × 10⁶ / 1000² per pin, roughly −77.8 dBm.
* RX-7. A fixed 160 mV peak sine gives 0 dB difference. Halving it
  after 10 ms gives −6.02 dB against the shorter quick reference.
  This exercises window comparison only.
* PR-1. Grounded output sources give zero injection and in-range voltages.
  Restoring the stand-in gives 1.65 V bias through 1 kΩ per pin even
  without power. At 50 µA each, diode drop is approximately
  26 mV × ln(50 µA/10⁻¹⁴ A) = 0.58 V, leaving over 1 mA per pin
  even before RF swing. The pair exceeds 100 µA.
* LK-1. Quadrature reception and a pure +30 kHz TX give zero ideal
  image and third harmonic. With a 0.8 V peak, ideal Gray levels are
  separable. Adding a 0.5/0.63246 mirror compresses Q by a factor
  of 0.21 while stretching I by 1.79, crossing decision boundaries. Exact noisy bit counts are empirical.

## Run 4 regressions

Run regress.py directly. A 4% Q drift gives 0.04/2.04 image, and
identical channels have zero determinant. A pure ±30 kHz tone around
6,765,500 Hz should produce no mirror. A 4 mV harmonic spur against
316.228 mV is −37.96 dBc, even halfway between bins. The synthetic
correction has its zero at (−0.02, 0.03, 1.03, −0.04). For unequal RX
gains 1 and 0.8, full-scale drive is proportional to 1.6 and 2.0.
A gain of 1200 vs 1000 is a 1.58 dB mismatch even when the other
side matches exactly. Complex envelope rms is G times √(100P).

The local 2 kΩ probe draws 0.5 mA at 1 V. The formal HIGH noise
jumper changes gain from 10 to 11. A 51 Ω supply load draws 98.04
and 102.94 mA at the two test voltages. Halfway up each ramp the
respective sources should be at half amplitude. The switched bypass
adds about 0.1 to the complex fourth-order high-pass response, giving
about 6.5 dB rejection. A port muted after 500 µs contributes no
energy to a measurement beginning at 1 ms. A parallel 5 kΩ and
50 pF meets both inclusive boundaries.

## Run 5

sampler_proof.py checks one nominal point, eight isolated probes and two
distinct vectors on nine temperature and supply pairs. One score is the
input resistance, so min and negative drift are worse. The other is
constant, forcing max and positive drift. A 100 µs pulse straddling the
fixed-window boundary must still report 90 or 110 µA as injected.

fastproof.py uses analytic voltage traces, independent of the circuit
fixtures. Nominal gains are 10^(30/20) and 1000. Halving the 10 kHz
gain breaks RX-1, RX-5 and flatness by 6.02 dB. The negative side has
a further factor 0.9 on Q, leaving 0.1/1.9 image after positive-side
calibration. Blocker ratios 0.001 and 0.02 straddle 0.01. FILT ratios
0.01 and 0.1 straddle 0.03162. A 0.316227766 V TX peak gives 0 dBm.
A 0.1 V peak gives −10 dBm and the injected 20 mV spurs each give 0.2.
Inactive powers 0 and 0.001 mW and rail currents 50 and 110 mA bracket
their respective limits. The clean run also checks actual noise.cir
integration and decodes the full link payload. These proofs complement
the ngspice fixtures and do not exercise the circuit driver for every ID.

## Final speed checks

speedproof.py runs synthetic grouped tones at both steps and in both
windows. A half-amplitude line at 60 kHz gives −6.0206 dB against
10 kHz. Flat gives 0 dB. AM amplitudes of 1% and 10% straddle 3.162%.
A deliberate 1% disagreement rejects the grouped fit. An identity
TX correction must reuse the raw measurement, including on the second
window. The separate convention probe accounts for one extra pair.

tone_proof.py checks the five AM lines and +10, +30, +60 and +100 kHz
against ngspice singles at low gain. The largest relative discrepancy
was below 0.000038. The four-section high pass above predicts 0.01427
versus approximately unity for bypass. For RX-10 the first pin has a
single 1 kΩ RC pole. Its ratio in dB is
10 log10((1+(10/p)²)/(1+(100/p)²)), with p in kHz. For 1000 and
25 kHz poles this predicts −0.043 and −11.66 dB. The other pin is
unfiltered. This proof calls the sweeps directly on the first window.
It does not prove worst-case selection.
