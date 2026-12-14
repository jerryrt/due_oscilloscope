# Wireless and optical links for the Due: options

An exploration of adding a transmit/receive daughter board to the Due.
**Nothing here is built or measured.** Prices are search results from
December 2026, ranges and link budgets are estimates, and *(check)* marks a
figure not verified at its source. For the wired DAC -> ADC link, which is
measured, see [link-capacity.md](link-capacity.md); it includes the modem
over the wire that the first step below asks for.

## Where it stands

| point | position |
|---|---|
| Goal | a digital radio link done the SDR way, over the air, with **the Due's DAC and ADC in the signal path** and the DSP on the host |
| Cost | at most 20 USD a unit: parts and PCB, without antenna, shipping, tax or assembly. Whether it also binds the prototype is open |
| First step, no parts | a modem over the DAC -> ADC wire on a digital IF |
| Across a room | a 27 MHz board of one's own, licence-free |
| Across buildings, SDR | a 915 MHz hopping design, below; or an amateur licence |
| Across buildings, data only | a LoRa module |

## What the Due allows

| limit | consequence |
|---|---|
| One ADC: about 886 ksps on one channel, about 520 ksps each on two | usable signal below about 443 kHz on one channel |
| One DAC core feeding two outputs | two channels share the rate, and the second updates one trigger period late |
| Two ADC channels are sampled about 0.95 us apart | analog I/Q has a phase error that grows with frequency; the host can correct it |
| DAC output 0.55 to 2.75 V, little drive | bias, buffer and filter outside the board |
| No pin protection | clamp anything that comes from an antenna or a coil |

USB is not a limit at these rates ([usb.md](usb.md)).

## Avoiding analog I/Q

One DAC channel and one ADC channel, with I and Q computed on the host, have
no skew and no gain or phase balance to calibrate. The price is that a single
mixer sends two copies of the signal and responds to an image.

| remedy | where it applies |
|---|---|
| Offset the receive oscillator so the two copies land at different frequencies in the ADC's range | cabled, and low-power over the air |
| Filter the image at RF | a low intermediate frequency makes this impractical: the image is only twice the IF away |
| Use analog I/Q and correct the skew on the host | when one copy must not be transmitted. Receive skew is measured once; transmit skew is exactly one trigger period |

## 27 MHz, across a room

