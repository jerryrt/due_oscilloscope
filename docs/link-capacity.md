# Link capacity: bits per second across a DAC -> ADC wire

How fast a Due can send data to an ADC, on one board and from one board
to another. Most figures here play a random PAM sequence and decode the
capture afterwards; the PAM4 to PAM64 section also runs a live link, decoded on
the host as the stream arrives. Either way the decode is on the host,
not a firmware modem.

| path | symbol rate | best error-free | best with errors | limited by |
|---|---|---|---|---|
| one board, DAC0 -> A0 | 1 Msym/s | PAM64, **6 Mb/s** | PAM128 at 2.2 V, 7 Mb/s at BER 1e-6 | noise, ~1.5 ADC codes |
| two boards, DAC0 -> other A0 | 500 ksym/s | PAM32, **2.5 Mb/s** (one bit error in 8 M the other way) | PAM64, 3 Mb/s at BER 3-4e-5 | the receiver's sample rate |
| two boards | 600 ksym/s | PAM16, 2.4 Mb/s (higher N not run) | | |
| two boards | 662 ksym/s and up | none above PAM4 | | a symbol's only samples land in its edge |
| two boards, PAM4, sequence detector or live receiver | 865 ksym/s | PAM4, **1.73 Mb/s**, live, 0 in 2.6e7 bits | 2.14 Mb/s at BER 6e-3 live (about 2.0 Mb/s net) | the receiver's sample rate: about one sample a symbol |
| two boards, the streaming receiver, 1.25 to 2 samples a symbol | 789 ksym/s | PAM16, **3.16 Mb/s**, live, 0 in 4.7e7 bits | PAM64, 4.74 Mb/s at BER 8e-5 | the rule itself: the receiver's sample rate over 1.25 |

linux-x1, Track B, one image on both boards; one-board rows 2026-11-25 on
dut1, two-board rows 2026-11-26. `records/link/link-capacity-linux-x1.jsonl`
and `records/link/link-cross-linux-x1.jsonl`.

## Why two boards carry half

On one board both converters run from one clock. A symbol sits at a fixed
sample index and the ADC samples it at the same place every time, so one
sample per symbol is enough and 1 Msym/s works.

Two boards have two crystals, 3.5-3.6 ppm apart on this pair and
wandering. The receiver's sample sweeps through the symbol, and a symbol
whose samples all land in its transition cannot be read. Measured in
equivalent time the transition is over about 250-300 ns after the symbol
change, so every symbol needs a sample in the rest of it. At 1.02 Msps
the nearest sample is up to 489 ns from the symbol's centre:

| symbol rate | settled half-window | nearest sample | measured, PAM16 |
|---|---|---|---|
| 500 k | ~700 ns | 489 ns | 0 errors |
| 600 k | ~533 ns | 489 ns | 0 errors |
| 662 k | ~455 ns | 489 ns | BER 9e-4 |
| 750 k | ~367 ns | 489 ns | BER 1.5e-2 |
| 1 M | ~200 ns | 489 ns | BER 0.1 |

The ADC's single-channel ceiling is what sets this, not the wire: below
the crossing the two-board figures are the one-board figures. The table
is the grid decoder's, which reads one sample a symbol; a decoder that
reads a sample inside an edge as the mix of two symbols it is goes
further, to about one sample a symbol (the PAM4 to PAM64 section).

## How the two-board decode works

`tools/link_capacity.py cross` plays on one board and captures on the
other, one process each, pinned by `DUE_DUT`. `host/etsperiod.py` fits
every sample's tick in the source's pattern from the samples themselves,
and the capture is put on the source's symbol grid. The rest is the
one-board decode. Three choices matter, and each was measured:

| choice | why |
|---|---|
| **real samples, not interpolated ones** | a windowed sinc rings on a staircase: every point carries a fixed share of the neighbouring symbols. The unequalized slicer read 0.111 of a level step on it and 0.0034 on the nearest real sample, PAM4 at 250 k |
| **four grid points a symbol at every rate** | with two, a point sits a quarter symbol from the edge and the sample read there can be half a sample further, in the edge. At 500 k that alone read BER 2.5e-2 at PAM16; four points read 0 |
| **each run fitted and scored by itself** | a run's sampling phase is its own wherever nothing holds it. On one board with A0 alone the phase repeats (main tap 0.986 every start); with two channels it moves at every start, and one equalizer fitted across runs at different phases fits none of them |

