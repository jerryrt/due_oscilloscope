# Step 5 review: SDR shield A and B

"Verified" = checked against a datasheet or price page today; "read" = taken from the proposal.

## Verdicts

- **A (switch-IC mixer, Si5351, 74LVC74): approve with changes. Carry forward.**
- **B (four MC1496, 12 V boost): reject as submitted.** Keep it as the fallback if the owner rules against A's mixer.

## Findings, worst first

1. **TX-3 at 6.765 MHz, both. BLOCKING until worst-case simulation passes.** 13.53 MHz is in the LOW passband, so suppression must come from balance. A needs its four switch slots matched to about 0.47 ns. The LVC74 and CBTLV specify 1 to 5.5 ns with no matching figure, and the test models datasheet edges and skew, so A can fail on paper. B's MC1496 has no guaranteed even-harmonic balance either. No filter can fix it: a 13.53 MHz notch also blocks 13.56. TX-3 is a **floor**, set so a low-power transmitter stays clean on air, and the note under the limits removed the filter as the remedy. (Verified: timing figures. Arithmetic mine.)
2. **A: mixer bias. BLOCKING, easy fix.** The CBTLV3253 is an NMOS pass switch: on-resistance is 7 Ω max at 0 V and 15 Ω max at 2.4 V (VCC 3 V), and the curve ends near 2.5 V. A swings 1.65 ±0.85 V, up to 2.5 V. On-resistance then follows the signal and distorts transmit (TX-1, TX-3 sidebands). Fix: bias near 0.9 V with peaks under about 1.8 V, or run the switch at 5 V. (Verified, TI SCDS039K table 5.5.)
3. **A: 29.7 MHz timing (RX-1, TX-1, CK-1). Not blocking, at risk.** Each state lasts 8.4 ns. ten (1 to 4 ns) and tdis (1 to 5.5 ns) allow several ns of overlap. RX-1 is a **need**, the owner's band edge. CK-1 is a **floor**, from the house rule of staying inside ratings. (Verified.)
4. **Receive full scale on a 3.3 V rail, both. Not blocking.** Full scale is 0.05 to 3.25 V at the pin. A's ME6211 (±2%) can give 3.23 V. B's AMS1117 drops out at PW-6's 4.50 V minimum (1.3 V max dropout). This risks RX-5, a **need** for LK-1. PW-6's 4.50 V is a **need** (USB voltage droop). Fix: power the last stage from V5 with a 1.65 V bias and series limiting for PR-1, and give B a low-dropout regulator. (Read; dropout verified in afe.md.)
5. **B: 1.2 MHz MT3608 boost. Not blocking alone.** Its harmonics land across HF: in RX-6's 0.4 to 5 MHz window, and on the antenna port, where TX-8 is a **floor** (silence when not transmitting). PW-2 requires a stated, justified switching frequency, and B gives neither. (Read.)
6. **B: cost. Not blocking for A.** B priced the Si5351A-B-GT at 3.04 USD with 116 in stock; C504891 is about 1.2 USD (stock not confirmable live today). B also bought Treedix headers at 4.79 USD a board, and left out most coils, the passives and several fees. Repriced, I estimate 19 to 21 USD against CO-1's 20 USD, a **need**. A's 15.8 USD holds on Economic assembly. JLC fees verified: 3.07 USD per extended part, 8.18 setup, 1.53 stencil. The 0.016 USD "pre-reflow" per-joint fee is for through-hole parts *(check in quote)*. A's 0.60 USD headers is low; about 1.5 is realistic.
7. **RX-8 margin, both.** A 3rd-order high-pass gives about 35 dB (ideal parts) against 30 dB, and 5% inductors eat that. Fix: an elliptic high-pass with a zero near 1 MHz. (Read.)
8. **A: RX-7 "met" is unshown.** The 300 Hz coupling still holds 15% of the overload shift at 1 ms. Simulate it.
9. **House rules (neither designer had afe.md).** The outline fits MC-1, and PW-1 holds in both. The SMA sits over the Due's 11 mm jack, the end MC-1 keeps clear: use an edge-mount SMA beyond it, or check on the printout. LR-9 (digital lines at the board edge) and MC-12 (part-type counts) are unshown. A's D22-D25 run beside its receive amplifiers. (Verified against afe.md.)
10. **Due pins.** Both match the interface: A1 = I, A0 = Q, DAC0 = I, DAC1 = Q. A's D20/D21 carry the Due's on-board pull-ups, so include them in PR-1's 100 µA check. B's D4 is two SAM pins (PA29 and PC26): leave the other one an input.

**Beginner build.** A is simple: headers, one SMA, two jumpers, one rail. B adds a boost converter, 10 transistors and four mixers to debug at bring-up.

**What A should take from B.** B's Si5351 phase-register quadrature (even divider, 25 Hz PLL steps), as a fallback if the flip-flop fails TX-3. The TMUX1574 for power-off isolation. A separate receive buffer to help TX-8.

## Owner questions

1. **Is a bought switch IC used as the mixer a "bought part" rather than a "home-built mixer"?** Recommend yes: nothing is wound or matched. **Changes the outcome**: no means B's path. It blocks readiness, so ask it when the design is otherwise ready.
2. **CK-1: does a select rating derived from the switching times (about 91 MHz) count?** Recommend yes, marked as derived. **Changes the outcome.**
3. **TX-3: does the datasheet skew apply independently to the outputs of one package?** Recommend modelling the published output-to-output skew, not independent extremes. **Changes the outcome** for both designs.
4. **One shared SMA, and 13.56 MHz on LOW?** Recommend yes. **Confirmation only.**
