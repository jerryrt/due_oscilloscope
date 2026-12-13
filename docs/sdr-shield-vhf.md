# VHF/UHF SDR shield: what is known and decided

A second shield beside [the HF one](sdr-shield.md), for 2 m and 70 cm. It uses
an I/Q demodulator and modulator chip pair and a PLL synthesizer, because the
HF design (Si5351, divide-by-4, analog switches) cannot run above about 30 MHz.
The Due converts and streams; the host does all the DSP. **Nothing is
designed, simulated or built.** Prices are DigiKey pages at quantity one,
December 2026. *(check)* marks a figure not verified at its source; the
datasheets of the ADI chips could not be opened, so every chip figure that
comes from a third-party mirror says so.

## 1. Where it stands

| point | position |
|---|---|
| Coverage | 130 to 175 MHz and 420 to 450 MHz are realistic. Continuous 50 MHz to 1.1 GHz is plausible with a 1 x LO chip and one synthesizer; below about 100 MHz filtering gets hard |
| Signal | analog I/Q on the same pins as the HF shield: RX I on A1, RX Q on A0, TX I on DAC0, TX Q on DAC1 |
| Order | receive first, then transmit; an RTL-SDR cross-checks the receiver |
| Duplex | half duplex is acceptable |
| Scope | **decided (owner)**: as in this table, receive and transmit both. It is a requirement at the design stage, and a design review takes it as given. Ordering, building and transmitting each still need the owner's word (rules: section 7) |
| Stacking | the HF and VHF/UHF shields use the same pins, so they are swapped, not stacked |
| Not decided | the coverage, the parts, the band filters, the budget |

## 2. Chips

| chip | role | RF range | LO | price | stock | note |
|---|---|---|---|---|---|---|
| LTC5584 | I/Q demodulator | 30 MHz to 1.4 GHz | 1 x | 19.31 | 149 | outputs at VCC minus 1.5 V common mode with 100 ohm pull-ups, 530 MHz bandwidth, user trim of IIP2 and DC offset (+-20 mV); 5 V; the values are from third-party datasheet mirrors *(check)* |
| ADL5387 | I/Q demodulator | 30 MHz to 2 GHz | 2 x, 60 MHz to 4 GHz | 17.96 | 0 | 5 V, 180 mA, noise figure 16.5 dB; 2 Vpp differential output into 200 ohm |
| LT5517 | I/Q demodulator | 40 to 900 MHz | 2 x | not found | | lifecycle not read |
| ADRF6850 | demodulator with PLL and VCO | 100 MHz to 1 GHz | on chip | 33.52 | 78 | 3.3 V, 350 mA, 56-pin; 16-week lead |
| ADL5385 | I/Q modulator | 50 MHz to 2.2 GHz | LO multiple not read | 17.26 | 1,264 | 5 V |
| ADRF6755 | modulator with PLL and VCO | 100 MHz to 2.4 GHz | on chip | 27.31 | 144 | 380 mA; 52-week lead beyond stock |
| LTC5598 | I/Q modulator | 5 MHz to 1.6 GHz | | | | listed last-time-buy *(check)* |

| synthesizer | range | price | stock | note |
|---|---|---|---|---|
| LMX2571 | 10 MHz to 1.344 GHz, two outputs | 16.42 | 30 | 3.3 V; fits a 1 x LO design |
| ADF4351 | 35 MHz to 4.4 GHz *(check)* | 25.16 | 0 | modules are sold at about 23 to 60 USD, search results only; needed for a 2 x LO to 2.2 GHz |
| MAX2870 | | 23.31 | 0 | |

A 1 x LO chip with one synthesizer (LTC5584 receive, ADL5385 transmit, LMX2571)
is the simplest path. The chips alone come to about 53 USD at quantity one, and
about 36 for receive only, before the LNA, filters, regulators and a four-layer
board, so the 20 USD of [rf-link.md](rf-link.md) does not apply to this shield.

## 3. Signal chain

```mermaid
flowchart LR
  A[RX SMA] --> P[Clamp and limiter] --> F[Band filter] --> L[LNA] --> D[LTC5584]
  S[LMX2571] --> D
  S --> M[ADL5385]
  D --> R[Differential to single-ended, anti-alias] --> C[A1 I, A0 Q]
  T[DAC0 I, DAC1 Q] --> V[Level shift, filter] --> M --> H[TX low-pass] --> X[Pad] --> B[TX SMA]
```

