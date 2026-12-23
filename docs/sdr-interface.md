# HF SDR shield: interface

The fixed edges every design of [sdr-requirements.md](sdr-requirements.md)
shares, so that tests can be written before any design exists. It names no
circuit. [design-workflow.md](design-workflow.md) says who reads it.

## Electrical edges

| Name | Is | Figures a test uses |
|---|---|---|
| V5 | the Due's 5V pin, the only supply | 4.50 to 5.25 V; the shield draws at most 100 mA; the 3V3 and AREF pins are not loaded |
| GND | the Due's ground | |
| A1 | receive I, header pad `ADCL0.2`, converted first | full scale follows AREF, 3.2 to 3.3 V *(check)*; source impedance at the pin at most 5 kΩ up to 2.75 V |
| A0 | receive Q, header pad `ADCL0.1`, converted after A1 | the same |
| DAC0 | transmit I | 0.55 to 2.75 V; load as TX-4 |
| DAC1 | transmit Q | the same |
| RF_RX | receive port, SMA; a design with one antenna connector ties it to RF_TX | driven from 50 Ω |
| FILT | the node after the chosen filter, towards the mixer | for RX-8 |
| RF_TX | transmit port, SMA | loaded with 50 Ω |
| one shared port | | receive attaches only the source, transmit only the load |
| controls | any other header pins, listed by the design | 3.3 V logic; in reset and until firmware runs they are inputs with about 100 kΩ pull-ups |
| jumpers | the filter choice | a parameter of the circuit set by the drive file: `LOW`, `HIGH` or, with a third filter, `BASE` |

The board is a shield on the Due V03 that passes unused pins through. A
reviewer checks the source impedance at A0 and A1, and that 3V3 and AREF are
not loaded.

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
| Full scale | 1.1 V peak about 1.65 V at an ADC pin, so 0.55 to 2.75 V |
| Gain, G | peak voltage at A1 or A0 over the peak voltage the source would put on a matched 50 Ω load |
| Transmit drive | one amplitude the design states, at most 0.9 V peak about 1.65 V after correction |
| I and Q | either sense of Q against I is allowed, found once per design from a nominal run, separately for receive and transmit, and used in every case |
| Offsets | signals have a non-zero offset from the LO, except in LK-1 |
| Clipping | a receive figure measured while A0 or A1 leaves 0.05 to 2.75 V is `not run`, except in RX-5 and RX-6; RX-7 is checked only in its measuring windows, not during the overload |
| Modes | the drive file gives receive at each gain, transmit, idle and reset; in receive the DACs sit at their idle values |
| Settling | a steady transient figure is taken over one window of at least 200 µs starting at least 100 µs after its state starts. Where it is near its limit, it is taken again over two windows starting at least 1 ms after; both must give the same verdict, or it is `not run`. RX-7 and PR-1 are judged continuously |
| Near its limit | within 1 dB of a limit in dB, or within 10 % of any other. LK-1's error count is never near: its circuit figures are repeated where they are near their own limits |
| Carriers | receive: 6.765, 13.56 and 29.7 MHz. Transmit and LK-1: 6.78, 13.56 and 27.12 MHz (TX-9) |
| Unchecked datasheet figures (TX-4, the reference range) | taken as written until a source replaces them |

### Host correction

It is measured on the same unit at 25 °C and 5.0 V, one for each carrier, and
on receive for each gain.

- Transmit has one DC offset for each DAC, chosen to make the LO line smallest.
- For each offset size f, one correction is chosen from the tones at +f and −f
  together. Each corrected signal may take a part of both I and Q, each part
  with its own gain and phase, as real filters would. It is chosen to make each
  tone's unwanted sideband or image smallest.
- The same stored correction is applied to both signs, and each sign is judged
  separately.

### Each limit

