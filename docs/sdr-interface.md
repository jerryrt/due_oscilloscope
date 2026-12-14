# HF SDR shield: interface

The fixed edges every design of [sdr-requirements.md](sdr-requirements.md)
shares, so that tests can be written before any design exists. It names no
circuit. [design-workflow.md](design-workflow.md) says who reads it.

## Electrical edges

| Name | Is | Figures a test uses |
|---|---|---|
| V5 | the Due's 5V pin, the only supply | 4.50 to 5.25 V; the shield draws at most 100 mA; the 3V3 and AREF pins are not loaded |
| GND | the Due's ground | |
| A1 | receive I, header pad `ADCL0.2`, converted first | full scale follows AREF, 3.2 to 3.3 V *(check)*; source impedance at the pin at most 5 kΩ |
| A0 | receive Q, header pad `ADCL0.1`, converted after A1 | the same |
| DAC0 | transmit I | 0.55 to 2.75 V; load as TX-4 |
| DAC1 | transmit Q | the same |
| RF_RX | receive port, SMA; a design with one antenna connector ties it to RF_TX | driven from 50 Ω |
| FILT | the node after the chosen filter, towards the mixer | for RX-8 |
| RF_TX | transmit port, SMA | loaded with 50 Ω |
| one shared port | | receive attaches only the source, transmit only the load |
| controls | any other header pins, listed by the design | 3.3 V logic; in reset and until firmware runs they are inputs with about 100 kΩ pull-ups |
| jumpers | the filter choice | a parameter of the circuit, `LOW` or `HIGH`, set by the drive file |

The board is a shield on the Due V03 that passes unused pins through.

## Sampled signals

| Item | Value | Basis |
|---|---|---|
| Receive rate | 500,000 samples/s on each of A1 and A0; A0 is sampled 0.95 µs after A1 | the ADC's two-channel ceiling is 523,255 |
| Transmit rate | 500,000 samples/s on each DAC, held between updates; DAC1 updates 1 µs after DAC0 | [awg.md](awg.md); run on two boards, one channel seen on a scope |
| DAC edge | about 6 V/µs | [awg.md](awg.md) |
| Noise the converter adds | taken as white, 1.5 codes rms (1.2 mV) over 0 to 250 kHz on each channel, independent between them | an allowance above the loopback figures of [link-capacity.md](link-capacity.md), not a measurement of the ADC alone |
| DAC output impedance, ADC input capacitance | not modelled | not established |
| DAC pins in reset and idle | reset: inputs with pull-ups, no output. Idle: the values the drive file states | |

## How a test reads the requirements

| About | Reading |
|---|---|
| Worst case | every part a figure depends on at its datasheet or tolerance extreme, each independently; where a datasheet gives only a typical value, that value, and the results say so |
| Gain | peak voltage at A1 or A0 over the peak voltage the source would put on a matched 50 Ω load |
| Noise floor | referred to the antenna port, with the ADC's noise included |
| Host correction | a DC offset for each DAC, and one gain and phase for each carrier and offset frequency, measured on the same unit at 25 °C |
| Transmit drive | one amplitude the design states, at most 0.9 V peak about 1.65 V after correction |
| RX-7 | the recovery tone is at 30 kHz from the LO and starts as the 0 dBm tone stops |
| RX-8 | the broadcast-band tone and the carrier are applied at the same input level, once with each jumper |
| TX-8 | each antenna port is loaded with a silent 50 Ω |
| Unchecked datasheet figures (TX-4, the reference range) | taken as written until a source replaces them |
| Link test | may run on a model of gain, phase, noise, image and distortion taken from the circuit; the transmitter and receiver software is the test writers', the same for every design |
| Tuning steps (RX-9) | checked from the design and the datasheet |
| Modes | the drive file gives receive at each gain, transmit, idle and reset |

## What a design delivers

One directory, which a test takes from the environment variable `SDR_DESIGN`.

| File | Holds |
|---|---|
| `circuit.cir` | an ngspice subcircuit `sdr` with ports `RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND` and then its controls in the order of `header.csv`, and a parameter `jumper` that `drive.py` sets |
| `drive.py` | a script run as `python3 drive.py --mode rx\|tx\|idle\|reset --carrier HZ --gain low\|high [--jumper LOW\|HIGH]`, printing the ngspice sources for the control ports and clocks, the jumper and, when idle, a line `* dac_idle DAC0=<V> DAC1=<V>`; in reset it puts no source on a control port, only 100 kΩ from each to 3.3 V; a test may override the jumper; a modelled clock carries its datasheet's edge times and skew |
| `design.json` | `tx_amplitude_v`, the drive's peak; `antenna_ports`, 1 or 2; `filter_13p56`, `LOW` or `HIGH` |
| `models/` | each model and the datasheet or vendor file behind it |
| `parts.csv` | one row for each value of a part that varies, or one row for a part with none: `ref,distributor_no,param,nominal,min,max,price5,price20,stock`; `param` names the circuit's `.param` for a value that varies, and `min` and `max` are its extremes over tolerance and temperature, blank where nothing varies; rows of one part repeat its `ref`, and price and stock stand on the first alone |
| `header.csv` | every control pin and its direction: `net,due_pin,header_pad,direction` |

Every value a figure depends on is a `.param` in `circuit.cir`, so that a test
can set it to an extreme; a test sets the temperature with `.temp`.

## The results form

One file for each design, written by the test runner: for each requirement,
pass, fail or not run, the worst figure, the case that gave it and the command;
the cost of one board at 5 and at 20; the number of part types; the number of
boards the stock of each part builds; the current from V5.
