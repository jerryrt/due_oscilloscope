# Building the HF SDR shield

The plan that meets [the HF SDR shield notes](sdr-shield.md): what is worked
out, in what order, and what must be true before the next step. **Steps 0 to 3
are simulation, host work and tests on the Due alone. Layout, ordering and
transmitting need the owner's word, and this plan does not give it.**

A failed simulation changes the circuit, the limit or the plan, in the open: a
limit that moves is changed in the table below with the reason in the commit,
never in a script.

## The sequence

| Step | Work | Gate: what must be true to leave it |
|---|---|---|
| **0** Inputs | Datasheet limits of the candidate parts, the simulator, the models | **G0**: every input in the table below has a value and a source, or is marked as a model gap |
| **1** Budgets | Receive levels, then transmit levels and the image budget | **G1**: every requirement below has a number to aim at and no budget is negative |
| **2** Simulation | 2a receive switch and clocks, 2b receive amplifiers and low-pass, 2c transmit, 2d RF filters and protection, 2e the whole link through the modem | **G2**: a report per block, each case against its limit |
| **3** The Due alone | Independent data on DAC0 and DAC1; two-channel capture beside it | **G3**: both streams proven on a board, with the rate ceiling measured |
| **4** Review | What passed, the model gaps, the parts list and cost | **G4**: the owner decides whether there is a layout |

## Where it stands

| Step | State |
|---|---|
| 0 | done for 2a; the transmit op-amp, regulator and clamps are not chosen |
| 1 | receive levels done (`hardware/sdr-shield/budget/level_budget.py`) |
| 2 | 2a, 2b, 2c and the filters of 2d passed; protection (PR-1) open, 2e next |
| 3 | not started; needs no parts |

## Requirements

Working limits, set here so that a simulation has something to fail. The owner
may change any of them.

| ID | Requirement | Closed by |
|---|---|---|
| RX-1 | Carrier range 1 to 30 MHz, judged at 1, 13.56 and 30 MHz | 2a |
| RX-2 | The switch loses at most 2 dB against an ideal one with typical parts, and at most 6 dB at the datasheet's worst timing | 2a |
| RX-3 | Image rejection at least 40 dB after correction on the host, over 10 to 100 kHz from the LO | 2a, 2e |
| RX-4 | Noise floor at most -100 dBm in 25 kHz at the high gain | 1, 2b |
| RX-5 | Two gains, near 30 and 60 dB, each usable to full scale without slewing | 2b |
| RX-6 | Nothing above 400 kHz reaches the ADC within 40 dB of full scale: it would fold onto the signal | 2b |
| RX-7 | The amplifiers recover from a transmit-level overload within 1 ms | 2b |
| RX-8 | The AM broadcast band, 0.53 to 1.705 MHz, at least 30 dB down | 2d |
| TX-1 | 0 dBm, within 2 dB, into 50 ohm | 2c |
| TX-2 | Carrier leakage at least 40 dB below the signal after the host's null | 2c |
| TX-3 | Harmonics at least 40 dB below the signal at the connector | 2c, 2d |
| TX-4 | At least 5 kOhm and at most 50 pF on each DAC pin *(check, SAM3X datasheet)* | 2c |
| TX-5 | The DAC's images at least 40 dB below the signal, for a signal 15 kHz from the LO | 2c |
| CK-1 | Every clock and control input inside its rated frequency at the top carrier | 0 |
| PR-1 | No pin of the Due leaves 0 to 3.3 V with the shield powered and the Due not, or the input overdriven | 2d |
| LK-1 | 16-QAM without bit errors through the simulated pair of shields, with two free-running clocks | 2e |

A 40 dB image allows 2% of gain error or 1.1 degrees of phase error. What
matters after correction is how far the circuit **drifts** from where the
correction was measured, not how large the error was.

## Step 0: inputs

From the TI and Skyworks datasheets, 3.3 V, over the industrial temperature
range. Datasheets are not committed; the revision identifies them.

