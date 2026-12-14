# HF SDR shield: requirements

A shield that turns the Due into a narrowband I/Q radio for HF, to test
modulation over a radio link. The Due converts and streams; the host does all
the DSP. It is designed twice, independently, as SDR-1 and SDR-2, to the same
requirements, by [design-workflow.md](design-workflow.md). Nothing is designed.

## The owner's decisions

| Item | Decision |
|---|---|
| Purpose | a radio link; I/Q in and out, to test modulation |
| Band | HF. Not VHF or UHF |
| Scope | receive and transmit, both. A design review takes this as given |
| Duplex | half duplex only: a board receives or transmits at any one time, and a loopback is from one board to another |
| Signal | analog I/Q on two ADC inputs and the two DAC outputs, corrected on the host |
| RF filters | two fixed filters chosen by jumpers, 6.765 to 14.35 and 13.553 to 29.7 MHz, each for both directions and each blocking the AM broadcast band |
| Mixers | bought parts; no home-built mixer |
| Parts | each designer searches the JLC library itself, weighing price against stock |
| Board rules | the AFE's, for cost, part types, power, placement, silk screen and layout: the MC, PW and LR rows of [afe.md](afe.md) |
| Not to be done without the owner's word | layout, ordering parts, transmitting |

## Limits

| ID | Requirement |
|---|---|
| RX-1 | Carrier range 1 to 30 MHz, judged at 1, 13.56 and 30 MHz |
| RX-2 | The switch loses at most 2 dB against an ideal one with typical parts, and at most 6 dB at the datasheet's worst timing |
| RX-3 | Image rejection at least 40 dB after correction on the host, over 10 to 100 kHz from the LO |
| RX-4 | Noise floor at most -100 dBm in 25 kHz at the high gain |
| RX-5 | Two gains, near 30 and 60 dB, each usable to full scale without slewing |
| RX-6 | Nothing above 400 kHz reaches the ADC within 40 dB of full scale: it would fold onto the signal |
| RX-7 | The amplifiers recover from a transmit-level overload within 1 ms |
| RX-8 | The AM broadcast band, 0.53 to 1.705 MHz, at least 30 dB down |
| TX-1 | 0 dBm, within 2 dB, into 50 ohm |
| TX-2 | Carrier leakage at least 40 dB below the signal after the host's null |
| TX-3 | Harmonics at least 40 dB below the signal at the connector |
| TX-4 | At least 5 kOhm and at most 50 pF on each DAC pin *(check, SAM3X datasheet)* |
| TX-5 | The DAC's images at least 40 dB below the signal, for a signal 15 kHz from the LO |
| CK-1 | Every clock and control input inside its rated frequency at the top carrier |
| PR-1 | No pin of the Due leaves 0 to 3.3 V with the shield powered and the Due not, or the input overdriven |
| LK-1 | 16-QAM without bit errors through the simulated pair of shields, with two free-running clocks |

A 40 dB image allows 2% of gain error or 1.1 degrees of phase error. What
matters after correction is how far the circuit drifts from where the
correction was measured, not how large the error was.

## Open

| Item | What is missing |
|---|---|
| Transmit bandwidth | no limit says how far from the LO a transmitted signal may reach |
| RX-1 against the filters | RX-1 reaches 1 MHz; the two filters start at 6.765 MHz |
| RX-2 | it speaks of a switch, which assumes one kind of mixer |
| Cost | no target |
| Bench tests | not written for each limit, which the workflow asks for |
