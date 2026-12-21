# HF SDR shield: requirements

A shield that turns the Due into a narrowband I/Q radio for HF, to test
modulation over a radio link. Nothing is built.

Each row states the rule in force. Why, who and when are in
[sdr-decisions.md](sdr-decisions.md), which a designer need not read. How a test
reads a limit is in the [interface](sdr-interface.md). Designs are made by
[design-workflow.md](design-workflow.md) and live in
[hardware/sdr-design](../hardware/sdr-design/README.md).

Not yet ruled on, and read one way by the tests until it is: RX-1 (SD-18), RX-4
(SD-24, SD-25), TX-1 (SD-26), SY-9's PW-1 (SD-27),
ranges of points (SD-20). Known faults: SY-16 and PR-1 (SD-21), RX-8 (SD-22),
RX-5 and RX-6 (SD-23).

## The radio

| ID | Requirement | Source | Status |
|---|---|---|---|
| SY-1 | A radio link: I/Q in and out on the Due, to test modulation. The Due converts and streams; the host does all the DSP | SD-1 | live |
| SY-2 | HF, not VHF or UHF. Receive and transmit, both; a design review takes this as given | SD-1 | live |
| SY-3 | Half duplex only: a board receives or transmits at any one time, and a loopback is from one board to another | SD-1 | live |
| SY-4 | Analog I/Q on two ADC inputs and the two DAC outputs, corrected on the host | SD-1 | live |
| SY-5 | Two fixed filters chosen by jumpers, 6.765 to 14.35 and 13.553 to 29.7 MHz, each for both directions and each blocking the AM broadcast band | SD-1 | live |
| SY-6 | A design may add a third filter, used from 6.765 to 6.795 MHz, if circuit changes alone cannot meet TX-3 there. It does not change the carrier ranges | SD-12 | live |
| SY-7 | Mixers are bought parts; no home-built mixer. The switch chip of [design A](../hardware/sdr-design/a/architecture.md), the SN74CBTLV3253, may serve as the mixer | SD-1, SD-15 | live |
| SY-9 | The board rules are these rows of [afe.md](afe.md), read for this shield: MC-1, MC-3 to MC-6, MC-9, MC-10, MC-12; PW-1, PW-2 where a rail is made, PW-4 to PW-6; LR-1, LR-2, LR-4, LR-9 to LR-11, LR-13, LR-14. SMA ports and filter jumpers replace the AFE's connector and option rows. The Due's 6-pin SPI header is left unconnected and is not passed through | SD-1, SD-5, SD-37 | live |
| SY-10 | The shield rests on the stacking headers. MC-1's standoff requirement does not apply. The shield has no mounting holes | SD-8 | live |
| SY-11 | The Due runs at 90 MHz MCK, above the chip's 84 MHz rating | SD-5 | live |
| SY-12 | One or two SMA antenna ports, each designer's choice | SD-5, SD-6 | live |
| SY-13 | The antenna is an FM radio whip, for the bench and the same room only; no longer range is aimed at | SD-6 | live |
| SY-14 | The builder is a beginner: the board and its bring-up stay beginner friendly. The test code need not be | SD-6, SD-7 | live |
| SY-18 | On air: low power only | SD-6 | live |

## The work

| ID | Requirement | Source | Status |
|---|---|---|---|
| SY-8 | Each designer searches the JLC library itself, weighing price against stock | SD-1 | live |
| SY-15 | Self-calibration is wanted, not a limit, built around the main parts a design already has; no DDS or other main chip is added. Receive: a test tone into the receive path, for example from a spare clock-chip output. Transmit: a detector on the output, for example of its envelope, read on a spare analog pin, to null carrier leakage and the unwanted sideband | SD-13 | live |
| SY-16 | The detector pin is protected as A0 and A1 are. Self-calibration is left out where it would break a limit, CO-1 included. With it fitted every limit still holds, TX-8 also while the tone is on | SD-13 | live |
| SY-17 | Test runs of hours to months are not accepted. The tests compute the steady state directly where that is sound, and sample fewer offsets and settings: reasonably good coverage, for a hobby project. A result says what was sampled | SD-14 | live |
| SY-19 | No ordering of boards or parts, and no transmitting, without the owner's word | SD-1, SD-11 | live |
| SY-20 | When a design is ready for manufacturing, the owner decides whether to send it to the board house; the fit of a full-size printout is checked then | SD-11 | live |
| SY-21 | Until then independent review replaces the owner's approvals of each step, and the ranking in `docs/design-workflow.md` chooses between designs. Spending ceilings and safety rules stand, and no requirement or limit is changed | SD-11 | live |
| SY-22 | A question no written ruling settles is listed for the owner's decision at manufacturing; one that stops a design becoming ready goes to the owner when it does | SD-11 | live |