| Part | Figure | Source |
|---|---|---|
| SN74CBTLV3253 | on-resistance 5 ohm typical, 7 maximum near 0 V; about 10 typical at the 1.65 V bias; 15 maximum at 2.4 V | SCDS039K, 5.5 and figure 5-2 |
| | off capacitance 20.5 pF on the common pin, 5.5 pF on each channel, typical | 5.5 |
| | from a select input: enable 1 to 4 ns, disable 1 to 5.5 ns | 5.7 |
| | no rated switching frequency, and no promise of break before make | |
| SN74CB3Q3253 | on-resistance 4 ohm typical, 10 maximum; 13 pF typical when on | SCDS145D, 5.5 |
| | **select inputs rated to 20 MHz** | 5.7 |
| SN74LVC74A | 150 MHz clock to 85 C, 100 MHz to 125 C; output skew at most 1 ns | SCAS287W, 5.7 to 5.10 |
| TLV9062 | 10 MHz gain-bandwidth, 10 nV/rtHz at 10 kHz, 6.5 V/us, overload recovery 0.2 us, typical at 5 V | SBOS839N |
| Si5351 | to 200 MHz; 50 ohm output; edge 1 ns typical, 1.5 maximum; period jitter 70 ps typical, 155 maximum, peak to peak, all outputs of the 10-pin part running | Si5351-B |

| Consequence | |
|---|---|
| Each select line toggles at the carrier frequency, so the SN74CB3Q3253 is out of its rating above 20 MHz | it is dropped as the alternative for the full band, and stays possible for a board limited to 20 MHz (CK-1) |
| The SN74CBTLV3253's enable and disable limits overlap | at 30 MHz each channel is on for 8.3 ns; two channels may both be on for up to 4.5 ns, or none for up to 3 ns. 2a decides |
| The divider's loop takes up to 5.2 ns through one flip-flop and 3 ns of setup at the next, 8.2 ns, and the clock gives 8.33 ns at 30 MHz | it closes with 0.1 ns to spare at the worst limits, before any trace delay: 30 MHz is the edge of the divider too |

| Model gap | Closed by |
|---|---|
| No vendor model of the switch, the divider or the synthesizer: they are built from the limits above | the first board |
| Charge injection and on-capacitance of the SN74CBTLV3253 are not specified | a sensitivity case in 2a, then the first board |
| How far the clock skew drifts with temperature | the first board |

## Step 1: budgets

| Budget | Requirements | State |
|---|---|---|
| Receive gain, noise, overload | RX-4, RX-5 | done; results in [sdr-shield.md](sdr-shield.md) section 5 |
| Transmit level, from DAC code to 50 ohm | TX-1, TX-2 | with 2c |
| Image: gain, phase, ADC skew, what correction leaves | RX-3 | with 2e |

## Step 2: simulation

Run in this order: each block takes its source and load from the one before.

| Block | Cases | Requirements |
|---|---|---|
| **2a** Receive switch and clocks | 1, 13.56 and 30 MHz; enable and disable delays typical and at both worst ends; on-resistance typical and maximum; clock skew 0 and 1 ns; the response at 3 x and 5 x the LO; charge injection as a sensitivity | RX-1, RX-2, RX-3 |
| **2b** Receive amplifiers and low-pass | both gains; noise as a density; response to 5 MHz; large signal; recovery from overload; supply 3.2 to 3.4 V | RX-4 to RX-7 |
| **2c** Transmit | level; carrier null by DAC code; harmonics at the mixer; DAC pin load; DAC images; the TLV9062 as the driver | TX-1, TX-2, TX-4, TX-5 |
| **2d** RF filters and protection | low-pass with part tolerances; which carriers need a band filter; clamps with the Due unpowered | TX-3, PR-1 |
| **2e** The link | `host/qam.py` through gain and phase error, the 0.95 us ADC skew, DC, clock error and noise from 2a to 2c | RX-3, LK-1 |

### 2a: result

