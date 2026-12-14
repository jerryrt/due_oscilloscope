# HF SDR shield: requirements

A shield that turns the Due into a narrowband I/Q radio for HF, to test
modulation over a radio link. The Due converts and streams; the host does all
the DSP. Designs are made by [design-workflow.md](design-workflow.md) and live in
[hardware/sdr-design](../hardware/sdr-design/README.md). Nothing is built.

## The owner's decisions

| Item | Decision |
|---|---|
| Purpose | a radio link; I/Q in and out, to test modulation |
| Band | HF. Not VHF or UHF |
| Scope | receive and transmit, both. A design review takes this as given |
| Duplex | half duplex only: a board receives or transmits at any one time, and a loopback is from one board to another |
| Signal | analog I/Q on two ADC inputs and the two DAC outputs, corrected on the host |
| RF filters | two fixed filters chosen by jumpers, 6.765 to 14.35 and 13.553 to 29.7 MHz, each for both directions and each blocking the AM broadcast band. A design may add a third, used at 6.765 MHz, if circuit changes alone cannot meet TX-3 there. It does not change the carrier ranges |
| Mixers | bought parts; no home-built mixer. The switch chip of [design A](../hardware/sdr-design/a/architecture.md), the SN74CBTLV3253, may serve as the mixer |
| Parts | each designer searches the JLC library itself, weighing price against stock |
| Board rules | these rows of [afe.md](afe.md), read for this shield: MC-1, MC-3 to MC-6, MC-9, MC-10, MC-12; PW-1, PW-2 where a rail is made, PW-4 to PW-6; LR-1, LR-2, LR-4, LR-9 to LR-11, LR-13, LR-14. SMA ports and filter jumpers replace the AFE's connector and option rows. |
| Mounting | the shield rests on the stacking headers. MC-1's standoff requirement does not apply. The shield has no mounting holes |
| Cost | at most 25 USD a board for the first batch of 5: assembled parts, fees, bare board, connectors and headers, before shipping, duty and tax |
| Clock | the Due at 90 MHz MCK, above the chip's 84 MHz rating |
| Connectors | one or two SMA antenna ports, each designer's choice |
| Antenna | an FM radio whip, for the bench and the same room only; no longer range is aimed at |
| Builder | a beginner: the board and its bring-up stay beginner friendly; the test code need not be beginner friendly |
| Approvals | the owner's decision comes when the design is ready for manufacturing: whether to send it to the board house, with the fit of a full-size printout checked then. Until then independent review replaces the owner's approvals of each design step, and the ranking in `docs/design-workflow.md` chooses between designs. Spending ceilings and safety rules stand, and no requirement or limit is changed. A question no written ruling settles is listed for that decision; one that stops the design becoming ready goes to the owner when it does |
| Self-calibration | wanted, not a limit. Built around the main parts a design already has; no DDS or other main chip is added. On receive, a test tone into the receive path, for example from a spare clock-chip output. On transmit, a detector on the output, for example of its envelope, read on a spare analog pin, for nulling carrier leakage and the unwanted sideband. That pin is protected as A0 and A1 are. Left out where it would break a limit, CO-1 included. With it fitted every limit still holds, TX-8 also while the tone is on |
| Test run time | runs of hours to months are not accepted. The tests both compute the steady state directly where that is sound and sample fewer offsets and settings: reasonably good coverage, for a hobby project. A result says what was sampled |
| On air | low power only |
| Not to be done without the owner's word | ordering boards or parts, transmitting |

## Limits

"In band" means 10 to 100 kHz either side of the LO. Where more than one filter covers a
carrier, the design states which one it uses there.