The receiver runs an even ADC RC (44) so no conversion is snapped a tick
late. Tracking is checked against a clock known by construction in
`tests/test_link_capacity.py`, including the arm where it must fail: the
same capture on the receiver's nominal clock does not decode.

## PAM4 to PAM64 by symbol rate, and the live receiver

The live figures in this section were taken with the sequence-search
receiver (`host/pamlive.py` up to commit 55bf277b), which decoded at
any number of samples a symbol. The receiver now runs only from 1.25 to
2 samples a symbol and decides each symbol on its own; it is the next
section.

PAM4 alone, dut1 DAC0 -> dut2 A0, from 500 ksym/s until the transmitter
runs out of rate. Two decoders read it:

- **offline** (`tools/link_capacity.py cross`): a 3 s capture per run,
  three runs; the grid equalizer, and a sequence detector on the real
  samples (`decode_mlse`) that fits the clock from the known sequence.
- **live** (`tools/pam_link.py link`, `host/pamlive.py`): PRBS15Q from
  the transmitter, decoded as the stream arrives for 15 s, the bit error
  rate counted by a PRBS checker that synchronises itself.

| ksym/s | Mb/s | offline grid, linear | offline sequence detector | live | live µs/sample (budget) |
|---|---|---|---|---|---|
| 500 | 1.00 | 0 | 0 | 0 of 1.5e7 | 0.63 (0.98) |
| 600 | 1.20 | 0 | 0 | 0 of 1.8e7 | 0.68 (0.98) |
| 703 | 1.41 | 1.3e-3 | 0 | 0 of 2.1e7 | 0.72 (1.02) |
| 750 | 1.50 | 3.4e-3 | 0 | 0 of 2.2e7 | 0.75 (1.02) |
| 804 | 1.61 | 4.8e-3 | 0 | 0 of 2.4e7 | 0.77 (1.02) |
| 865 | 1.73 | 1.1e-2 | 0 | **0 of 2.6e7** | 0.79 (1.02) |
| 900 | 1.80 | 2.3e-2 | 2.5e-7 | - | - |
| 938 | 1.88 | 3.0e-2 | - | 5.2e-4 | 0.81 (1.02) |
| 1000 | 2.00 | 6.2e-2 | - | 1.1e-3 | 0.81 (0.98) |
| 1071 | 2.14 | 7.5e-2 | - | 6.1e-3 | 0.86 (0.98) |
| 1125 | 2.25 | 8.1e-2 | - | 2.1e-2 | 0.88 (1.02) |
| 1250 | 2.50 | 1.2e-1 | 3.9e-2 | 4.3e-2 | 0.92 (1.02) |
| 1364 | 2.73 | 1.6e-1 | - | 6.1e-2 | 0.97 (1.02) |
| 1406 | 2.81 | | | 6.8e-2 | 0.98 (1.02) |
| 1500 | 3.00 | | | 7.1e-2 | 0.99 (0.98) |
| 1607 | 3.21 | | | 1.0e-1 | 1.04 (1.02) |

At 1.73 Msym/s the firmware refuses the playback rate, so the ladder ends
there with the link still locked. A blank is a decode not run. The
sequence detector's 1.36 M capture took ADC RC 46: at RC 44 the tracker
matched 59 of 1030 blocks, because 44 shares a factor of 44 with DAC RC
33 times the 65536-symbol period.

**The wire is not what fails; the eye looks better than the error rate
because it is not what the decoder sees.** The live receiver's eye
(`tools/pam_link_plot.py`) is wide open at every rate up to 1.61 Msym/s,
the 250-300 ns edge against a 622 ns symbol. But it is equivalent time:
hundreds of thousands of symbols folded onto one, so every place in the
symbol is filled. In real time a symbol gets one sample or none, at a
place that drifts, and it is read cleanly only if that sample lands in
its settled part.