**Passes, with a 100 ohm resistor and a 1 nF capacitor on each channel.**
`hardware/sdr-shield/sim/rx_switch.py`; every case is in
`hardware/sdr-shield/results/rx_switch.json`. Loss against an ideal switch,
typical on-resistance, signal 15 kHz from the LO:

| Carrier | Typical timing | Both channels on, worst | Neither on, worst |
|---|---|---|---|
| 1 MHz | 0.6 dB | 0.7 dB | 0.6 dB |
| 13.56 MHz | 1.1 dB | 2.4 dB | 0.5 dB |
| 30 MHz | 1.8 dB | 4.5 dB | 0.5 dB |

| Finding | Consequence |
|---|---|
| Two channels on at once join their hold capacitors through two switches. Without the resistor 30 MHz loses 3.6 dB typical and 12.9 dB at worst | the resistor is part of the design, not an option |
| The datasheet gives no typical delays; "typical" here is an assumed 2.0 ns on and 2.5 ns off | the first board measures it; the limits hold at both ends anyway |
| Skew between the flip-flops moves I and Q by the same time, so it changes their gain and not their 90 degrees. 1 ns at 30 MHz leaves 37 dB uncorrected at 15 kHz | the host corrects little here |
| At 100 kHz from the LO the uncorrected image is 24 dB at worst, against 37 dB at 15 kHz | the correction must depend on frequency; a single gain and phase is not enough across the band |
| After correction, a further 0.5 ns of skew leaves 43 dB at 15 kHz and 36 dB at 100 kHz | RX-3 holds if the skew drifts less than about 0.3 ns; the rest is for 2e |
| 3 x the LO is received 6 to 17 dB below the wanted signal at 30 MHz, 5 x 15 to 30 dB | the low-pass filter carries this, 2d |
| 2 pF of assumed charge injection costs 0.2 dB and moves all four outputs by 11 mV together | it cancels in I and Q; the amplifier must accept it |
| ngspice and a separate numerical solver agree within 0.02 dB of loss and 0.1 dB of image | neither was tuned to the other |

### 2b: result

**Passes with the TLV9062.** Four op-amps a channel, eight in all: two
followers with a gain of 10, a difference stage that is also a two-pole
low-pass, 47 nF, and a last stage with a gain of 31.6 or 1.
`hardware/sdr-shield/sim/rx_amp.py`, results in
`hardware/sdr-shield/results/rx_amp.json`, supply 3.2 to 3.4 V.

| | High gain | Low gain |
|---|---|---|
| RF to ADC, carrier 1 and 30 MHz | 60.5 and 59.3 dB | 30.3 and 29.1 dB |
| Noise floor in 25 kHz, 30 MHz, worst switch timing | -107 dBm | -90 dBm |
| Response at 100 kHz | -1.9 dB | -1.3 dB |
| Response at 423 kHz, the first to fold onto the band, worst of 400 boards | -42.9 dB | -41.4 dB |
| Recovery from 0 dBm at the input | 0.57 ms | 0.28 ms |

| Finding | Consequence |
|---|---|
| The holds give four times the matched input voltage, two from an unterminated input and two from taking a pair | 50 dB of amplifier is 60 dB of receiver, and the floor is better than the budget's -104 dBm. It needs a low-pass filter that works into a high impedance: 2d |
| At the high gain, offsets of 2 mV would move the output up to 1.5 V | the 47 nF before the last stage; it sets the recovery time and costs 0.1 dB at 15 kHz |
| Closed-loop poles of the 10 MHz op-amps are part of the filter | the tolerance run varies them from 7 to 13 MHz, an assumed range |
| TI's model shows clipping and slewing, not small distortion | distortion below that is a model gap; the first board measures it |

The switch that selects the gain is drawn as ideal and has no part yet.

### 2c: result

**Passes with the TLV9062**, two op-amps for I and two for Q. The DAC drives a
two-pole follower; an inverter makes the opposite phase; each phase feeds a
10 nF reservoir through 22 ohm, and the switch through 33 ohm.
`hardware/sdr-shield/sim/tx_mix.py` and `tx_drive.py`, with their results beside
the others. 0.75 V peak on each phase, 68% of the DAC's range, which leaves room
for the carrier null.

