# What a verdict does not establish

No candidate design or hardware has been tested, and a full circuit run has
never finished: `run.py --estimate` projected 2,184 hours on two workers,
leaving out the powered transmit ramp (incomplete transient) and PR-1's
unpowered clamp probe (ngspice "time step too small"). Passing every check
cannot show the suite is complete for arbitrary nonlinear models.

## Numerical

| Area | Limit |
|---|---|
| Transients | the two-step, two-length spread test is empirical: it can miss a shared bias, slow oscillation, close unknown lines or behaviour absent from the deck. Unresolved is `not run` |
| Time step | chosen from carrier, declared sources and measured bandwidth; this bounds no arbitrary device equation. Nonlinear edges and oscillators need review |
| Recovery, current | fixed durations; current integration assumes straight lines between solver points |
| Spectra (TX) | cannot separate any number of unrelated close tones; the host null is a local solve, not a proven minimum |
| TX-4, RX-4 | the pole method covers linear R, L, C, independent and linear E and G sources; other dynamics can withhold a result |
| Resources | PR-1 and low-offset TX need much memory and scratch; lower `SDR_WORKERS`. The time estimate ignores memory pressure; some transmit jobs pass 1,800 s a case |

## Readings and manual checks

| Area | Limit |
|---|---|
| Sampling | individual screens, discrete ranges, RX-1's reading and the two link pairs are not ruled; they show neither all interactions nor a continuous range |
| Sweeps | ties can change which midpoints are added; V5 and powered PR-1 use every TX-6 offset and midpoint, the suite's own choice |
| PR-1 | only the carrier and 10 kHz above at +10 dBm; the ramp generator takes grounded sources ahead of passives; an imposed zero and a disconnected Due are separate runs; unusual drive decks need review |
| Review needed | header directions, clock list and ratings, synthesizer step, source impedance, 3V3 and AREF, stock, prices, fees, model parameters. `SDR_CLOCK_REVIEW` only records that review |
| Price mismatch | where an allowed discrepancy would cross 25 USD the suite waits; which quote rules is undecided |
| Models | the delivery is trusted: deterministic drive output, self-contained models. Redefined or unused `.param` values need inspection |
| LK-1 | a memoryless envelope model: each worst error is taken separately and may describe no real board; no dispersion, compression, jitter or multipath; one seed gives no error probability; never run with circuit transients for every prerequisite |
| Resume | one runner per destination, unchanged inputs and dependencies; a new selection replaces `results.json` |
