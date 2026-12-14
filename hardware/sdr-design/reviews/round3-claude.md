# Step 5 review, round 3 (final)

## Proposal A (switch-chip mixer, three filters): go on to circuit design, with named changes

1. **TX-1 missed at 29.7 MHz. Not blocking.** Re-read from `level.txt`: at 29.7 MHz alone the spread is -4.09 to +0.87 dBm, 4.96 dB wide where 4 is allowed. 6.765 and 13.56 MHz fit (2.9 dB each). The 0 dBm level comes from the requirements table, under the owner's "low power only" decision. The ±2 dB window is a margin, not a need: LK-1 sets its own attenuation. The interface fixes one drive amplitude, so the host cannot trim the level per unit. Per-band gain alone cannot fix it. *Fix:* use select logic and a switch with tighter guaranteed enable and disable times, or let the filter jumper also pick a TX gain resistor and re-centre each band. Re-run `level.py`. *Verified (re-read and re-derived).*
2. **CK-1 at risk. Not blocking yet.** The CBTLV3253 select pins have no rated frequency, and they toggle at 29.7 MHz. The 74LVC74 runs on a 118.8 MHz clock, and its 8.2 ns path leaves 0.22 ns of an 8.42 ns period. *Fix:* look at Si5351 quadrature outputs (its phase registers) for 29.7 MHz only, or a faster divider family. *Read only.*
3. **The TX-3 claim holds, and it is fair to the datasheets.** I reproduced the BASE H2 corner exactly (-65.6 dBc). Then I stressed it beyond A's model: each switch's on-resistance mismatched between 5 and 15 ohm, 20 pF on the common node, and 5.5 % tolerance with drift. Results: 6.765/BASE -64.8, 13.56/LOW -51.1, 29.7/HIGH -55.2 dBc. 1 to 2 pF of stray per filter node moves rejection under 0.6 dB. The worst margin is 10 dB, at LOW's 3rd harmonic. Not modelled: coil coupling, board pickup, charge injection. *Verified (ngspice re-run).*
4. **TX-3 is open between the judged carriers** (about 7.3 to 10 MHz, through LOW, with a worst-case chip). *Read only.*
5. **TX-8 receiving at risk**. *Read only.*
6. **Cost 17.4 checked.** The line items add up. Exposure: there are only 53 of the 75 inductors in stock, and a second source adds about +0.61. The 1×40 "long-pin" strips must be *female* stacking strips to meet MC-1. With the 4.79 header set the total is 19.4, so the margin is thin. *Verified (arithmetic); prices not re-quoted.*
7. Self-calibration is sound: the tone sits 16 dB under TX-8 and the detector resolves a 40 dB fault (sim, read). The PR-1 approach is acceptable (read).

## Proposal B (MC1496 mixers, 12 V boost): stop

1. **CO-1 missed: $29.19 against $20. BLOCKING.** Reproduced with `cost.py`: 29.1877. Without the LCSC estimates: 25.34. The $20 traces to the owner's Cost decision, and spending ceilings stand. It is a need. Causes are structural: 38 coils, 13 extended types, 1,255 joints, four mixers, a boost. *Fix:* it needs a new architecture. Trimming parts will not close a 46 % overrun. *Verified.*
2. **No self-calibration.** Wanted; not mentioned. *Read.*
3. Worth keeping: a rigorous, conditional TX-3 bound (about -43 dBc), TX-1 met, a PR-1 ramp screen. Risks: the MC1496 has only typical figures, and the 1.2 MHz boost has harmonics inside RX-6's range. *Read.*

## Questions only the owner can answer

1. **Does a bought switch chip used as a commutating mixer count as a "bought part" rather than a "home-built mixer"?** *Recommend yes.* **Changes the outcome** for A.
2. **CK-1: may a select-pin rating derived from switching times (about 91 MHz) stand in for a datasheet rating?** *Recommend yes,* marked derived and confirmed on the bench, but only if A first tries finding 2's fix. **Changes the outcome.**
3. **TX-1: if A still misses by about 0.5 dB at 29.7 MHz in the combined worst case, does the design go to the board house anyway, with TX-1 shown as not passed?** *Recommend yes:* it is a margin. **Changes the outcome.**
4. **Is it acceptable that TX-3 is guaranteed only at the three judged carriers, not between about 7.3 and 10 MHz?** *Recommend accept and measure.* **Confirmation only.**
5. **Do you accept the test readings listed under "Open for the owner"?** *Recommend yes.* **Confirmation only.**
