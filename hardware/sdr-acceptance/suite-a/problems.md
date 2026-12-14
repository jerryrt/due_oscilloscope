# Remaining limits

## Freeze decision

Keep the suite open. The unmodified behavioural circuit campaign is
incomplete. Its saved state is described in [progress](progress.md).
The clean and seeded analytical runs used waveform substitutions. No
candidate shield or hardware evidence exists. The second review
demonstrated wrong decisions in
both directions in the first revision. The new circuit regressions isolate
instruments. Even agreement on all of them cannot establish completeness
for arbitrary nonlinear models.

## Seeded circuit run

The artificial mixer deliberately lacks filtering. In the timing stage
the powered TX ramp returned an incomplete or unordered transient. On
the unpowered clamp probe ngspice aborted with a time step too small
at diode dp1. Neither contributes to the projection, so even the
large estimate in [the log](evidence/behavioural.log) omits work. These
are unresolved diagnostics on the instrument. They are not PR-1 verdicts.
Do not infer passing protection, or a complete runtime, from this run.
The timing stage retries uncached omissions on restart. Use the full
run script with `--tb=no` after the initial projection to skip timing
while keeping all tests and the same journal.

## Numerical limits

* A transient result uses two solver densities crossed with two record lengths.
  The spread test is empirical. Agreement can miss shared bias, oscillation
  slower than both records, close unknown lines, transients outside the
  specified interval or dynamics absent from the deck. An unresolved result
  is `not run`. Timing limits and solver failures can also leave incomplete
  campaigns. Read the error and completed flags, including for quick runs.
* Initial steps account for carrier frequency, declared sine and pulse
  sources, simple expanded behavioural oscillators and measured bandwidth.
  PWL knots and ADC apertures are solver breakpoints. This does not infer a
  strict bandwidth from an arbitrary device equation. Nonlinear edges,
  autonomous oscillators and component models need independent review.
  The fixed-duration recovery and protection traces keep their specified
  endpoints while the steady gain or correction references can lengthen.
  Recovery scans every grid start. Current integration assumes linear
  interpolation between native solver points, including current reversals.
* TX uses coherent rectangular Fourier coefficients and joint fits near
  explicit off-grid neighbours. A padded Blackman search estimates the
  strongest line around each harmonic. Explicit edge frequencies can be
  separated before classification. The unknown residual in TX-8 uses a
  normalized windowed periodogram and an edge uncertainty check. Neither
  technique can identify an arbitrary number of unrelated, unresolved
  tones. The before/after modulation check keeps autonomous power from
  serving as the wanted signal. The host null is a local projected solve.
  There is no guarantee of a global minimum. The independent 0.255 ns
  calibration of the 0.9 V fixture passed both windows. Its split driver
  uses the known mixer sign checked against the raw sidebands. The combined
  legal and bias jobs exceeded the 1,800 second per-case limit here. See
  [progress](progress.md) for the split runs and their separate deadlines.
* TX-4 and RX-4 use expanded ngspice networks. The pole calculation supports
  linear R, L, C, independent sources and linear E and G sources. A purely
  algebraic bench can also have behavioural sources and capacitors between
  stiff nodes. Unsupported dynamics, singular systems or inadequately
  resolved modes can withhold a result. Pole conditioning and nested
  numerical refinement are checks, not a mathematical bound for every
  possible circuit. The AC boundary snaps four floating-point spacings.
  A reviewer still has to validate the noise sources and their strengths.
* Very fine transients, especially PR-1 and low-offset TX, can require
  substantial memory and scratch space. Reduce SDR_WORKERS for the
  available machine. Per-invocation timeouts are configurable. The old
  timing projection was made with different steps and fewer conditions.
  The revised proxy remains an estimate and does not model memory pressure.

## Interpretations and manual checks

* The owner has left individual screens, discrete ranges, the gain-plus-
  tuning reading of RX-1 and the two link pairs open. The interface samples
  cannot demonstrate all interactions or a continuous range. RX-9 restarts
  seed 3 for each filter and tries both receive gains. Sweeps add the
  adjacent in-range midpoints of the worst point. Ties can change which
  neighbouring points are selected. V5 and powered TX protection include
  both signs of all TX-6 grid points and possible midpoints, with correction.
  This extension of the operating stimuli is a suite interpretation.
* PR-1 tries each port at the carrier and 10 kHz above it at +10 dBm.
  Other frequencies, powers and slower faults remain outside that procedure.
  The Due ramp generator supports grounded voltage sources upstream of
  passive components. It checks the imposed voltages and rail envelopes.
  An imposed zero and a disconnected Due are different states with separate
  simulations. Unsupported drive decks require review.
* Header directions are relative to the Due. A reviewer must check the
  clock fan-out, source list, ratings and pages against the circuit and
  datasheets. The clock attestation is only a record of that review. Simple
  firmware source rates are cross-checked in code. The synthesizer step,
  source impedance, 3V3 and AREF, stock, prices, fees and model parameters
  still require independent review. If a permitted price discrepancy
  changes which side of USD 25 the board occupies, the suite waits for
  reconciliation. The owner has not chosen which quote takes precedence.
* A trusted delivery has deterministic drive output and self-contained
  models. The parameter override handles unambiguous .param assignments
  and continuations. Hidden redefinitions in includes, subcircuit overrides
  and declared but unused values need inspection.
* LK-1 is a memoryless complex envelope model. It ranks gain by absolute
  log deviation and chooses each image and third by magnitude with its own
  phase. The winners need not describe one realizable board. Attenuation is
  set before adding white noise. The 30 kHz correction also applies to the
  third. Broadband dispersion, general compression, jitter and multipath
  are outside the model. A seeded payload does not establish an error
  probability. Standalone execution rebuilds the same transient dependencies
  and high-gain RX-4 draws. Missing dependencies block acceptance.
  The full RF and envelope instrument validation passed in the third
  run. All clean analytical dependencies also fed the modem successfully.
  The seeded analytical run failed with 48,294 worst errors as recorded
  in proofs.md. LK-1 with circuit transients for every prerequisite
  remains open.
* Journal reuse assumes one runner per destination, immutable input and
  unchanged external dependencies. A partial case can repeat unfinished
  work. A new selection replaces results.json and retains the journal.