| ID | Reading |
|---|---|
| RX-1 | passes where, at each of the three carriers, the gain holds as in RX-5 and `lo_hz` as in RX-9 |
| RX-3 | ±30 kHz at each gain |
| RX-5 | the full-scale case is a +100 kHz tone at the level the small-signal gain says reaches full scale, at both gains; residue is the rms of everything at the pin but DC and that tone |
| RX-6 | +400 kHz; the waveform at the pin less the waveform with no input, its largest excursion, not sampled |
| RX-7 | at 13.56 MHz, low gain. Routine run, a short proxy: the 0 dBm tone at +20 kHz is on for 100 µs; a tone at +30 kHz starts as it stops and runs 200 µs; its level is fitted over each 66.7 µs window starting 100 µs or more after the stop, against the same tone with no 0 dBm tone before it. The longer check: the 0 dBm tone is on for 10 ms and the windows run from 1 to 2 ms after |
| RX-8 | by transient; tones and filters as below |
| RX-9 | requests as below; every `lo_hz` is within 500 Hz of what was asked, and successive values differ by at most 1000 Hz. A reviewer checks the synthesizer's step against its datasheet |
| RX-10, TX-7 | RX-10 at ±10, ±30 and ±100 kHz; TX-7 at ±30 kHz |
| TX-3 | sidebands are every line within 2 MHz of each harmonic of the carrier; signal at ±30 kHz |
| TX-4 | the small-signal admittance Y of each DAC pin at 1.65 V, 1 to 250 kHz, in receive and in transmit: 1/Re(Y) and Im(Y)/2πf |
| TX-5 | signal at ±30 kHz; the images are the lines at k × 500 kHz ± f from the LO, k from 1, up to 2 MHz either side; the signal itself is not one |
| TX-6 | after correction at ±30 kHz; before it at +10, +30 and +100 kHz |
| TX-8 | at 13.56 MHz: each antenna port loaded with a silent 50 Ω; the summed line power over at least 200 µs after the state has settled; switch-on transients are not judged |
| V5 | the current averaged over the simulated time, switching included, in reset, idle, receive at each gain and transmit; at most 100 mA; reported under the ID `V5` |

TX-1 and TX-2 are judged at ±30 kHz. RX-8 tones are 0.53 and 1.705 MHz, each
against the carrier at the same input level, at low gain. LOW is judged at
6.765 MHz and HIGH at 29.7 MHz. BASE, where there is one, is also judged at
6.765 MHz.

RX-9 asks, for each of the LOW and HIGH ranges, for `low`, `high − 2000` and 20
carriers from `default_rng(3).integers(low, high − 2000, 20)`. For each carrier
f it also asks f + 500, f + 1000, f + 1500 and f + 2000 Hz.

### The sample

A value in `parts.csv` lies anywhere from `min` to `max` at 25 °C, and drifts as
`value × (1 + tc_ppm_c × (T − 25) / 1e6)`, where the drift coefficient may have
either sign. Where a datasheet gives only a typical value, the test uses it;
`models/README.md` lists each such value and the results repeat the list. Each
value and coefficient sign is independent of the others. Nominal means every
value nominal, no drift, 25 °C and 5.0 V.

Every limit judged by transient runs on nominal values only. A design still has
to meet it over SY-23's and SY-24's range; its reviewers check that. For a radio
limit, and for PR-1 and SY-16 at room temperature, a value a datasheet does not
bound is taken as its typical value; for TX-4 and CK-1 it may not be relied on,
except that CK-1 may take the mixer's select pins as loading the clock outputs
inside their rating, which the first boards measure (SD-43).
CK-1 may also rate the gates of the two clock-chip bus transistors by the bus's
own rated speed (SD-44).

A warning is recorded with its own figure and case, apart from the verdict. A
warning run that did not finish is listed as not run and leaves the verdict as
it is. TX-4 and RX-4, which
need no transient, also run:

1. Screening, at the three carriers. Each value alone at `min` and at `max`, at
   25 °C and 5.0 V, with no drift. Then each coefficient sign alone, at 35 °C
   and 5.0 V, with every value nominal and every other coefficient zero.
2. For each figure, pin, band, side of its limit, carrier and gain, note the
   worse end of each value and the worse sign. Where the two ends give the same
   figure, or neither is worse than nominal, take `max` and the positive sign.
3. All together at those ends, at 15, 25 and 35 °C (`.temp`) and at 4.50, 5.0
   and 5.25 V. At 15 °C the signs are the opposite of those at 35 °C. Equal
   sets of ends are run once.
4. 200 combinations from one `numpy.random.default_rng(1)`. For each, draw for
   every row of `parts.csv` in file order its end, `integers(2)`, and its
   coefficient sign, `integers(2)`; then the temperature, the carrier and the
   supply, each `integers(3)` among the three above.

RX-4's verdict comes from nominal and step 1; steps 3 and 4 are reported as a
warning (SY-23).

In every RX-4 case but nominal only `noise.cir` is run: `GI` and `GQ` are the
nominal values from `circuit.cir`, scaled by the change in G that `noise.cir`
shows in that case, and the 1 dB check is not repeated.