Measured on the kept cross captures, the clock from the tracker and the
decisions from the sequence detector, each symbol classed by the best
share of its own level any one of its samples carries:

| ksym/s | samples a symbol | symbols with a settled sample: share, SER | symbols with only edge samples or none: share, SER | errors in the second class |
|---|---|---|---|---|
| 1000 | 1.02 | 0.87, 7e-5 | 0.13, 2.1e-2 | 98% |
| 1250 | 0.82 | 0.64, 1.7e-4 | 0.36, 0.10-0.29 | 99.8% |

The settled part is the symbol less about 8 ticks (180 ns) of edge, and
the share of symbols that miss it is what that geometry predicts: at
1 M, (44 - 38) / 44 = 0.14 against 0.13 measured. An edge sample is
worth little because its value hangs on its exact time: on a full-scale
rise the code climbs 160 codes a tick and the samples scatter 46 codes
rms about the channel table, about 6 ns rms, which the eye cannot show
on a 250 ns edge. How much of the 6 ns is the time base's fit and how
much the converters' own jitter is not measured.

So the link is error-free while every symbol is sure of a settled
sample: the symbol less its edge at least one sample period, DAC RC - 8
>= ADC RC. With ADC RC 44 or 46 that is DAC RC 52-54, 833-865 ksym/s,
and the live ladder is error-free to 865 k and not at 938 k. A faster
receiver, or a shorter edge (it is slew limited, so a smaller swing has
one), moves the limit.

The live ladder with both converters' rates. Every RC counts 22.2 ns
ticks (45 MHz); one PAM4 symbol is one DAC update and carries 2 bits.
"Can miss" is the share of symbols whose settled part, DAC RC - 8 ticks,
is shorter than the ADC's sample interval, (ADC RC - (DAC RC - 8)) /
ADC RC:

| DAC RC | DAC, ksym/s | ADC RC | ADC, ksa/s | samples a symbol | Mb/s | can miss | BER, live | bits checked |
|---|---|---|---|---|---|---|---|---|
| 90 | 500 | 44 | 1023 | 2.05 | 1.00 | 0 | 0 | 1.46e7 |
| 75 | 600 | 44 | 1023 | 1.70 | 1.20 | 0 | 0 | 1.77e7 |
| 64 | 703 | 46 | 978 | 1.39 | 1.41 | 0 | 0 | 2.07e7 |
| 60 | 750 | 46 | 978 | 1.30 | 1.50 | 0 | 0 | 2.23e7 |
| 56 | 804 | 46 | 978 | 1.22 | 1.61 | 0 | 0 | 2.39e7 |
| 52 | 865 | 46 | 978 | 1.13 | 1.73 | 0 | 0 | 2.58e7 |
| 48 | 938 | 46 | 978 | 1.04 | 1.88 | 0.13 | 5.2e-4 | 2.79e7 |
| 45 | 1000 | 44 | 1023 | 1.02 | 2.00 | 0.14 | 1.1e-3 | 2.96e7 |
| 42 | 1071 | 44 | 1023 | 0.95 | 2.14 | 0.23 | 6.1e-3 | 3.18e7 |
| 40 | 1125 | 46 | 978 | 0.87 | 2.25 | 0.30 | 2.1e-2 | 3.37e7 |
| 36 | 1250 | 46 | 978 | 0.78 | 2.50 | 0.39 | 4.3e-2 | 3.75e7 |
| 33 | 1364 | 46 | 978 | 0.72 | 2.73 | 0.46 | 6.1e-2 | 4.10e7 |
| 32 | 1406 | 46 | 978 | 0.70 | 2.81 | 0.48 | 6.8e-2 | 4.23e7 |
| 30 | 1500 | 44 | 1023 | 0.68 | 3.00 | 0.50 | 7.1e-2 | 4.48e7 |
| 28 | 1607 | 46 | 978 | 0.61 | 3.21 | 0.57 | 1.0e-1 | 4.78e7 |

Errors begin exactly where "can miss" leaves zero: **the limit of the
live link is the receiver's sample rate and where its free-running
samples land, not the wire.** linux-x1, 2026-11-26, image a8e20973 on
both boards, a x1 scope probe on each DAC0, 15 s a rate,
`records/link/pam4-live-linux-x1.jsonl`.