| ID | Requirement |
|---|---|
| RX-1 | Carrier range 6.765 to 29.7 MHz, judged at 6.765, 13.56 and 29.7 MHz |
| RX-3 | Image rejection at least 40 dB after correction on the host, for a tone 20 dB below full scale at 10, 30 and 100 kHz either side of the LO |
| RX-4 | Noise floor of the complex I/Q signal at most -100 dBm in any 25 kHz in band at the high gain, with the datasheet's worst-case part figures |
| RX-5 | Two gains, 30 and 60 dB, each within 3 dB at 10 kHz from the LO, usable to full scale without slewing: with a 100 kHz signal at full scale at the pin, gain is within 1 dB of the small-signal gain and everything else there but DC is at least 30 dB below the signal |
| RX-6 | A tone from 400 kHz to 5 MHz from the LO, at the level a 10 kHz tone needs to reach full scale, reaches the ADC at least 40 dB below full scale, at both gains |
| RX-7 | After a 0 dBm tone at 20 kHz from the LO has been on for 10 ms and stops, a tone 20 dB below full scale is within 1 dB of its settled level within 1 ms |
| RX-8 | The AM broadcast band, 0.53 to 1.705 MHz, at least 30 dB below the carrier's level at the filter's output, with each filter |
| RX-9 | The LO can be set anywhere in the carrier range in steps of 1 kHz or finer |
| RX-10 | Before correction, the level in band is within 3 dB of the level at 10 kHz |
| TX-1 | 0 dBm, within 3 dB, into 50 ohm |
| TX-2 | With a tone 30 kHz from the LO, the line at the LO at least 40 dB below the signal after the host's null |
| TX-3 | Every harmonic of the carrier up to 200 MHz, with its sidebands, at least 40 dB below the signal at the connector |
| TX-4 | At least 5 kOhm and at most 50 pF on each DAC pin *(check, SAM3X datasheet)* |
| TX-5 | The DAC's images up to 2 MHz at least 40 dB below the signal, for a signal anywhere within 100 kHz of the LO |
| TX-6 | For a signal anywhere within 100 kHz of the LO, TX-1 holds after the host's correction, and before it the level is within 3 dB of the level at 10 kHz |
| TX-7 | The unwanted sideband at least 40 dB below the signal after correction, in band |
| TX-8 | In reset, before firmware runs, idle and receiving, each antenna port carries at most -40 dBm in total from 10 kHz to 200 MHz |
| CO-1 | The cost in the decisions above: at most 25 USD a board at 5 boards |
| CK-1 | Every clock and control input on the shield inside its rated frequency at the top carrier. The select pins of the SN74CBTLV3253 in [design A](../hardware/sdr-design/a/architecture.md) have no rated frequency; their rating is worked out from the chip's switching times |
| PR-1 | A0, A1, DAC0 and DAC1 stay between -0.2 and 3.45 V with the shield or the Due powered or not, in any order, and an antenna port driven continuously at up to +10 dBm; with the Due unpowered, at most 100 uA flows into it in all |
| LK-1 | 16-QAM with no bit error in 100,000 pseudo-random bits from one shield to the other: 100,000 symbols a second, root raised cosine with roll-off 0.35, the two boards' clocks 30 ppm off in the same and in opposite directions, the attenuation that puts the peak at the ADC at half of full scale, at both gains and all three carriers |

A limit passes on a sample of the part combinations: each part alone at both
its extremes, and all at their worse ends together. RX-4 and TX-4, judged
by frequency-domain analysis alone, are also tried on 200 fixed random
combinations. The result says it was sampled, and which way.

Every limit holds from 15 to 35 degrees C ambient, with parts at their
datasheet and tolerance extremes. A correction measured on a unit at 25 degrees
C holds across that range.

At 6.765 MHz the second harmonic lies inside the LOW filter's passband. TX-3 is
to be met there by the circuit, or with the help of the third filter.

A 40 dB image allows 2% of gain error or 1.1 degrees of phase error. What
matters after correction is how far the circuit drifts from where the
correction was measured, not how large the error was.

## Open for the owner

The tests use these readings; they are listed for the owner's decision:

- parts are screened one at a time at 25 °C (35 °C for drift) and 5.0 V only;
  the combined worst case runs at every temperature and supply;
- RX-1 passes where gain and tuning hold at the three carriers;
- LK-1 runs between nominal units and between two units made of the largest
  errors found, not on every combination of parts;
- ranges of offsets, broadcast frequencies and carriers are judged at the
  points the [interface](sdr-interface.md) lists, not continuously.

Faults found and not yet settled:

- the self-calibration detector pin is to be protected like A0 and A1, but
  PR-1 and the interface's edges do not name it, so no test covers it;
- the Due's DAC cannot make RX-8's upper test tones, and the other shield's
  filters block them, so the bench table's RX-8 row has no signal source;
- full scale, 1.65 V ± 1.6 V, passes the 3.2 V a reference may be and the
  3.15 V at which a figure is rejected as clipped.

## Bench tests

Outline only; the test writers detail them. Equipment on hand: two Dues and the
DS or DHO oscilloscope.

| Limits | Measured with | Extra equipment *(check prices)* |
|---|---|---|
| TX-1, TX-2, TX-3, TX-5, TX-6, TX-7, TX-8 | a separate receiver on the antenna port through attenuators | an RTL-SDR with HF input, about 40 USD; fixed attenuators and SMA cables, about 15 USD |
| RX-1, RX-3, RX-5, RX-6, RX-9, RX-10 | the other shield transmits, with its own errors measured first as above | as above |
| RX-6 tones the other shield cannot produce | design check only; not measured on the bench | none |
| RX-4 | receive with the port terminated | 50 ohm terminator, about 3 USD |
| RX-7, RX-8, PR-1 to 0 dBm | the other shield or the Due's DAC, oscilloscope on the pins | none |
| PR-1 above 0 dBm, TX-4, CK-1 | design check only; not measured on the bench | none |
| LK-1 | the two shields, cabled | as above |
