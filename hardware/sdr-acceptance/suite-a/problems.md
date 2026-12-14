# Current readings and limitations

## Time and sampling

* timing.txt times one stand-in deck per kind at 13.56 MHz. The model
  uses 120 screens, one nominal, one joint vector on nine temperature
  and rail pairs, and two refinements charged double per carrier.
  That gives 134 equivalent transient cases per carrier. The 200
  extra draws apply only to RX-4 and TX-4. For example PR-1 powered
  ramps alone take 402 × two ports × two frequencies × four drive
  states × four orders = 25,728 equivalent runs, 11.81 projected hours.
* The 10, 10 and 5 ns steps give a 4/3 multiplier on the middle carrier
  for RF work. TX at ±10, 30 and 100 kHz and inactive spectra use 2 ns
  throughout to reach 200 MHz. Projections sum CPU seconds times counts,
  divide by 3600, reserve 5/134 serial (1/130 for TX-4), and divide the
  remainder by eight. This conservatively charges refinements serially
  although distinct repeats can overlap. 161.02 CPU hours become 25.38
  wall hours. Substituting elapsed seconds gives 39.16 hours. Both are
  estimates. Timing included two ADC exports since removed from TX.
  TX calibration budgets one finite difference Jacobian. More iterations,
  extra worst vectors, slow models, memory pressure, DSP, fallback,
  incomplete worker occupancy and cache eviction can change these totals.
* Cases run concurrently within one limit. Screens finish before combined
  vectors, then random draws. Shared scalar caches cover both windows of
  gains, full-scale distortion, blocker excursions, image fits, AM fits,
  TX lines, inactive power and current. Noise power is independent of
  referral gains. The short no-overload RX-7 reference starts directly
  on the wanted tone and is reused across blocker signs. Distinct
  limits still pick their own adverse vectors. Duplicate concurrent
  cache misses are possible. Long tests use an estimated incremental
  cost order. LK-1 is last because it cannot return a sampled verdict.
* Steady windows start at 1 ms and last 200 µs each, 1 ms for AM,
  inactive spectra and low TX offsets. Transients request reltol 0.002.
  Nominal and worst cases repeat at half step. A verdict change
  withholds completion. No claim of maximal step, optimal tolerance
  or complete convergence. Finite grids can miss peaks and aliases.

## Signal choices

* RX-10 batches the 19 equally spaced offsets separately by sign, since
  opposite offsets coincide at a real pin. RX-8 batches five AM tones.
  Series sine sources use quadratic phases and 1/√N per-tone scaling.
  FFT bins are coherent. RX-10 checks the three screen frequencies
  and the apparent worst against singles. RX-8 checks its apparent
  worst. Clipping or disagreement beyond 0.1% triggers singles.
  Near-limit points (0.05 dB or 0.0002 in AM ratio), references and
  midpoints use singles. These are numerical guards. Undetected
  intermodulation elsewhere remains possible. RX-10 fractional-cycle
  singles fit DC, cosine and sine. All level-sensitive, distortion,
  recovery, blocker and TX tests retain single stimuli.
* Neighbours are in range only. An endpoint repeats in the score vector
  for an absent neighbour. Midpoints follow the worst per sign across
  pins independently per window and step. RX-9 restarts seed 3 per filter.
  Drift signs reverse at 15 °C. The models README is repeated in full.
* RX-3 calibrates at +f with a conjugate real-filter response for −f.
  Singular calibration is not run. A fixed design-wide RX orientation
  check is missing. TX sense and common biases use +30 kHz. Local
  bounded Q fitting may reduce amplitude for headroom. Global optimum
  and the acceptability of this reduction remain open.
* V5 averages startup too. PR-1 uses both independent ramp orders and
  separate disconnected voltage and diode runs. Driven zero differs
  from disconnected. Off intervals during powered transitions and
  unusual control networks need review. Clamp current is a sliding
  100 µs sum on the linearized grid.
* LK-1 has its own 30 kHz screens. It lacks all-campaign worst-unit
  aggregation, validated third harmonic synthesis and refinement.
  It stays not run. Noise sources, header wiring, AREF, 3V3, pin
  impedances, clock ratings, stock and prices need external review.


## Evidence boundary

coverage.md separates circuit pass/fail screens from analytic proofs.
The broken TX spectrum fixture was stopped during its iterative solve.
LK-1 has only a clean decoder run. Neither a full transient sign-off
nor a 12-hour completion has been demonstrated.