Counting a code's overhead (`net_rate`), the live link carries most at
1.07 Msym/s, about 2.0 Mb/s, against 1.73 Mb/s error-free at 865 k.

### PAM8, live

The same link, receiver and checker with eight levels: PRBS-15 taken
three bits a symbol, Gray-coded. linux-x1, 2026-11-26, the scope powered
off, its probes not verified removed, 15 s a rate,
`records/link/pam8-live-linux-x1.jsonl`.

| DAC RC | DAC, ksym/s | ADC RC | ADC, ksa/s | samples a symbol | Mb/s | can miss | BER, live | bits checked | µs/sample (budget) | behind, max s |
|---|---|---|---|---|---|---|---|---|---|---|
| 90 | 500 | 44 | 1023 | 2.05 | 1.50 | 0 | 0 | 2.19e7 | 0.26 (0.98) | 0.4 |
| 75 | 600 | 44 | 1023 | 1.70 | 1.80 | 0 | 0 | 2.64e7 | 0.29 (0.98) | 0.5 |
| 64 | 703 | 46 | 978 | 1.39 | 2.11 | 0 | 0 | 3.10e7 | 0.39 (1.02) | 0.5 |
| 60 | 750 | 46 | 978 | 1.30 | 2.25 | 0 | 0 | 3.33e7 | 0.60 (1.02) | 0.8 |
| 56 | 804 | 46 | 978 | 1.22 | **2.41** | 0 | **0** | 3.59e7 | 0.82 (1.02) | 1.0 |
| 52 | 865 | 46 | 978 | 1.13 | 2.60 | 0.04 | 6.9e-5 | 3.86e7 | 0.81 (1.02) | 1.0 |
| 48 | 938 | 46 | 978 | 1.04 | 2.81 | 0.13 | 1.9e-3 | 4.19e7 | 0.82 (1.02) | 1.0 |
| 45 | 1000 | 44 | 1023 | 1.02 | 3.00 | 0.16 | 3.7e-3 | 4.44e7 | 0.84 (0.98) | 1.0 |
| 42 | 1071 | 44 | 1023 | 0.95 | 3.21 | 0.23 | 2.1e-2 | 4.84e7 | 1.08 (0.98) | 2.3 |
| 40 | 1125 | 46 | 978 | 0.87 | 3.38 | 0.30 | 5.7e-2 | 5.09e7 | 1.26 (1.02) | 4.2 |
| 36 | 1250 | 46 | 978 | 0.78 | 3.75 | 0.39 | 9.2e-2 | 5.60e7 | 1.63 (1.02) | 9.7 |
| 33 | 1364 | 46 | 978 | 0.72 | 4.09 | 0.46 | 1.2e-1 | 6.16e7 | 1.81 (1.02) | 12.3 |
| 30 | 1500 | 44 | 1023 | 0.68 | 4.50 | 0.50 | 1.4e-1 | 6.70e7 | 1.97 (0.98) | 15.9 |
| 28 | 1607 | 46 | 978 | 0.61 | 4.82 | 0.57 | 1.7e-1 | 2.87e7 | 1.98 (1.02) | 14.7 |

Error-free to 804 ksym/s, **2.41 Mb/s**, one rate below PAM4: at 865 k
the geometry leaves 4% of symbols without a settled sample, and with
eight levels an edge sample resolves fewer of them. The eye is open at
every rate, as for PAM4. The decoder keeps up to 1 Msym/s; above that
it falls behind (the backlog grows to 16 s over a 15 s run), because
fewer symbols decide themselves and more batches take the full trellis.
Those rows decode every sample, but late; at 1.61 M the checker also
lost the PRBS 26 times.


### PAM16 to PAM64, live, and every PAM against each other

The same link to 1 Msym/s, PRBS-15 taken 4, 5 and 6 bits a symbol.
linux-x1, 2026-11-26, the scope powered off, 15 s a rate,
`records/link/pam{16,32,64}-live-linux-x1.jsonl`. Columns as in the
tables above; µs/sample against the budget in brackets.