One simulation serves every limit it can. Before a full run, the runner times
one case of each kind and prints the hours the run is expected to take. A pass is
marked `sampled`, and `method` says `with random` or `without random`. A limit
whose steps did not all finish is `not run`. A figure near its limit is repeated
at half the time step; if the verdict changes, the limit is `not run`.

### PR-1

The routine run is at 13.56 MHz, with ramps of 50 µs and 100 µs between them,
and the antenna tone 10 kHz above the carrier. It has ten cases: each port with
V5 off and the Due unpowered; then reset, receive at low gain, receive at high
gain and transmit, each once with the first port driven and V5 ramping first,
and once with the second port driven and the Due's voltages ramping first. A
one-port design drives its port in both. The pin loads, diodes, limits and
averaging below apply to both runs.

The longer check is run once on the final design before any order of boards, at
nominal values, with the transmit offset at +30 kHz and the correction of 6.78,
13.56 or 27.12 MHz. It covers every case below at those three carriers for
transmit and at 6.765, 13.56 and 29.7 MHz otherwise, and RX-7 as its row says.
Its results are recorded apart from the routine run's.

The shield is judged in four states: V5 on or off, each with the Due powered or
unpowered.

- V5 off is 0 V from a source of no impedance.
- Where V5 is on, or the Due powered, V5 and the Due's DAC and control voltages
  also ramp between 0 and their values, 1 ms each way, in both orders.
- A powered Due drives its controls and DACs as in reset, as in receive at each
  gain and as in transmit at the stated amplitude.
- Each antenna port in turn carries a tone of 2.0 V peak open circuit behind
  50 Ω (+10 dBm), at each carrier and 10 kHz above it.
- An unpowered Due drives nothing, and each of its pins has two anti-parallel
  diodes to ground, `.model` D with `IS=1e-14` *(check)*.
- Pin voltages are judged at every instant, ramps included, without the diodes,
  each pin loaded by 1 MΩ.
- The current into an unpowered Due is judged with the diodes: the currents
  through those of A0, A1, DAC0, DAC1 and every control, as magnitudes, summed
  and averaged over every 100 µs of the run, ramps included; no such average is
  above 100 µA.

### Noise (RX-4)

`noise.cir` is linear and translates no frequency. Its source at `RF_RX` stands
for a signal at an offset from the LO, and everything ahead of the mixer is
represented by its value at the carrier, which the test sets with `.param
carrier`. The mixer's noise, with what folds into it from the RF side, is a
source whose density is a `.param`; `models/README.md` gives its datasheet and
page. Every value that `parts.csv` varies has the same `.param` name here, and
the test moves it together with `circuit.cir`. A reviewer checks every noise
source against its datasheet. In each case run, a test first checks that G in
`noise.cir` is within 1 dB of G in `circuit.cir` at 10, 30 and 100 kHz, for I
and for Q.

- The bands are 10 to 35, 35 to 60, 60 to 85 and 75 to 100 kHz.
- The ADC samples at 500 kHz, so for a band from f1 to f2 the noise at a pin is
  the root of the summed squares of `.noise` over f1 to f2 and over every
  k × 500 kHz − f2 to k × 500 kHz − f1 and k × 500 kHz + f1 to k × 500 kHz + f2
  up to 10 MHz.
- The converter's 0.38 mV in 25 kHz is then added once, in quadrature. Call the
  results `vI` and `vQ`.
- `GI` and `GQ` are G in `circuit.cir` at 30 kHz from the LO for the two lower
  bands and 100 kHz for the two upper ones, the smaller of the two signs.
- The noise of I and Q is taken as uncorrelated and alike in the two sidebands.
  The noise at the port is
  `10 log10(((vI / GI)² + (vQ / GQ)²) / (4 × 50)) + 30` dBm.

### Link test (LK-1)

The test may run on a model of gain, phase, noise, image and distortion taken
from the circuit, with the clock errors LK-1 states. The transmitter and
receiver software is the test writers', the same for every design.

- It is run for each carrier and gain from a nominal unit to a nominal unit,
  with the gain, image, distortion and noise of the nominal runs. The receive
  figures at 6.78 and 27.12 MHz come from nominal receive runs made for it.