| | Result |
|---|---|
| Level into 50 ohm, 27 cases of carrier, timing and on-resistance | -1.9 to +1.2 dBm |
| Carrier after the null, from the DAC's step alone | -65 dB |
| DAC images, each DAC output updated at 394,737 a second | -50.6 dB |
| DAC pin load | at least 9.7 kOhm, no capacitor to ground on the pin |
| Response at 100 kHz | -3.6 dB |
| 3 x the carrier at the mixer | -5.6 to -25 dB |

| Finding | Consequence |
|---|---|
| With 1 ns of skew the uncorrected transmit image is only 17 to 24 dB at 30 MHz, worse than on receive | the host must predistort I and Q, so it must measure its own transmitter: through the other board's receiver, after that receiver is corrected |
| Each 1 mV of offset between a phase and its opposite leaks a carrier at -62 dB | 10 mV of drift after the null is still inside TX-2 |
| 3 x the carrier needs 34 dB more attenuation at worst | TX-3 rests on the filter, 2d |

Not simulated: charge injection into the output, and the DAC's own noise and
glitches.

### 2d: result

**The filters pass; the protection is not simulated yet.** A seven-pole
Chebyshev low-pass, 0.1 dB, that starts and ends with an inductor, solved
together with the switch on receive and on transmit:
`hardware/sdr-shield/sim/rf_filter.py`, with 5% parts, inductors of Q 40 (an
assumption), 1 ns of skew and all three switch timings.

| Over every filter and case | Result |
|---|---|
| Harmonics at the connector | -40.4 dB at the bottom edge of a filter, -71 dB and better at its top |
| Response at 3 x the LO on receive | -39 dB at the bottom edge, -53 dB and better from the middle up |
| Receive loss against an ideal switch | at most 5.7 dB, at 30 MHz |
| Drive needed for TX-1 | 0.88 V peak on each phase, of the DAC's 1.09 V |

| Finding | Consequence |
|---|---|
| One filter serves a range of carriers of only 1.6 to 1, because 3 x the carrier must fall in its stop band | 1 to 30 MHz takes **eight** filters, switched or plugged in |
| The filter works straight into the switch; no 50 ohm resistor is needed there | the 6 dB that 2b counts on is real |
| The same ladder serves receive and transmit | half duplex can share one filter and one connector through a T/R switch |
| An inductor must face the switch | a capacitor there adds to the common pin, which the overlapping channels discharge |