| ksym/s | can miss | PAM16 BER | µs | PAM32 BER | µs | PAM64 BER | µs |
|---|---|---|---|---|---|---|---|
| 500 | 0 | 0 of 2.9e7 | 0.33 (0.98) | 1.6e-7 | 0.36 (0.98) | 4.3e-5 | 0.50 (0.98) |
| 600 | 0 | 0 of 3.5e7 | 0.36 (0.98) | 3.6e-7 | 0.38 (0.98) | 5.9e-5 | 0.51 (0.98) |
| 703 | 0 | 2.4e-8 (1 bit) | 0.49 (1.02) | 3.9e-7 | 0.51 (1.02) | 6.8e-5 | 0.70 (1.02) |
| 750 | 0 | 0 of 4.4e7 | 0.67 (1.02) | 6.5e-7 | 0.73 (1.02) | 7.6e-5 | 0.88 (1.02) |
| 804 | 0 | 1.2e-6 | 0.85 (1.02) | 5.4e-5 | 0.88 (1.02) | 4.8e-4 | 1.08 (1.02) |
| 865 | 0.04 | 4.7e-4 | 0.90 (1.02) | 4.6e-3 | 1.00 (1.02) | 1.2e-2 | 1.22 (1.02) |
| 938 | 0.13 | 9.5e-3 | 0.97 (1.02) | 2.5e-2 | 1.02 (1.02) | 3.9e-2 | 1.25 (1.02) |
| 1000 | 0.16 | 1.6e-2 | 1.05 (0.98) | 3.5e-2 | 1.08 (0.98) | 4.9e-2 | 1.32 (0.98) |

From 32 levels the floor is no longer the sampling but the levels
themselves: PAM32 and PAM64 carry errors where every symbol has a
settled sample, PAM64's adjacent levels being 29 codes apart. Both
figures at 500 k reproduce the offline grid decode of this pair (PAM32
0 and 1.2e-7, PAM64 3.4-4.1e-5).

Every PAM, live, dut1 -> dut2. "Net" is the raw rate less an ideal
code's overhead at the measured error rate (`net_rate`):

| PAM | error-free, most | best net | best net in real time |
|---|---|---|---|
| 4 | 1.73 Mb/s at 865 k | 2.03 Mb/s at 1071 k (BER 6.1e-3) | the same |
| 8 | 2.41 Mb/s at 804 k | 2.90 Mb/s at 1000 k (BER 3.7e-3) | the same |
| 16 | 3.00 Mb/s at 750 k | 3.53 Mb/s at 1000 k (BER 1.6e-2) | 3.46 Mb/s at 938 k |
| 32 | none (1.6e-7 at 500 k) | 4.14 Mb/s at 865 k (BER 4.6e-3) | the same |
| 64 | none (4.3e-5 at 500 k) | 4.79 Mb/s at 804 k (BER 4.8e-4) | 4.49 Mb/s at 750 k |

The rows above were decoded by a sequence-search receiver: an anchored
Viterbi over the symbols whose samples all fell in an edge, in batches
of 2^18 samples (0.26 s of delay). In numpy it kept up at every PAM
below the knee and lost real time only where most symbols needed a
search: PAM64 above 750 k, PAM16 and 32 at 1 M. Compiled by numba, with
the same decisions to the symbol, its steady cost on the synthetic
stream fell from 0.53-1.77 us a sample to 0.20-0.59, against a budget
of 0.98-1.02, and on the boards the rates that had fallen behind kept
up with the same error rates: PAM16 at 1 M 0.35 us a sample (BER
1.6e-2), PAM64 at 804 k, 865 k and 1 M 0.51-0.55 (4.8e-4, 1.2e-2,
5.0e-2), never more than 0.9 s behind. A compiled routine called from
the decoding thread has to release the interpreter lock: holding it,
the search stalled the thread that reads the port once a batch and the
receiving board overran its ADC ring 54-59 times in 15 s
(`records/link/pam-live-VOID-linux-x1.jsonl`).

The streaming receiver below replaced it. It needs no search, so it
keeps up in numpy and decides each symbol within a read rather than a
batch.