- The level is set so that the larger of the peaks at A1 and A0 is 0.55 V.
- The distortion is a third-order term that reproduces the third harmonic of a
  30 kHz tone measured on `circuit.cir` at that level. The model's gain, image
  and distortion come from runs of `circuit.cir` at 30 kHz, and the test reports
  them.
- Bits come from `default_rng(1)`, Gray coded, root raised cosine 8 symbols
  long.
- The receiver estimates carrier, phase, gain, DC and symbol timing from what it
  receives, and may use a known preamble of at most 1000 symbols.
- The noise is the highest of the four band figures, worked out as for RX-4 at
  the gain under test (RX-4's limit itself applies at high gain only), taken as
  the noise in each 25 kHz of the complex signal and white over the 500 kHz that
  the sampling spans, so 13 dB more in all. It comes from `default_rng(2)`.

## What a design delivers

One directory, which a test takes from the environment variable `SDR_DESIGN`.

| File | Holds |
|---|---|
| `circuit.cir` | an ngspice subcircuit `sdr` with ports `RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND` and then its controls in the order of `header.csv`, and a parameter `jumper` that `drive.py` sets |
| `drive.py` | the drive file, below |
| `design.json` | `tx_amplitude_v`, the drive's peak; `antenna_ports`, 1 or 2; `filter_13p56`, `LOW` or `HIGH`; `filter_6p765`, the filter used at 6.765 MHz: `LOW` (also when absent) or `BASE` |
| `noise.cir` | the receive path as a linear circuit `.noise` can run, the mixer replaced by its equivalent: a subcircuit `sdr_noise` with ports `RF_RX A1 A0 V5 GND` and then the controls, and the parameter `jumper`; see Noise |
| `clocks.csv` | every clock and switched control input on the shield, below |
| `cost.csv` | the cost by item, below |
| `models/` | each model and the datasheet or vendor file behind it |
| `parts.csv` | every part value that varies, below |
| `header.csv` | every control pin and its direction: `net,due_pin,header_pad,direction` |

Every value a figure depends on is a `.param` in `circuit.cir`, so that a test
can set it to an extreme; a test sets the temperature with `.temp`.

### The drive file

It runs as `python3 drive.py --mode rx|tx|idle|reset --carrier HZ --gain
low|high [--jumper LOW|HIGH|BASE]`. It prints:

- the ngspice sources for the control ports and the clocks, where a modelled
  clock carries its datasheet's edge times and skew;
- the `.param jumper` line, which a test may override;
- a line `* lo_hz <Hz>`, the LO frequency its synthesizer settings give;
- in every mode but transmit and reset, a line `* dac_idle DAC0=<V> DAC1=<V>`.

In reset it puts no source on a control port, only 100 kΩ from each to 3.3 V.

### clocks.csv

Columns `net,ref,freq_hz,rated_min_hz,rated_max_hz,source`, one row for each
input a net drives, with every control the Due drives among them (a static one at
0 Hz). The frequency is the one at the 29.7 MHz carrier. `source` is the
datasheet page of the rating, or of the figures a derived rating comes from. A
reviewer checks the list against the circuit and the datasheets.

### cost.csv

Columns `item,usd_board_5,usd_board_20,source`, for the items `parts`,
`part_type_fees`, `assembly`, `setup`, `bare_board` and `connectors`. CO-1 is
their sum. `parts` equals the sum of the unit prices in `parts.csv` within 1 %.
A reviewer checks prices and fees against their sources.

### parts.csv

Columns `ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock`:
one row for each value of a part that varies, or one row for a part with none.

- `param` names the circuit's `.param` for a value that varies.
- `min` and `max` are its tolerance extremes at 25 °C, and `tc_ppm_c` the
  magnitude of its drift coefficient; all blank where nothing varies.
- `price5` and `price20` are the price in USD of one part when buying for 5 and
  20 boards.
- Rows of one part repeat its `ref`, and price and stock stand on the first
  alone.

## The results form

The test runner writes `results.json`, one for each design. It holds one object
for each requirement ID with `status` (`pass`, `fail` or `not run`), `worst`,
`case` (that gave the worst figure), `command`, `sampled` and `method`; one
object `V5` of the same form; and top-level `cost5` and `cost20` (one board, in a batch of 5 or 20),
`part_types`, `boards_from_stock` (how many the stock of each part builds) and
`v5_ma`. A runner may add keys. The runner does the quickest tests first, and can
be stopped and resumed without losing finished cases. A test chooses its time
step, under the half-step check above.
