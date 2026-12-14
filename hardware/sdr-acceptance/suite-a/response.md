# Disposition of the two December reviews

This replaces the earlier review notes. The current evidence is in
[proofs.md](proofs.md), with the scope of each test in [coverage.md](coverage.md).

| Finding | Suite A change or check |
|---|---|
| Incomplete campaigns | fullproof.py runs all IDs under ordinary pytest verdict handling with a two-parameter fixture for each outcome. It injects analytical waveforms for much of the transient work. circuit_proof.py runs RX-1 and RX-4 through the real decks. |
| Unfinished or majority-vote link | Gain error, mirror, the two third orders and noise have independent selections. Their sources and measured phase accompany each model. link_proof.py checks third-order behaviour against ngspice on tones and a changing envelope. Full mode includes earlier measured units and the high-gain noise maximum. |
| Lost cases and time limit | No campaign cutoff. Each ngspice invocation has its own timeout. resume_proof.py exercises interruption, replay and invalidation on a changed delivery. |
| CK-1 | Direction is relative to the Due. Inputs to the shield require a rating. Check the drive deck for contradictory declarations and leave indirect connections for review. |
| Reversed Q or changed drive amplitude | Nominal RX and TX signs are separate and fixed across gains, carriers and units. Use the undrifted unit at 25 °C and 5 V for host settings. Reject excessive DAC excursions. |
| Silent TX, raw and corrected TX-6 | Missing references or wanted lines withhold the ratio. TX-6 uses signed numeric frequencies and tracks both uncorrected relative level and corrected absolute power. |
| Half-step, continuation and supply bugs | Compare the nominal vector and each adverse vector against its own repeat. Merge continuation lines before scoped replacement. RX-5 and RX-6 share the actual corner rail. The broken full-scale input has an isolated low-supply fault. |
| PR-1 | Check ordered raw points including endpoint voltages. Integrate sliding 100 µs absolute current with sign crossings and interior extrema. The unpowered probe has 1 ms plateaus. |
| Strong RX-8, batched tones and short TX-8 | Use 100 µV peak open behind 50 Ω for RX-8. Use separate tones for RX-8 and RX-10. TX-8 sums two separate 1 ms windows and retains the larger power if the verdicts agree. |

The reviews do not establish hardware compliance. Bench preparation, external
checks and modelling assumptions remain in [problems.md](problems.md).