## The streaming receiver: 1.25 to 2 samples a symbol

Every symbol at 1.25 receiver samples or more has at least one sample on
its settled level (the rule above: DAC RC - 8 >= ADC RC holds with room
at ADC RC 44 from DAC RC 55). There a symbol needs no sequence search:
it is decided from its own samples and the symbol before it, so the
cost per sample is fixed and every symbol is decided in the read that
brings its last sample. `host/pamlive.py` refuses a pair outside
`pamlive.SPS_MIN` to `SPS_MAX`, and `tools/pam_link.py` picks the ADC RC
inside it.

PRBS-15, dut1 DAC0 -> dut2 A0, ADC RC 44 (1023 ksa/s) throughout.
linux-x1, 2026-11-27, image a8e20973 on both boards, the scope powered
off with its probes not verified removed, 15 s a run, one discarded run
before the ladder, `records/link/pam-stream-linux-x1.jsonl`.

| DAC RC | ksym/s | samples a symbol | PAM4 | PAM8 | PAM16 | PAM32 | PAM64 |
|---|---|---|---|---|---|---|---|
| 55 | 818 | 1.25 | 0 of 2.4e7 | 2.9e-5 | 2.4e-4 | 1.5e-3 | 2.2e-3 |
| 57 | 789 | 1.30 | 0 of 2.3e7 | 0 of 3.5e7 | **0 of 4.7e7** | 7.2e-7 | 8.2e-5 |
| 67 | 672 | 1.52 | 0 of 2.0e7 | 0 of 3.0e7 | 2.5e-8 (1 bit) | 6.7e-7 | 7.0e-5 |
| 87 | 517 | 1.98 | 0 of 1.5e7 | 0 of 2.3e7 | 0 of 3.0e7 | 3.5e-6 | 4.6e-5 |

At 789 k that is PAM8 2.37 Mb/s and PAM16 **3.16 Mb/s** error-free, and
PAM64 4.74 Mb/s at 8.2e-5. PAM32 and PAM64 sit at the level noise floor
the sequence-search receiver also found (PAM64 4.3e-5 at 500 k there,
4.6e-5 at 517 k here).

DAC RC 55 is the one rate that fails above PAM4, and the clock is why:
it shares 11 with ADC RC 44, so the samples visit only five places in a
symbol, and the loop's end-of-run clock read 1.9 to 5.4 ppm there
against 3.0 to 3.2 at every other rate. RC 46 is not inside the range
at DAC RC 55, so no pair is offered that avoids it.

Once deciding, the decoder costs 0.42-0.45 us a sample at PAM4 and
0.61-0.66 at PAM64, against a 0.98 us budget.

### Where the delay goes

A sample's delay from the transmitting program to its symbol's decision
on the receiving host, measured by `pam_link.py`'s `Timing` from each
frame's device stamp, the host's arrival time and the decision. Medians
across the ladder; the transmit ring is the device's own occupancy
readout.

| stage | delay | what sets it |
|---|---|---|
| transmit: the board's playback ring | 15.6 ms at 818 k to 24.7 ms at 517 k | about 25 of 32 buffers of 512 samples held, so the DAC never runs dry (`PLAY_PRIME_BUFS`); the host feed is clock-paced and holds nothing beyond it |
| the wire | nanoseconds | |
| receive: the board fills a frame | 1.0 ms mean, 2.0 ms for a frame's first sample | a frame is 2032 samples and ships when full |
| USB, beyond the fastest frame | 0.07-0.15 ms | the fastest frame's own transfer is not measured this way |
| the host's read queue | 0.02-0.06 ms | |
| decoding the read | 0.9 ms at PAM4 to 1.4 ms at PAM64 | numpy over the frame |
| **receive, a mean sample** | **2.1-2.6 ms** (p99 2.5-4.1) | |
| a symbol split across two frames | 2.0 ms more | it waits for the next frame |

So the link's delay is mostly buffering that the USB path needs, the
transmit ring above all; the decoder is about a millisecond of it. An
FPGA receiver beside the ADC has neither buffer and decodes each symbol
in a pipeline of a few clocks.