| block | requirement |
|---|---|
| Supply | 5 V parts, so a 5 V rail from the Due's 5 V pin plus 3.3 V for the synthesizer and the Due-side logic; the demodulator draws about 180 mA *(check)* |
| Receive output | the outputs sit near 3.5 V common mode on a 5 V supply, so a differential amplifier must shift and scale them into the 0 to 3.3 V window of the ADC |
| Transmit input | the DAC swings 0.55 to 2.75 V, so a level shift or differential driver matches it to the modulator's common mode, which was not read |
| LO | drive differentially and filter the synthesizer's harmonics; they would otherwise reach the mixer |
| Protection | clamps and a limiter on the RX input; the Due's pins have none |
| Synthesizer control | SPI, not I2C, at 3.3 V logic *(check levels)* |

## 4. Direct-conversion problems

| problem | remedy |
|---|---|
| DC offset and LO self-mixing | put the signal 10 to 20 kHz off the LO; the host removes DC from I and Q; the LTC5584 has trim pins |
| I/Q imbalance and the 0.95 us ADC skew | host correction per frequency, as for HF |
| 1/f noise | a real limit for narrow modes; not quantified |
| LO leakage into the antenna | shield the synthesizer, switch RX and TX rather than running both |
| Narrow window | about 500 kHz, enough for FM voice, SSTV and 9600 baud |

## 5. Board

