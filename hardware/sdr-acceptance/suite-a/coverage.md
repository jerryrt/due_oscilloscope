# Coverage

The 22 result IDs include V5; the delivery check is separate. See
[problems](problems.md) for what a verdict does not establish. A fixture
exercises the suite and says nothing about a shield's performance.

## What the proof drivers exercise

| Entries | Input to the real verdict path |
|---|---|
| CO-1, CK-1, RX-9 | Disposable CSV and drive-file changes, with delivery validation and the prescribed tuning requests |
| TX-4 | Actual ngspice probe currents in both receive gains and transmit, both pins, including random draws |
| RX-1, RX-3, RX-5, RX-6, RX-10 | Known translating pin waveforms on the measurement grid, including gain, polarity, saturation, excursion and flatness reductions |
| RX-4 | Same analytic signed pin gains plus real ngspice AC and noise analysis, folded bands, random draws and referral |
| RX-7, RX-8 | Known recovery and filter voltages. Real window fits, gain selection, neighbours and limits |
| TX-1, TX-2, TX-3, TX-5, TX-6, TX-7 | Synthetic real RF voltages with known lines. Real spectrum extraction, calibration calls, sweeps and comparisons. These generators ignore trim and share identical spectra across equal stimuli |
| TX-8, V5 | Known inactive waveforms on two ports and constant currents. Named line fits, residual FFT integration and mode comparison, with a separate ngspice current regression |
| PR-1 | Piecewise linear terminal voltages and currents for every sequence. Actual extrema and sliding integrals. Separate ngspice pulse and powered-ramp regressions |
| LK-1 | Extracted TX and RX coefficients, actual ngspice noise, real seeded payloads and receiver. Independent ngspice validation in link_proof.py |

circuit_proof.py also runs the full RX-1 and RX-4 procedures without waveform
substitution. Timing projections, quick screens and grouped-tone
diagnostics are excluded from the full evidence.

## The CK-1 reading

`header.csv` directions are from the Due's side: `out` drives a shield input,
`in` is a shield output into the Due, `inout` is either. Every `out` and `inout`
needs a `clocks.csv` rating, a static control at zero included. A drive source
on a declared `in` contradicts that. A reviewer resolves indirect connections.

## Choices beyond the interface

What each limit simulates is in the [interface](../../../docs/sdr-interface.md)
and the test code. The suite also does this:

- measures with the filter named in `operating_filters` of `results.json`;
  RX-8 adds a LOW comparison where BASE is selected, and RX-9 tries LOW and HIGH;
- scores every transient at two time steps and two record lengths, and withholds
  a verdict when their spread could reverse it;
- in quick mode, runs the first carrier at nominal only, with smaller sweeps.

## Bench plan

Plans only; none has been run. Cabled and terminated, with the owner's approval
before any transmission, at the three carriers, both supply limits and the three
temperatures, holding the unit's 25 °C calibration. Bench samples cannot show
the tolerance extremes. Station R is an HF-capable RTL-SDR with attenuators and
cables, calibrated for gain, response, noise and its own spurs first. Station S
is the second shield, characterised with R first. Check the dynamic range and
frequency coverage of both before relying on them. Costs are in the
[requirements](../../../docs/sdr-requirements.md).

| Limit | Bench procedure |
|---|---|
| RX-1 | S: known tones at ±10 kHz, check tuning and signed frequency at both gains |
| RX-3 | S: −20 dBFS at ±10, 30, 100 kHz; wanted against mirror after the fixed correction, allowing for the source's image |
| RX-4 | 50 Ω terminator, high gain: calibrated noise density in sliding 25 kHz windows, the worst kept |
| RX-5 | S: pin peak against matched peak at ±10 kHz; ramp to full scale; compression and residue at 100 kHz |
| RX-6 | S: the level that is full scale at ±10 kHz, held from ±0.4 to 5 MHz; unreachable tones are design check only |
| RX-7 | S and scope: 10 ms of 0 dBm at 20 kHz, then −20 dBFS at 30 kHz; envelope in each 66.7 µs from 1 to 2 ms |
| RX-8 | scope at FILT: AM tones against the carrier at equal drive, each filter; check source range and probe loading *(check)* |
| RX-9 | S: received offsets across tuning steps, ends included; gaps checked against the synthesizer datasheet |
| RX-10 | S: fixed level from ±10 to 100 kHz, uncorrected pin levels against 10 kHz |
| TX-1 | R: 50 Ω through a pad, wanted line referred to the connector |
| TX-2 | R: freeze the DAC null, LO line against wanted at ±30 kHz |
| TX-3 | R: harmonics and their sidebands to 200 MHz |
| TX-4, CK-1 | design check only |
| TX-5 | R: replicas at multiples of 500 kHz, either side of the offset, to 2 MHz |
| TX-6 | R: sweep to ±100 kHz, raw level against 10 kHz, then corrected level |
| TX-7 | R: ±10 to 100 kHz after correction, mirror against wanted |
| TX-8 | R: each port 10 kHz to 200 MHz in reset, idle and receive; check the receiver's low end *(check)* |
| V5 | ammeter in series, each mode and with modulation |
| CO-1 | quotes for five assembled boards, all fees and connectors |
| PR-1 | scope on the four analog pins through power transitions, ports driven to 0 dBm; current into an unpowered Due *(check cost)*; higher levels design check only |
| LK-1 | below |

## LK-1 on the cabled shields

1. Get the owner's approval to transmit. Cable the two shields through an
   attenuator and verify levels before enabling the source. Measure each
   board's reference error with a counter *(check cost)*. A clock pair that
   cannot be set and verified is `not run`.
2. At 25 °C and 5 V measure each board's TX null, image correction and RX
   correction for each gain, at the declared filter. Hold them through supply
   and temperature changes. Record the ±30 kHz reference levels, mirrors and
   third harmonics, and the noise with the input terminated.
3. Make the waveform with `link_model.symbols_and_pulse`. Set the pad so the
   larger of the A1 and A0 peaks is 0.8 V, unclipped.
4. At each carrier and gain run the four ±30 ppm clock pairs: preamble, 25,000
   symbols, tail. Decode with `link_model.receive`, the first 1,000 symbols
   known. Any bit error fails the case; lost sync is not zero errors.
5. Swap roles where both boards allow it. Do not add model noise to captures.