### How the streaming receiver works

| stage | how |
|---|---|
| clock | blind. A sample's distance from its nearest level, summed with a phasor at the symbol rate, points at the edges (the eye-closure line). Acquisition reads its phase over sixteen sub-blocks of 2^18 samples and the slope is the clock ratio. After that each sample's time is predicted as it arrives, and every `pamlive.BLOCK` samples a second-order loop takes half the line's phase error into the phase and a twentieth into the rate, for the samples that follow. It held 3.0-3.2 ppm at every rate but DAC RC 55 |
| training | once, from the PRBS. The first 2^18 samples are decided on a blind table (levels joined by a 12-tick ramp), refitted twice to their own decisions; the PRBS is found where its recurrence holds and its prediction agrees (a wrong seed agrees on half the bits, so the bar is 0.62). 200 k symbols of regenerated PRBS train the table |
| equalizer | the table: a sample's mean and spread at each one-tick place in its symbol for every (x[s-1], x[s]). A symbol starts 2 ticks before the eye-closure centre. It learns from every read's decisions, forgetting 2% of its history every 2^18 samples, and the detector's copy is refreshed a few bins a read |
| detection | decision feedback. A symbol's level is the one that best explains all its samples under the table, x[s-1] taken from the decisions: a first pass with each predecessor sliced from its best-placed sample, a second with the first pass's decisions. Above PAM8 only the five levels nearest that slice are weighed |
| checking | `host/prbs.py`'s checker, told only the polynomial; symbols decided while training are not counted |

The capture is read on its own thread and only read there; the decoder
runs behind a queue, and `behind` in each status line is how far behind
the stream it is. Training decides its whole window at once, about
0.5 s of reads queue behind it, and the decoder catches up within the
next 0.4-0.6 s. A frame sequence gap is passed on as missing samples;
a symbol with no sample repeats the one before it.

## PSK and QAM on a carrier

`tools/qam_link.py` sends a modulated carrier from one board to the other
and decodes the capture afterwards; `host/qam.py` is the modem. It is the
wire rehearsal of a radio link ([rf-link.md](rf-link.md)): the signal sits
in a band of its own and the receiver recovers carrier and timing itself.

dut2 DAC0 -> dut1 A0, linux-x1, 2026-12-12, Track B `69736a66` on both
boards, the scope probes not verified removed, ADC RC 44, two 3 s captures
a row after one dropped by index, `records/link/qam-cross-linux-x1.jsonl`.

| modulation | DAC RC 57: 197 ksym/s in 227 kHz | DAC RC 67: 224 ksym/s in 257 kHz | DAC RC 57: 263 ksym/s in 303 kHz |
|---|---|---|---|
| BPSK to 64-QAM | 0 errors, 0.20 to 1.18 Mb/s | - | - |
| 256-QAM | 4e-6, then 0 of 9.0e6 | 0 of 1.0e7, 1.79 Mb/s | 1.9e-4 |
| 1024-QAM | 6e-7 and 8e-7 | **0 of 1.3e7, 2.24 Mb/s** | 3.3e-4 |
| 4096-QAM | 2.9e-5 | 1.6e-5, 2.69 Mb/s | 1.3e-3, 3.16 Mb/s |

The error vector is -48 to -49 dB at the first two rates. PAM is the faster
code on this wire (PAM16, 3.16 Mb/s without errors): it carries a symbol on
every DAC sample, and it does not have QAM's 9 dB of peaks to leave room
for. QAM carries more in a hertz, 8.7 b/s/Hz here, and can sit on a carrier.

| what limits it | evidence |
|---|---|
| the staircase's images, folded onto the band by an ADC with no filter before it | in simulation they hold the error vector at -32 dB or worse, and it falls by 18 dB when the two clocks agree. The receiver avoids them by taking one settled ADC sample from each DAC step, which needs 1.25 samples a step |
| steps too large to settle before that sample | at DAC RC 57 the sample can be 11 ticks after the edge. The simulation makes errors there with the DAC's slew limit and none without; on the boards the same rate at two thirds of the swing made 1 error against 7 and 9, and RC 67 made none |
| rare noise samples, probably | a capture of a still DAC has 1.6 codes rms and about 420 samples a second beyond 12 codes. 4096-QAM is the first to notice; that they are its errors is not shown |

