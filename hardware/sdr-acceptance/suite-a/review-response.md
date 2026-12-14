# Response to the second review

Each entry identifies a finding and its disposition. The circuit checks are in
[review_proof.py](./review_proof.py) and use the retained
[Codex fixtures](fixtures/). Opus supplied only its report, so its stated
controls are reconstructed. “Fixed” describes the instrument or verdict path.
The original replay reproduced the reported counterexamples, including both full TX-8 verdicts. Revised TX-8 circuit results below are idle-port measurements. See [proofs](./proofs.md) for the separate full sampling tests.

## Codex

- PR-1 indirect control — fixed. Ramp all grounded Due sources before passive distribution, monitor source and rail errors and decline unsupported decks. The series fixture reaches 4 V on A1 at both steps.
- PR-1 fast pin — fixed. Expanded source timing limits the solver step before refinement. The 400 MHz probe reaches −0.272727 V, matching (1.65 − 1.95) × 10/11.
- TX-8 in-band line — fixed. Fit explicit edge lines before integrating the residual. The 10.5 kHz circuit gives 0.000104329 mW, above 0.0001 mW.
- TX-8 out-of-band line — fixed. The 9.5 kHz line contributes effectively zero. The 10 and 11 kHz controls retain their full powers. A separate 173 Hz interior pair now gives 0.00032 mW in total.
- TX-4 between-grid load — fixed. Refine around poles of the expanded circuit and compare nested grids. At resonance 100 kΩ in parallel with 1 kΩ gives 990.10 Ω. The sweep also finds about 792 pF nearby and fails the full limit.
- TX-2, TX-5 and TX-7 neighbouring lines — fixed. The common calibration and scoring fit resolves all three 4 mV lines beside 8 mV neighbours at 0.012649 of wanted.
- TX-1 and TX-6 apparent power — fixed. The level fixture gives 0.220 V peak or −3.152 dBm. The common estimator separates coherent bins and jointly fits nearby declared noncoherent frequencies.
- V5 missing null — fixed. Rank the corrected operating drives. The bias fixture rises from 90.00 to 113.99 mA after correction.
- PR-1 missing null — fixed. Powered sequences use the same bounded correction, including both biases and signed Q phase.
- TX-3 high harmonic — fixed. The bandwidth-limited step and local cubic RF interpolation recover 0.01065 and 0.01067 at 189.42 MHz, consistent with 0.0035/0.328.
- RX-4 missed alias — fixed. Include natural modes even when invisible at the RF input. Nested alias quadrature gives −96.8054 dBm in the first band at both transient steps. Draws also check propagated gain uncertainty.
- RX-1, RX-5 and RX-10 autonomous gain — fixed. Subtract the complex silent response before measuring gain. Both signs and pins give 26.441 dB.
- RX-6 understated blocker — fixed. The corrected reference gain is 19.764 V/V. The +400 kHz Q excursion exceeds 16.8 mV.
- RX-3 sampled alias — fixed. Force and check native ADC instants. The aperture fixture yields 0.0108192, equal to 0.0035/0.3235. Its independent sources cannot establish receive gain.
- RX-5 lost residue — fixed. Integrate time-weighted AC residual energy on native points. The 200 MHz fixture gives 0.050000 at both resolutions.
- RX-7 recovery boundary — fixed. Slide two-cycle fits by one grid sample, retaining the worst start per pin and direction. The dropout gives −1.42269 and −1.42300 dB.
- RX-8 false rejection — fixed. Resolve the carrier and check the change against the ratio margin. The HIGH fixture gives −30.0345 and −30.0386 dB against −30.040 dB analytically. Doubling the fine record gives −30.0386 dB again.
- LK-1 execution order — fixed. Build or replay completed dependencies, including RX-4 draws and other campaigns’ extra corners. Standalone and preloaded synthetic campaigns have identical records and 49,469 worst errors.
- TX calibration at 0.9 V — fixed. Differentiate along feasible directions and project the trial steps into headroom. The 0.9 V fixture reaches Q scale 0.95238. Transferring it to a finer simulation gives −0.0853 dBm and image ratio 5.27 × 10⁻⁷. Independent fine optimization timed out and remains open.
- CK-1 contradicted clock — fixed. Compare direct pulse and sine rates with the declarations and ratings. The 500 ns period gives 2 MHz and fails. The stand-in clock now reports `not run` without circuit and rating review. Its interface, CO-1 and RX-9 still pass.
- RX-9 contradicted tuning — fixed. Check both gains on each seeded group. The high-gain request at 6.766 MHz now fails with a 3 kHz error.
- CO-1 arithmetic — fixed for the review ambiguity. USD 20 passes and USD 20.01 fails. A USD 19.91 quote with USD 20.01 itemized waits for reconciliation.
- Carrier and offset samples — still open for the owner. The suite uses the specified discrete points and neighbouring midpoints.
- Individual screening grid — still open for the owner. Value and drift screens retain their specified temperatures at 5 V.
- LK-1 pair selection — still open for the owner. Nominal and combined adverse models retain source attribution.
- Controlling quote when the allowed difference crosses USD 20 — still open for the owner. Neither total is silently preferred.
- RX-1 interpretation — still open for the owner. The three-carrier gain and tuning reading remains in force.

## Opus

- 1. Complete seeded behavioural run — still open. No complete clean and seeded behavioural pair has finished. Grouped analytic proofs and circuit regressions cover narrower cases. The standalone receiver polynomial check passed. The combined RF and envelope validation rerun timed out.
- 2. DAC image inside TX-3 — rejected as a defect. At 6.765 MHz the +4.9 MHz image is 1.865 MHz below twice the LO, inside the specified ±2 MHz interval. The reconstructed mixer gives −38.14 dBc in both the line fit and harmonic search.
- 3. Alleged 10 ns TX sampling — rejected. The old TX step was 2 ns with 250 MHz Nyquist. That did not establish amplitude accuracy, as the separate 189.42 MHz regression shows.
- 4. Noise source fidelity — still open for manual review. Signed gain agreement cannot validate the noise sources or datasheet values.
- 5. Other protection RF levels and frequencies — rejected as a missing required simulation. The interface specifies +10 dBm at the carrier and 10 kHz above. Other levels and frequencies remain untested.
- Partial freeze — still open for the owner. The earlier TX-4, RX-8, CK-1 and RX-9 passes were contradicted by other fixtures. No freeze is recommended.