| point | position |
|---|---|
| Layers | four. A 50 ohm line on 1.6 mm two-layer FR4 is about 3 mm wide; a four-layer stackup with a 0.2 mm dielectric gives about 0.2 to 0.4 mm lines over a solid ground *(calculated, to be checked in the manufacturer's calculator)* |
| Manufacturer data | JLCPCB offers four-layer stackups with controlled impedance, tolerance 10% standard, and a 0.09 mm minimum trace and space |
| Layout | synthesizer and mixer on separate shielded areas with stitched vias, an edge-launch SMA, and the digital part on the rest of the Due footprint |
| Prior art | no open ADF4351 + I/Q hobby board was found to copy; the nearest open design is HackRF, a four-layer KiCad board, and the vendors' circuit notes for the ADF4351 with I/Q modulators |

## 6. Use case: the JAMX01 amateur satellite

| item | value |
|---|---|
| Object | JAMX01, NORAD 100470 (CelesTrak lists it with that number; the other number seen, 98248, does not resolve there) |
| Orbit | about 533 km high, period about 95 minutes, inclination 97.5 degrees |
| Modes | analog SSTV in the Robot 36 format and a 9600 baud BPSK beacon |
| Frequencies | the coordination record puts SSTV and the beacon on 435.075 MHz and an FM digipeater on 435.175 MHz; observers report Robot 36 SSTV on 435.175 MHz, so the satellite may fly a different plan from the coordinated one *(check with an observation)* |
| Doppler | about +-10.2 kHz at 435 MHz, about 20.3 kHz peak to peak, changing at most 145 Hz per second near zenith; a pass lasts about 12 minutes |
| Decode, SSTV | FM demodulation on the host, then QSSTV or MMSSTV |
| Decode, BPSK | no JAMX01 definition in gr-satellites; its own frame details are secondary information *(check)* |
| Pass times | from the orbit data for the observer's position, for example with Gpredict |

The 435 MHz amateur-satellite band has no licence-exempt path for
transmitting. Receiving needs no licence.

## 7. Rules

| item | position |
|---|---|
| Receiving | no licence; the Radiocommunication Act limits using or disclosing intercepted non-broadcast content, and whether public amateur satellite data counts is not settled *(check)* |
| Transmitting above 30 MHz | Basic qualification, up to 250 W DC input |
| Building a transmitter | RIC-3 section 4.5: Basic may assemble only commercially available kits of professional design; Advanced may build and operate transmitting equipment. A homebuilt transmit side needs Advanced; a receive-only shield does not |
| Licence-free | RSS-210 has narrow allocations such as 40.66 to 40.70 MHz, 216 to 217 MHz and 902 to 928 MHz; none was found suitable for a 2 m or 70 cm data link *(check)* |

## 8. Tests

| step | test | needs |
|---|---|---|
| 1 | SPICE of the baseband interfaces | |
| 2 | Baseband I/Q and DC offset | bench oscilloscope; it cannot see the carrier |
| 3 | LO leakage, harmonics and spurs | RTL-SDR V4 behind 20 to 30 dB of attenuation |
| 4 | Gain and phase calibration, image rejection at 435 MHz | ADALM-PLUTO as source, 325 to 3800 MHz as shipped |
| 5 | JAMX01 on the air | the RTL-SDR first, then the shield |

## 9. Cheaper alternatives

No integrated I/Q chip found is cheaper than the pair in section 2: the AD8348
(50 MHz to 1 GHz) is 18.69 USD at quantity one with no stock or lifecycle read,
and the ADL5382 is 17.96 USD, with about 17 to 19 USD as the floor for one chip.
SA612 and NE602 mixers are obsolete with no stock on DigiKey. The cheap routes
below are for 2 m only.

| route | idea | cost | status |
|---|---|---|---|
| **Converter in front of the HF shield** | a small board converts 144 to 146 MHz to an IF near 28 MHz and back, so the HF shield's I/Q chain does the work; LO from the Si5351 near 116 MHz | about 35 to 50 USD, of which two ADE-1 mixers are 13.46 USD (listing price, stock unconfirmed) | prior 144 to 28 MHz designs exist, none with published noise or spur figures |
| Direct I/Q with two passive mixers | the Si5351 gives a 90 degree pair at the carrier; the phase step is a quarter of the VCO period, so a VCO that makes the offset equal the output divider (870 MHz for 145 MHz with a divider of 6) gives exact quadrature; the mixers feed the same baseband amplifiers | two mixers per direction, about 27 USD for four | not simulated; image rejection depends on mixer match |
| RTL-SDR for receive, a module for transmit | the RTL-SDR V4L is 37.95 USD; SA818/SA868 modules (about 12 to 15 USD, search results only) transmit FM audio on 2 m or 70 cm | about 50 to 53 USD | no I/Q through the Due |

**The converter, in detail**

| point | finding |
|---|---|
| Image | with a 28 MHz IF and a 116 MHz LO the image of 145 MHz is 88 MHz, 56 MHz away; a three-section band-pass about 6 MHz wide gives about 76 dB ideal, so assume 40 to 55 dB with homemade parts *(calculated)* |
| Image band | 88 MHz is the bottom of the FM broadcast band, a strong neighbour |
| Si5351 | the HF LOs at 4 x 28.0 MHz stay at the 112.5 MHz limit, so the IF is held near 28.0 MHz and the converter LO (116 to 118 MHz) does the tuning; it is then the only output above 112.5 MHz |
| HF shield corner | 28 MHz is 93% of its top, where the switch window is about 8.9 ns, the corner already flagged in section 6 of the HF document |
| Lower IF | at 14 MHz the window is 17.9 ns and the HF shield is relaxed, but the image is only 28 MHz away (30 to 40 dB practical) and falls at 116 MHz in the airband |
| LO drive | the ADE-1 wants +7 dBm; a Si5351 output at 6 to 8 mA may reach it but the level at 116 MHz was not measured |
| Transmit | 0 dBm into an ADE-1 leaves about -8 to -10 dBm after the filter; radiating needs a licence and a power amplifier |
| T/R | the HF shield has separate RX and TX ports, so two mixers are simpler than one mixer with switches; a small relay is the plain way to switch the antenna |
| 70 cm | an IF of 28 MHz needs an LO near 407 MHz. A Si5351 third harmonic at about 135.7 MHz fits the output limit but costs an estimated 15 to 25 dB of conversion loss *(unverified)*; an ADF4351 module is about 23 USD or more *(search results only)*. Leave 70 cm out of a first version |

## 10. Open

| item | to decide or set |
|---|---|
| Datasheets | read the ADI and TI datasheets of the chosen chips: common mode, LO level, bandwidth to DC, carrier and sideband suppression |
| Coverage | the two amateur bands or the continuous range |
| Parts | band filters, LNA and SAW filters were not researched; stock on the ADF4351 and ADL5387 was zero |
| Budget | well above the 20 USD of the HF shield |
| Satellite plan | an on-air observation to settle the 435.075 and 435.175 MHz question |
