# What the suite establishes

These checks exercise simulation instruments and fixtures. They do not qualify
a shield. No physical board, physical-model campaign or pre-order run was
tested here. Historical timings and projections have not been reproduced.

## Spectra

TX-3 and TX-8 withhold a verdict when integer combinations of known source
frequencies can be closer than one record bin (5 kHz for 200 µs). This bound
ignores amplitudes and connectivity. Even separate ports, weak high-order
products or a completely silent trace can therefore cause a skip.
Coincident products are measured as one resultant phasor. Frequencies equal
to floating-point roundoff are treated as coincident.
The guard depends on the oscillator listing and, for TX-3, the LO and DAC
stimulus. It cannot exclude unlisted oscillators, subharmonics, modulation,
frequency drift, aliasing or products hidden below the residual threshold.
No automatic longer acquisition resolves a skipped cluster.

## Solvers

There is one solver setting and no second attempt. A transient that ngspice
abandons with "Timestep too small" gets no verdict, so on a design whose
switched mixer makes it abort, the figures that need it are `not run`.
Transients that complete are judged at the steps the interface fixes; the
trapezoidal method too can miss a narrow peak at them.

## Resonance bound

The bound that places TX-4 and RX-4 frequency knots reads only linear R, L, C,
V, I, E and G elements. Where the bench stores energy and holds anything else
(a behavioural source, switch, diode, BJT, MOSFET or XSPICE element), it cannot
bound the resonances and the figure is `not run`.

## Known gaps

Reviews found these. They are not fixed.

- CK-1 passes a `SIN` source whose frequency is 0 or left out as if it were
  static. In a transient ngspice gives a defaulted `SIN` a frequency of one
  cycle per run, so a clock can run unlisted or outside its rating.
- The resonance bound returns no knots, before it looks at the elements, for a
  deck with no energy storage beyond capacitors between stiff sources. It never
  checks for `hertz`: a behavioural source that depends on the frequency can
  peak between the knots of such a deck and pass TX-4.
- An abort is recognised by a line that starts with `doAnalyses:`. A progress
  fragment on the same line before it hides it; the export is then judged unless
  ngspice also says `aborted` or `error:`.

## Coverage and timing

Routine steady transients use nominal parts, temperature and supply.
Far-from-limit readings do not establish agreement at half step or in later
windows. Random draws for RX-4 and TX-4 do not establish manufacturing yield.
The short RX-7 and PR-1 schedules do not replace the longer pre-order checks.
LK-1 uses measured nominal coefficients and a finite payload and clock grid.
It cannot establish worst-case error rate or cover channel and board variation.
Synthetic traces, ideal mixers and injected failures check particular paths.
They do not validate device models, oscillator stability or simulator accuracy.
Clock review tokens in proofs cover disposable fixtures only. Circuit and
datasheet review, stock, prices and the converter assumptions remain external.
Proof times include concurrent load. They are neither isolated benchmarks nor
estimates of a complete circuit run. Skipped measurements are not passes.
The quick proof uses calculated RC responses and synthetic time traces for
some paths. Mixer calibration integrates ideal DAC ramps for optimizer trials
and checks the resulting settings in ngspice. This does not time a full
ngspice optimization. The spur null proof covers the scheduled nominal pair.
Unscheduled late switch-mixer traces showed conflicting duplicate knots.
The full real RX-4 campaign has no confirmed timing or verdict here.

## Not yet done

SY-23's rule for radio limits is not implemented: RX-4's all-together and random
cases still count towards the verdict, which is stricter than the requirement.
`circuit_proof.py` passed RX-1 and did not finish RX-4 within 2780 s. A full run
on a real design has not been made; one test circuit took 33 minutes before the
last fixes and another projected over an hour.
