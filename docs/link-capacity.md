# Link capacity: bits per second across a DAC -> ADC wire

How fast a Due can send data to an ADC, on one board and from one board
to another, measured by playing a random PAM sequence and decoding the
capture afterwards. It is not a live link: the decode runs on the host,
and the figures say what the analog path carries, not what a firmware
modem would achieve.

| path | symbol rate | best error-free | best with errors | limited by |
|---|---|---|---|---|
| one board, DAC0 -> A0 | 1 Msym/s | PAM64, **6 Mb/s** | PAM128 at 2.2 V, 7 Mb/s at BER 1e-6 | noise, ~1.5 ADC codes |
| two boards, DAC0 -> other A0 | 500 ksym/s | PAM32, **2.5 Mb/s** (one bit error in 8 M the other way) | PAM64, 3 Mb/s at BER 3-4e-5 | the receiver's sample rate |
| two boards | 600 ksym/s | PAM16, 2.4 Mb/s (higher N not run) | | |
| two boards | 662 ksym/s and up | none above PAM4 | | a symbol's only samples land in its edge |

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
the crossing the two-board figures are the one-board figures.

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
| is the DAC0/DAC1 noise gap the probe? | the same ladder with the probes off, then swapped between the DACs |
| how close can a phase-aware decoder get to 1 Msym/s? | the tracker gives each sample's place in its symbol; an equalizer indexed by it, or two interleaved receivers |
| does PAM64-128 hold at 600 k? | the two missing rows |