## Limits

"In band" means 10 to 100 kHz either side of the LO. Where more than one filter
covers a carrier, the design states which one it uses there.

| ID | Requirement | Source | Status |
|---|---|---|---|
| RX-1 | Carrier range 6.765 to 29.7 MHz, judged at 6.765, 13.56 and 29.7 MHz | SD-3 | live |
| RX-3 | Image rejection at least 40 dB after correction on the host, for a tone 20 dB below full scale at 10, 30 and 100 kHz either side of the LO | SD-5 | live |
| RX-4 | Noise floor of the complex I/Q signal at most -100 dBm in any 25 kHz in band at the high gain, with the datasheet's worst-case part figures | SD-3, SD-5 | live |
| RX-5 | Two gains, 30 and 60 dB, each within 3 dB at 10 kHz from the LO, usable to full scale without slewing: with a 100 kHz signal at full scale at the pin, gain is within 1 dB of the small-signal gain and everything else there but DC is at least 30 dB below the signal. Receive gain is judged after a one-time calibration of each board, stored and applied by the Due or the host | SD-5, SD-6, SD-36 | live |
| RX-6 | A tone from 400 kHz to 5 MHz from the LO, at the level a 10 kHz tone needs to reach full scale, reaches the ADC at least 40 dB below full scale, at both gains | SD-5 | live |
| RX-7 | After a 0 dBm tone at 20 kHz from the LO has been on for 10 ms and stops, a tone 20 dB below full scale is within 1 dB of its settled level within 1 ms | SD-5 | live |
| RX-8 | The AM broadcast band, 0.53 to 1.705 MHz, at least 30 dB below the carrier's level at the filter's output, with each filter | SD-5 | live |
| RX-9 | The LO can be set anywhere in the carrier range in steps of 1 kHz or finer. The clock's frequency error is judged after a trim of each board against a receiver, stored and applied by the Due or the host; drift with temperature or age is corrected by repeating the trim | SD-5, SD-38 | live |
| RX-10 | Before correction, the level in band is within 3 dB of the level at 10 kHz | SD-5 | live |
| TX-9 | Transmit carriers lie in the ISM bands 6.765 to 6.795, 13.553 to 13.567 and 26.957 to 27.283 MHz. TX-1 to TX-7 and LK-1 hold there and are judged at 6.78, 13.56 and 27.12 MHz. Receive, and TX-8 while receiving, keep RX-1's range. It limits the carrier, not the width of the signal (SD-30) | SD-28 | live |
| TX-1 | 0 dBm, within 3 dB, into 50 ohm | SD-15 | live |
| TX-2 | With a tone 30 kHz from the LO, the line at the LO at least 40 dB below the signal after the host's null | SD-5 | live |
| TX-3 | Every harmonic of the carrier up to 200 MHz, with its sidebands, at least 40 dB below the signal at the connector | SD-5 | live |
| TX-4 | At least 5 kOhm and at most 50 pF on each DAC pin *(check, SAM3X datasheet)* | SD-2 | live |
| TX-5 | The DAC's images up to 2 MHz at least 40 dB below the signal, for a signal anywhere within 100 kHz of the LO | SD-3, SD-5 | live |
| TX-6 | For a signal anywhere within 100 kHz of the LO, TX-1 holds after the host's correction, and before it the level is within 3 dB of the level at 10 kHz | SD-4, SD-5 | live |
| TX-7 | The unwanted sideband at least 40 dB below the signal after correction, in band | SD-5 | live |
| TX-8 | In reset, before firmware runs, idle and receiving, each antenna port carries at most -40 dBm in total from 10 kHz to 200 MHz | SD-5 | live |
| CO-1 | At most 30 USD a board for the first batch of 5: assembled parts, fees, bare board, connectors and headers, before shipping, duty and tax | SD-34 | live |
| CK-1 | Every clock and control input on the shield inside its rated frequency at the top carrier. The select pins of the SN74CBTLV3253 in [design A](../hardware/sdr-design/a/architecture.md) have no rated frequency; their rating is worked out from the chip's switching times | SD-5, SD-15 | live |
| PR-1 | A0, A1, DAC0 and DAC1 stay between -0.2 and 3.45 V with the shield or the Due powered or not, in any order, and an antenna port driven continuously at up to +10 dBm; with the Due unpowered, at most 100 uA flows into it in all | SD-5 | live |
| LK-1 | 16-QAM with no bit error in 100,000 pseudo-random bits from one shield to the other: 100,000 symbols a second, root raised cosine with roll-off 0.35, the two boards' clocks 30 ppm off in the same and in opposite directions, the attenuation that puts the peak at the ADC at half of full scale, at both gains and TX-9's three carriers | SD-5, SD-28 | live |