### A stored clock correction, with and without tracking

One board's carrier and symbol clock come from one crystal, so the receiver
has a single clock error to find and one loop corrects both. QPSK at 123
kHz, two 20 s captures, the loop stopped after its 41 ms of training and
the clock held at a stored figure:

| clock held at | first error, two captures | bit error rate over 20 s |
|---|---|---|
| nothing stored, 0 ppm | 0.06 and 0.06 s | 0.50 |
| -3.200 ppm, the 15.9-day mean | 4.2 and 4.3 s | 0.11 |
| -3.131 ppm, the mean of an hour earlier | 16.6 and 14.7 s | 8e-6 and 5e-5 |
| tracked (read -3.139 and -3.141) | none | 0 of 1.6e7 |

The stored figure is the pair's, measured the same evening
([hardware.md](hardware.md)). What ends a held run is the timing: the
receiver's settled sample slips a few tenths of a microsecond into the next
DAC step, long before the carrier itself has turned 45 degrees at the small
residual. Every transmission still needs its start for the phase, which no
calibration stores.

A transmitter whose previous run was killed has played a whole run with DAC0
still, every byte accounted for and no underrun. The receiver refuses such a
capture, as it must; the cause is not established.

## Noise on each path

The equalized error at PAM128, in ADC codes rms (0.806 mV):

| path | 250 ksym/s | 500 ksym/s |
|---|---|---|
| one board, DAC0 -> A0, scope probe on DAC0 | 1.42 | 1.50 |
| two boards, DAC0 -> other A0, scope probe on each DAC0 | 1.55-1.58 | 1.77-1.88 |
| one board, DAC1 -> A1, no probe, two channels | 0.91-0.94 | - |

The two directions agree with each other at every point. The cross path
is about 10% noisier than the one-board DAC0 path at 250 k. The DAC1
control is a third quieter than either, but it differs from them in four
ways at once - no probe, the other DAC, the other ADC channel and
two-channel conversion - so nothing here says which of them it is. A
probe on a measured pin is the first suspect (`CLAUDE.md`, a probe moved
another measurement by more than 100 codes).

## Running it

The commands are in the module docstring of `tools/link_capacity.py`;
`tools/link_capacity_plot.py` draws each point's sheet from its `.npz`.
Check the bench's wiring with `tools/cross_wiring_probe.py` first: the
two-board path needs DAC0 of each board on A0 of the other.

## Open

| question | what would answer it |
|---|---|
| how close does a carrier system get to PAM's rate? | many narrow carriers over the whole 0 to 395 kHz (OFDM); not tried |
| the QAM link live, as the PAM link is | the block loop of `host/qam.py` fed from `pam_link.py`'s reader |
| is the DAC0/DAC1 noise gap the probe? | the same ladder with the probes off, then swapped between the DACs |
| how close can a phase-aware decoder get to 1 Msym/s? | the tracker gives each sample's place in its symbol; an equalizer indexed by it, or two interleaved receivers |
| does PAM64-128 hold at 600 k? | the two missing rows |
| how short can the link's delay go over USB? | the transmit ring's runway in time rather than buffers, against the host feed's write gaps; a shorter frame (a wire-format change); the decode compiled |
| a receiver RC for DAC RC 55? | an even ADC RC coprime with 55 inside 1.25-2 samples a symbol, or the loop told how few places its samples visit |
| does steering the receiver's sampling moment to mid-symbol make 1 Msym/s error-free? | a host-driven phase trim of the receiver's ADC timer (firmware, every track): one sample a symbol, each in the settled part, leaves "can miss" at zero up to 1.02 Msym/s |
| how far does a faster receiver or a shorter edge take the live link? | a second receiving board interleaved; or the ladder at a smaller swing, whose slew-limited edge is shorter: the rule DAC RC - edge >= ADC RC predicts the error-free limit |
| how much of an edge sample's 6 ns scatter is the time base and how much the converters? | the same fold on one board, one clock |