**The first board has two fixed filters, each for both directions, each with the
AM broadcast band kept out, and jumpers choose between them** (owner's decision).
`hardware/sdr-shield/sim/rf_module.py` searches for the values and solves the
whole board with the switch, the filter that is not chosen included. The bank of
eight is not needed: a low-pass with two traps covers 2.1 to 1 with fewer parts.

| Jumpers | Carriers | Licence-free slots | Amateur bands |
|---|---|---|---|
| **LOW** | 6.765 to 14.35 MHz | 6.78 and 13.56 MHz | 7, 10, 14 MHz |
| **HIGH** | 13.553 to 29.7 MHz | 13.56 MHz | 14, 18, 21, 24, 28 MHz |

Each end of the pair has a three-pin header whose middle pin goes to the switch
or to the connector, so its one shunt picks one filter. Both shunts go to the
same side; on opposite sides nothing passes.

```
middle pin                                                  middle pin
(switch) --l1--+--l2--+--l3--c1--+--c2--+-- (connector)
              lt1    lt2        lp      ce
              ct1    ct2         |      |
               |      |          |      |
              gnd    gnd        gnd    gnd
```

**Two types of coil, 220 and 560 nH, and Basic C0G capacitors make every value**,
because at the assembler a new Extended type costs more than extra parts do
([afe.md](afe.md), MC-12). Coils add in series, capacitors in parallel:

| | LOW | HIGH |
|---|---|---|
| l1 | 220 + 560 nH | 220 + 220 nH |
| l2 | 560 + 560 nH | 220 + 560 nH |
| l3 | 560 + 560 nH | 560 + 560 nH |
| lt1, ct1 | 220 nH; 22 + 33 + 100 pF | 220 + 220 nH; 12 + 22 pF |
| lt2, ct2 | 560 nH; 12 + 47 + 47 pF | 220 nH; 12 + 30 pF |
| c1 | 100 + 100 pF | 22 + 22 + 30 pF |
| lp | 560 + 560 nH | 560 + 560 nH |
| c2 | 100 + 100 + 330 pF | 12 + 100 pF |
| ce | 22 pF | 22 pF |

| Worst of three switch timings, 1 ns of skew, seven boards | LOW, six carriers | HIGH, seven carriers |
|---|---|---|
| Harmonics at the connector | -43.2 dB | -41.3 dB |
| Response at 3 x the LO on receive | -39.7 dB | -38.4 dB |
| Receive loss against an ideal switch | 4.4 dB at 14.35 MHz | 5.8 dB at 29.7 MHz |
| Transmit level at the 0.75 V drive | -3.1 to -1.1 dBm | -3.4 to -0.5 dBm |
| AM broadcast band between 50 ohm ends, 101 boards | 34.4 dB down | 57.2 dB down |

0.88 V of drive brings the weakest case to -2 dBm, of the DAC's 1.09 V. ngspice
agrees with the solver within 0.02 dB on loss and on level, five cases.

| Finding | Consequence |
|---|---|
| The filter that is not chosen carries harmonics past the chosen one through its two empty pin pairs: -32 dB at the connector instead of -47, at 24.9 MHz | **ce, 22 pF from each filter's connector end to ground**, stops it |
| Candidates that are equal on 50 ohm alone differ by several dB with the switch, and some fail | they are ranked with the switch in place |
| 29.7 MHz keeps only 0.2 dB of the receive loss limit | a better coil of the same two values is the remedy, at a higher price |

Parts are 5% coils and 5% capacitors, 2 pF across an empty pin pair and 10 nH in a
fitted one; the pair is an assumption. A coil's Q is 20 at 25 MHz and falls as the
square root of frequency: 20 is the lowest the 220 nH part is sold with, and the fall
is an assumption. The board's own capacitance is not in the model, and the smallest
trap capacitors are 34 and 42 pF, so layout must allow for it. Below its range a filter
fades: LOW is 4.9 dB down at 5 MHz, HIGH 12.4 dB down at 7.3 MHz. The capacitors block
DC from the connector, but nothing there drains static, so it needs a bleed resistor
(with PR-1).

Open for PR-1: the shield's regulator and the Due's 3.3 V rail come up at
different times from the same 5 V, so the ADC pins need a series resistor and
clamps sized for that; the RX input needs a limiter for a strong neighbour.

2e needs one change to the modem first: its single loop assumes carrier and
symbol clock share one crystal, and here the carrier has its own.

| Rule | Why |
|---|---|
| Runs of record use the pinned PCB image: `docker/pcb/run.sh` | a result names its simulator, not the bench |
| The AFE's `hardware/afe-proto/simtools` runs every deck | one runner: memory and time capped, named vectors only |
| A block is checked against something that is not ngspice: theory, or a second solver | a deck can be wrong and converge |
| Results are written by the script to `hardware/sdr-shield/results/`, beside the circuit and the versions | the number in a document can be run again |

## Step 3: the Due alone

| Test | Why |
|---|---|
| Two independent signals on DAC0 and DAC1, read back | I/Q transmit depends on it and it has not been shown |
| The same with two channels captured, rate raised until frames are lost | sets the rates in [sdr-shield.md](sdr-shield.md) section 12 |

## Step 4: review

The report lists each requirement with its result, the model gaps with the bench
test that closes each, and the parts with their current price. The price is
computed already, from the simulated values and by the AFE's rules:
[cost.md](../hardware/sdr-shield/bom/cost.md). Whether there is
a board is the owner's decision.