US limit: 10,000 uV/m at 3 m over 26.96 to 27.28 MHz
([47 CFR 15.227](https://www.law.cornell.edu/cfr/text/47/15.227)), about
30 uW radiated. The Canadian limit is not confirmed *(check)*.

| item | value |
|---|---|
| DAC | 75 kHz centre, 100 kHz wide |
| Transmit oscillator | 27.120 MHz; copies at 26.995-27.095 and 27.145-27.245 MHz |
| Receive oscillator | 26.920 MHz; copies at 125 and 275 kHz |
| Oscillator | Si5351 (reaches 200 MHz at most) |
| Mixer | analog switch or SA612 class *(check availability)* |
| Filters | low-pass on transmit for harmonics; bandpass and adjustable gain on receive |
| Antenna | 10 to 20 cm tuned loop at each end |

The band is shared with CB, remote controls and industrial equipment, and
the receive image is open to whatever is there.

## 915 MHz with hopping, across buildings

A radio module serves **only as the hopping local oscillator**.

```
TX: host -> DAC0 -> low-pass -> mixer -> 915 filter -> amplifier -> antenna
                                  ^ carrier from an Si4463 module
RX: antenna -> 915 filter -> low-noise amp -> mixer -> low-pass, gain -> A0 -> host
                                                ^ carrier from a second Si4463
```

| block | choice |
|---|---|
| Oscillator | Si4463 module sending an unmodulated carrier, retuned over SPI |
| Mixer | RF Schottky diodes or a small mixer chip |
| Filters | 915 MHz SAW |
| Signal | QPSK, 125 kHz IF, 100 kHz wide; receive oscillator 200 kHz away |
| Antenna | about 8 cm |

[47 CFR 15.247](https://www.law.cornell.edu/cfr/text/47/15.247): two copies
spanning about 350 kHz need at least 25 hop channels, and allow 0.25 W.

Estimate at 300 m with 10 mW, 25 dB of building loss and simple antennas:
about 17 dB of signal above noise.

| order | step | hardware |
|---|---|---|
| 1 | modem over the wire | none |
| 2 | carrier cleanliness, level, offset between two modules, hop time | two Si4463 modules |
| 3 | mixer link, cabled with attenuators | separate small boards, or a first PCB |
| 4 | antennas, then hopping | own PCB |

No ready module was found that covers the mixer, filter and amplifier chain
with analog access.

**Open:** whether the module's carrier is good enough, the price of the
mixer, filters and amplifiers, and the layout.

| other oscillator | note |
|---|---|
| [LMX2571](https://www.lcsc.com/product-detail/clock-generators-plls-frequency-synthesizers_texas-instruments-lmx2571njkt_C2651215.html) | about 5.44 to 17 USD by seller; the step up if the Si4463 is not clean enough. Range *(check)* |
| [ADF4351](https://www.lcsc.com/product-detail/C654681.html) | about 14 to 16 USD for the chip |

Transceiver chips do not meet the requirement that the DAC and ADC carry the
signal. For reference: the CC1200 exposes receive I/Q in registers and takes
streamed frequency values on transmit, not arbitrary I/Q *(check against the
TI user guide)*; the AT86RF215's I/Q is an LVDS link meant for an FPGA.

## Range and bandwidth

| fact | note |
|---|---|
| 100 times less bandwidth is worth 20 dB | and costs 100 times the data rate |
| Fixed narrow signal at 902-928 MHz, licence-free | about 0.75 mW ([15.249](https://www.law.cornell.edu/cfr/text/47/15.249)) |
| Narrow and strong | needs hopping, or an amateur licence |
| Higher carrier | smaller antennas; larger frequency offset, harder mixer and layout |
| Oscillator error of 1 ppm | 28 Hz at 28 MHz, 915 Hz at 915 MHz |
| No frequency is free to use because it sounds empty | licence-free and amateur bands only |

With an amateur licence, about 1 W and 1 kHz at 28 MHz keeps the 27 MHz
circuit, but the unwanted copy must then be filtered before transmission. In
Canada, building a transmitter is believed to need the Advanced
qualification *(check)*.

## Existing protocols

None needs an RF front end of one's own: a radio chip does it better and
cheaper than the Due's converters can.

| protocol | use | board, USD | note |
|---|---|---|---|
| LoRa / LoRaWAN | SX1262 module | 13-14 | one radio is not a gateway |
| TPMS, receive | CC1101 module | about 8 | |
| 802.15.4 sub-GHz | AT86RF212B | about 12 | chip-level RF layout |
| SiK / RFD900 | Si4463 module, or buy a SiK pair (about 59 up) | 9-14 | hopping and framing to port |
| APRS | [DRA818V](https://www.tindie.com/products/dorji_com/ham-amateur-radio-module-dra818v/) with DAC/ADC audio | 15-19 | amateur licence; own transmit supply |
| AIS, receive | Si4463, own VHF matching, as in [dAISy](https://github.com/astuder/dAISy) | 12-20 | transmitting needs certified equipment |
| DMR / M17 | ADF7021 or CC1200 | unclear | the ADF7021 module alone is 20-26 |
| NOAA APT | **gone** | - | its three satellites were retired in 2025 |

Meteor-M LRPT remains on 137 MHz; an RTL-SDR dongle (about 35-40 USD)
receives it and most of the above without the Due.

## Other media

None of these reaches across buildings without a cable or a clear view.

| medium | reach | note |
|---|---|---|
| Plastic optical fibre | tens of metres | DAC -> LED -> fibre -> photodiode -> ADC; loss about 0.15-0.2 dB/m *(check)* |
| Open-air light | room; further with lenses | line of sight |
| Coupled coils, 125-300 kHz | about a metre or two *(check)* | a loosely coupled transformer; no mixer. Check [15.209](https://www.law.cornell.edu/cfr/text/47/15.209) |
| Ultrasound, 40 kHz | metres | 1-2 kHz wide; strong echoes |

Optical parts: [IF-E97](https://www.digikey.com/en/products/detail/industrial-fiber-optics/IF-E97/272338)
LED (about 8 USD) and [IF-D91](https://www.digipart.com/part/IF-D91)
photodiode (about 2 to 10 USD), both clamping onto 1 mm fibre. No ready
analog module under budget was found. Optical-audio (TOSLINK) receivers
output only ones and zeros; their cable is usable fibre.
