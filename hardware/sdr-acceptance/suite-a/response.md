# Run 4

1. Rejected as stated. Interface worst-case rules require not run for unfinished steps even on a failing screen. Completed sampled failures now propagate, incomplete violations get observed_failure.
2. Fixed — per-unit sampled calibration at 25 °C and independent drift checks.
3. Still open — shared sampler now drives every transient, completion and timing unverified.
4. Fixed — replace scoped assignments in both circuits, including CSV nominals.
5. Fixed — one measured TX sign per design, complex RX calibration independent of handedness.
6. Fixed for the measured local null — bounded iterative TX correction at 25 °C, raw and corrected TX-6, both gains TX-7. Global optimum unproved.
7. Fixed — use 100 ohms for complex peak conversion.
8. Still open — both corrections applied, LK-1 stays not run pending model validation.
9. Fixed — four ramp order combinations with clock and DAC scaling in full PR-1, separate off-state clamps.
10. Fixed — full transient campaigns repeat each case with half step, disagreement stops the verdict.
11. Rejected blanket coverage. Static lines and outputs need no clock rating. Unlisted nets now withhold pass pending review.
12. Rejected declared-only RX-8. The interface explicitly asks for each jumper. Only an undeclared-jumper violation gives not run.
13. Rejected conjugating the wanted coefficient. A single complex Q multiplier must act on both frequencies. For identical channels that proposal invents a wanted response of 2 when the image is nulled.
14. Fixed — LO-relative periodic Hann fits, padded and interpolated harmonic peaks.

## Findings about acceptance/ in cross-review.md

- PR-1 sequencing — fixed for RX-low control sources, including independent ramp orders and separate steady clamp measurements.
- V5 and transient rails — fixed by running both supply endpoints, verified with 51 Ω.
- CK-1 completeness — still open for internal clocks and static controls, unlisted header nets prevent a pass.
- Adverse corners — fixed independent signed bounds for gain, flatness and voltage, with undrifted calibration and both supply rails.
- Noise jumper — fixed by passing the formal when present and supporting global-only decks.
- RX-3 degeneracy — fixed with determinant and wanted-response checks, singular calibration is not run.
- TX-3 off-grid spur — fixed the half-bin case with padded Blackman spectra and peak interpolation. Unresolved aliases remain open.
- RX-5 unequal pin drive — fixed with a separate full-scale level for each pin.
- RX-8 switching — fixed the switched-bypass case with 1 ms tone fits. Automatic detection remains heuristic.
- LO error — fixed using actual LO-relative fits and a fixed sign convention.
- TX calibration — fixed local iterative correction with bounded DAC peaks. A global minimum remains unproved.
- LK-1 normalization — fixed complex noise power. Distortion validation and independently varied boards remain open.
- RX-7 recovery — fixed measured drive, all polarity pairs and DC plus sinusoid fits.
- RX-10, TX-6 and TX-7 spacing — fixed the 60 kHz blind spot with 5 kHz steps. Narrower notches remain open.
- RX-1 reception — still open, no quantitative reception criterion beyond tuning.
- Reset — fixed direct drive and missing pull-up checks. Nonstandard equivalent circuits require review.
- Noise parameter coverage — fixed with matching declaration checks and scoped replacement in both decks.
- Convergence and speed — still open for full runtime. Repeat each transient on a finer grid, cache repeated cases and limit simulation time.
- TX-8 startup — fixed the 500 µs fixture, discard 1 ms and compare successive windows in full runs. Arbitrary settling remains open.
- TX-4 equality — fixed inclusive comparison at floating-point roundoff and tested the exact RC boundary.
- RX-4 model agreement — fixed both signs before choosing the smaller gain for input referral.
- End-to-end reporting — fixed with validate_run.py, which verifies a real sampled failure in JSON.