## When a limit passes

| ID | Requirement | Source | Status |
|---|---|---|---|
| SY-23 | A radio limit, meaning RX-1 to RX-10, TX-1 to TX-3, TX-5 to TX-8 and LK-1, passes with every part typical and with any one part alone at its extremes, all of that part's values included. RX-4 keeps its datasheet worst-case noise figures. All parts at their worst together is reported as a warning, not a failure. PR-1, SY-16, TX-4, CK-1, CO-1 and the board rules of SY-9 still hold at the worst combination of values. A verdict comes from the sample the [interface](sdr-interface.md) lists, and says it was sampled. Before any order of boards, the design passes the longer check the interface lists, run once on the final design | SD-29, SD-32 | live |
| SY-24 | Every limit holds from 15 to 35 degrees C ambient, with parts taken as SY-23 says; the protection limits, PR-1 and SY-16, are judged at room temperature, 25 degrees C. A correction measured on a unit at 25 degrees C holds across that range | SD-5, SD-32, SD-33 | live |
| SY-25 | The first 5 boards are prototypes: their radio limits are measured on the bench as far as its equipment reaches, and what is not measured is listed | SD-32 | live |

Two notes for a designer. At 6.765 MHz the second harmonic lies inside the LOW
filter's passband; TX-3 is to be met there by the circuit, or with the help of
the third filter. A 40 dB image allows 2% of gain error or 1.1 degrees of phase error: what matters
after correction is how far the circuit drifts from where the correction was
measured, not how large the error was.

## Bench tests

Outline only; the test writers detail them. Equipment on hand: two Dues and the
DS or DHO oscilloscope.

| Limits | Measured with | Extra equipment *(check prices)* |
|---|---|---|
| TX-1, TX-2, TX-3, TX-5, TX-6, TX-7, TX-8 | a separate receiver on the antenna port through attenuators | an RTL-SDR with HF input, about 40 USD; fixed attenuators and SMA cables, about 15 USD |
| RX-1, RX-3, RX-5, RX-6, RX-9, RX-10 | the other shield transmits, with its own errors measured first as above | as above |
| RX-6 tones the other shield cannot produce, and receive outside TX-9's bands | design check only; not measured on the bench unless another source is found | none |
| RX-4 | receive with the port terminated | 50 ohm terminator, about 3 USD |
| RX-7, RX-8, PR-1 to 0 dBm | the other shield or the Due's DAC, oscilloscope on the pins; RX-8's upper tones have no source yet | none |
| PR-1 above 0 dBm, TX-4, CK-1 | design check only; not measured on the bench | none |
| LK-1 | the two shields, cabled | as above |
