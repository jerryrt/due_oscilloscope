# HF SDR shield: what is known and decided

A shield that turns the Due into a narrowband I/Q transceiver for HF. The Due
converts and streams; the host does all the DSP. **Nothing is designed,
simulated or built.** Prices and ranges come from searches and from memory;
*(check)* marks a figure not verified at its source. Other link designs are in
[rf-link.md](rf-link.md).

## 1. Where it stands

| point | position |
|---|---|
| Band | HF only, 100 kHz to 30 MHz. VHF is out (section 4) |
| Signal | analog I/Q on the Due's two ADC channels and two DAC outputs, corrected on the host |
| Transmit | about 0 dBm: a cable from TX to RX through attenuation, or a low-power over-the-air test in a permitted band |
| Clock | 90 MHz, the project default, chosen for this shield ([hardware.md](hardware.md)) |
| Connectors | SMA, one RX and one TX |
| Host | a PC, or a Raspberry Pi class computer for a standalone box (section 9) |
| Not decided | cost target, parts list, noise and image-rejection targets |

## 2. What the project already gives

| item | state |
|---|---|
| Streaming | ADC capture and host-fed DAC playback at once, by DMA, on the native port ([architecture.md](architecture.md), [usb.md](usb.md)). USB speed is not a limit here |
| Host | Python daemon owning the ports, numpy DSP, clients over TCP ([daemon-api.md](daemon-api.md)) |
| ADC, two channels | 523,255 samples/s each ([afe.md](afe.md) section 4) |
| DAC | one converter behind two outputs; about 0.58 to 2.77 V ([hardware.md](hardware.md)) |
| PCB tools | KiCad 10, the checks in `hardware/pcbkit`, the Due V03 mating geometry |

**New work:** an I2C driver for the synthesizer (none exists), tuning commands
on the control channel, and two-channel playback with two-channel capture, to
be confirmed on a board. Tracks A, B and C stay level.

## 3. How one stage reaches HF

| fact | consequence |
|---|---|
| A switch mixer needs two clocks 90 degrees apart, made by dividing a clock by four | the synthesizer runs at four times the carrier: 120 MHz for 30 MHz, within the Si5351's reach (about 200 MHz) |
| The wanted signal and its mirror image sit either side of the LO | with I and Q the host separates them by arithmetic, so no filter has to; the LO is set 10 to 20 kHz off the signal |
| The mixer also responds near three and five times the LO: about -9.5 dB and -14 dB for a four-phase sampler, from the Fourier series, not measured | for a carrier below 10 MHz, 3 x the carrier is inside the 30 MHz low-pass passband, so a fixed low-pass cannot remove it; per-band filters are needed |
| LO leakage sits in the middle of the band | the reason for the 10 to 20 kHz offset |
| Image rejection is only as good as the match of I and Q | gain, phase and the ADC's 0.95 us skew are measured and corrected on the host |

## 4. Why not VHF on this board

At 145 MHz four times the carrier is 580 MHz, beyond the Si5351 and the
divider. A second mixer then needs a 10.7 MHz IF, and the mirror image is 21.4
MHz away with no I and Q to remove it.

| option | mixers on VHF | mirror image removed by | finding |
|---|---|---|---|
| Two stages: I/Q at 10.7 MHz, then a passive mixer (ADE-1) | 2 stages | band-pass filters | the filters are the hardest part, roughly 8 to 12 for 50 to 170 MHz *(check)* |
| One passive mixer, LO beside the carrier | 1 | nothing | no I/Q; both sidebands transmitted |
| Two passive mixers with a 90 degree LO pair | 2 | host arithmetic | the Si5351 can phase two outputs from about 4.7 MHz up; the top end needs checking *(check)* |

An SDR chip such as the LMS7002M does it in one stage with a multi-GHz
oscillator divided down, which a Si5351 board cannot copy. Below 30 MHz that
chip keeps its LO at 30 MHz and shifts the signal digitally, which needs an ADC
that captures tens of MHz; the Due's does not.

The VHF/UHF design is a separate shield: [sdr-shield-vhf.md](sdr-shield-vhf.md).

## 5. Signal chain

| signal | Due pin | note |
|---|---|---|
| RX I | A1 | converted first: it is the lower ADC channel |
| RX Q | A0 | about 0.95 us after I |
| TX I | DAC0 | |
| TX Q | DAC1 | updates one trigger period after I |
| Synthesizer | D20, D21 (TWI1; silk SDA, SCL) | the only edge signals with on-board pull-ups, 1.5 kOhm to 3V3 *(check)*. The AFE shield uses the other pair, SDA1 and SCL1 (TWI0), so the buses do not collide |

The AFE shield uses A0, A1 and DAC0 too, so the two shields do not stack.

```
RX: SMA - protection - 30 MHz low-pass - quadrature switch - amplifier,
    anti-alias filter - A1, A0

TX: DAC0, DAC1 - reconstruction filter - buffer and inverter - quadrature switch
    - 30 MHz low-pass - SMA

LO: Si5351 - CLK0 - divide by 4 - RX switch
           - CLK1 - divide by 4 - TX switch
           - CLK2 - spare, to a header
```

| block | requirement | candidate part |
|---|---|---|
| Synthesizer | I2C, under 1 Hz steps, own crystal. Output 2.5 kHz to 200 MHz, but only two different frequencies above 112.5 MHz at once: a 120 MHz LO for a 30 MHz carrier uses both (RX and TX), so the spare output stays at or below 112.5 MHz. An external reference needs the Si5351C | Si5351A |
| Quadrature clocks | divide-by-4 flip-flops; 400 kHz to 120 MHz. The part is rated 150 MHz up to 85 C but only 100 MHz up to 125 C. Output skew is up to 1 ns, which is 10.8 degrees at 30 MHz and limits image rejection to about 20 dB before correction, so the 90 degrees is corrected on the host | 74LVC74, one per direction |
| Mixers | 3.3 V dual 4:1 analog switch (Tayloe) | SN74CBTLV3253, or the SN74CB3Q3253 (500 MHz bandwidth stated, 4 ohm, 13 pF on-capacitance, charge-pump gate drive that may add charge injection; simulate both) |
| RX amplifier | low noise, rail to rail, centred at mid-supply, at least second-order low-pass | TLV9062 is the cheapest candidate, but its 10 MHz gain-bandwidth leaves about 316 kHz per 30 dB stage, thin against the 130 kHz low-pass plan; use more stages of lower gain, or the 3PEAK TPH2502 (120 MHz) if it falls short; the AD8656 is the expensive option |
| TX drive | all four phases (I, Q and their inverses), DC-coupled so DAC codes can null the carrier; at least 5 kOhm and at most 50 pF on each DAC pin *(check, SAM3X datasheet)* | op-amps, open |
| RF filters | 5th-order low-pass, C0G capacitors, one each way | |
| Supply | own low-noise 3.3 V regulator from the Due's 5 V pin | open |
| ADC pin protection | series resistor and clamps; safe with the shield powered and the Due not | |
| Connectors | SMA female, 50 ohm, right-angle through-hole at the board edge | |

RX and TX have separate clock outputs, so they tune independently and a
loopback shows a frequency offset.

**Receive levels, from calculation only**
(`hardware/sdr-shield/budget/level_budget.py`, 25 kHz band, TLV9062 noise from
its vendor model; filter loss left out, so a board is worse):

| gain | noise floor | strongest signal | loopback attenuation for 0 dBm with 10 dB to spare |
|---|---|---|---|
| 30 dB | -93 dBm | -15 dBm | 25 dB |
| 60 dB | -104 dBm | -45 dBm | 55 dB |
| 80 dB | -104 dBm | -65 dBm | 75 dB |

| finding | consequence |
|---|---|
| Above about 60 dB the first amplifier's noise sets the floor, not the ADC's | more gain only lowers the overload point; a lower floor needs a quieter first amplifier |
| Man-made noise at 13.56 MHz is near -85 dBm in a city and -109 dBm at a quiet rural site, with a lossless antenna *(ITU-R P.372 coefficients from memory, check)* | 60 dB is enough in a city; a small or lossy antenna, or a quiet site, may want the quieter amplifier |

**Proposed:** two gain settings, 30 and 60 dB, from two stages of about 30 dB
with one bypassed, and a fourth-order low-pass near 130 kHz against the 523 ksps
ADC. On transmit, each DAC drives one follower and one inverter around
mid-supply, giving four phases, and a single tone through the switch should come
out near 0 dBm after headroom for the carrier null. Both are checked in SPICE
before layout.

## 6. Mixer chips considered

| chip | contents | range | LO | finding |
|---|---|---|---|---|
| SN74CBTLV3253 | dual 4:1 switch | bandwidth and charge injection are not specified; to be proven | 4 x | RX and TX; 0.77 USD at quantity one; chosen. Its enable and disable times (1 to 5.5 ns) take a large part of the 8.3 ns phase window at 30 MHz, so the top of the band is the corner to simulate and test first |
| AD8333 | two I/Q demodulators | DC to 50 MHz | 4 x *(check)* | RX only; current outputs and dual supplies *(check)*; about 10.67 USD in one listing |
| ADL5387 | I/Q demodulator | 30 MHz to 2 GHz | 2 x | no low HF; the Si5351 limits it to about 100 MHz |
| LTC5598 | I/Q modulator | 5 MHz to 1.6 GHz | | listed last-time-buy |
| LT5517 | I/Q demodulator | 40 to 900 MHz | 2 x | no HF |

No single chip was found that gives receive and transmit over the whole of HF.

## 7. Related devices

| device | transmit | HF | where demodulation happens | note |
|---|---|---|---|---|
| This shield | yes, about 0 dBm | yes | PC or Pi | I/Q split in analog, corrected on the host |
| RTL-SDR Blog V4 (R828D + RTL2832U) | no | yes, by an upconverter | PC | 8-bit; I/Q made digitally after a fast ADC; the instrument to check our transmitter against |
| RTL-SDR clones (R820T2 + RTL2832U) | no | not without direct sampling or an upconverter | PC | tuner starts near 24 MHz; DVB-T demodulation inside, no ATSC |
| ADALM-PLUTO | yes | no | PC | 12-bit; 325 to 3800 MHz as shipped, 70 MHz up with an unguaranteed setting; 20 MHz wide, held back by USB 2.0 |
| LimeSDR (LMS7002M) | yes | yes, below 30 MHz by a digital shift | PC | one analog stage with a multi-GHz oscillator divided down; LO floor 30 MHz; board matching is weak on HF, and the Mini is specified from 10 MHz *(check)* |
| uBitx v6 | yes, about 10 W | 3 to 30 MHz | in the radio, analog | double-conversion superheterodyne with a Si5351 and an Arduino; about 209 USD *(check)*; no AGC, and its transmit distortion needs oscillator calibration |
| Xiegu G7250 | yes, 100 W | 0.5 to 30 MHz and 50 to 54 MHz | in the radio | split-design SDR with a 7-inch touchscreen and a built-in tuner; firmware 2.0.1 is reported to add FT8, RTTY, PSK31/63/125 and SSTV, with an ADIF log on a microSD card and digital power held to 80% *(check, firmware notes not confirmed)* |
| QRP Labs QDX | yes, a few watts | amateur bands | PC, over USB audio | digital modes only *(check)* |
| CB radio | yes, 4 W AM | 27 MHz | in the radio | licence-free voice; not for a homebuilt transmitter |

A commercial radio of 4 W or more is +36 dBm or higher: it needs attenuation
rated for that power on any cable to the RX (section 9).

## 8. What to test with it

| signal | where | software | note |
|---|---|---|---|
| Tone, then a QPSK or QAM link, cabled | the board's own TX to RX through the attenuation in section 5 | host tools; `host/qam.py` is the modem | image rejection, carrier null, skew |
| FT8 | 7.074, 14.074 MHz | WSJT-X | loopback first, then off the air |
| WSPR | 7.0386, 14.0956 MHz dial | WSJT-X | weak beacons: a sensitivity test |
| Time-signal stations | check which still operate | | the Canadian shortwave station CHU is announced as ended on 22 June 2026 *(check)* |
| PSK31, RTTY, Morse | amateur bands | fldigi | |
| SSTV | amateur bands, near 14.230 MHz *(check)* | QSSTV, MMSSTV | a picture sent over audio; slant and ghosting in the image show frequency and timing error directly |
| FreeDV | near 14.236 and 7.177 MHz *(check)* | FreeDV | digital voice; loopback over a cable needs no licence |
| DRM | broadcast bands | Dream | needs a strong signal and a schedule *(check)* |

| mode | how it works | width | note |
|---|---|---|---|
| FT8 | 8-tone shift keying in 15 s slots, about 13 characters a message | about 50 Hz | decodes far below the noise; needs the PC clock within about a second |
| RTTY | two-tone shift keying, 45.45 baud, 170 Hz shift, 5-bit code | about 250 Hz | contests |
| PSK31, 63, 125 | phase-shift keying at 31.25, 62.5 and 125 baud | about 31 to 125 Hz | keyboard chat |
| SSTV | each image line sent as audio pitch: Robot 36 in about 36 s, Martin and Scottie in about 2 minutes | about 2.5 kHz | |
| WSPR | beacons in 2-minute slots | about 6 Hz | |

**Frequency accuracy.** A 25 MHz crystal that is off by 10 ppm puts a 14 MHz
carrier about 140 Hz away *(check the crystal's specification)*. On receive that
moves the signal within the audio window. On transmit it puts the station off
frequency, and FT8 is only 50 Hz wide, so the synthesizer needs a measured
correction, for example against the RTL-SDR V4's temperature-compensated
oscillator, or a time-signal station that still operates.

An RTL-SDR V4 on the TX cable shows the transmitted signal, its image, leftover
carrier and harmonics, and needs no licence.

| need | note |
|---|---|
| Host software | tuning, demodulation, and audio into a virtual sound card for the decoders |
| Antenna for receive | needs static protection at the RX input |
| Band filter | a strong local station or the 3 x LO response can swamp weak signals |

## 9. Rules

| item | position |
|---|---|
| Receiving | no licence |
| Transmitting in the amateur bands below 30 MHz in Canada | Basic qualification with Honours (80% or more) |
| Building a transmitter in Canada | RIC-3 section 4.5: Basic, with or without Honours, may build and operate all station equipment except home-made transmitters, and may only assemble commercially available transmitter kits of professional design. Advanced may build and operate transmitting equipment. A homebuilt shield on the air in the amateur bands needs Advanced |
| Licence-free transmitting | RSS-210: 6.765 to 6.795 MHz at 15.5 mV/m at 30 m, 13.553 to 13.567 MHz at 15.848 mV/m at 30 m, with much lower limits outside the band. 27 MHz has only a one-way remote-control provision, not a 100 kHz data link. Limits are from Issue 10A1; Issue 11 is current *(check)*. No exemption for homebuilt equipment was found |
| Cabled | nothing is radiated, so no licence for a cable test |
| Commercial radios | a 4 W CB or 10 W amateur set is +36 to +40 dBm: it needs 50 to 60 dB of attenuation rated for that power, and must not be keyed into the RX |
| Over the air | a filter for each radiated band, since the transmitter also sends 3 x and 5 x the LO |

## 10. A test link by light

A plastic fibre, an LED and a photodiode can carry I/Q built on the host on a
carrier near 100 kHz, from one DAC channel to one ADC channel with nothing
analog to balance. It gives two boards isolated grounds and independent
clocks.

| option | analog signal? | note |
|---|---|---|
| Linear optocoupler HCNR201 | yes, DC to over 1 MHz | about 3.30 USD at 42 or more *(check)*; light stays inside the package, so it isolates and is not a link over distance |
| IF-E97 LED + IF-D91 photodiode on plastic fibre | yes, with own op-amps | tens of metres; see [rf-link.md](rf-link.md) |
| HFBR-14xx transmitter + HFBR-2416 receiver on multimode glass | likely: analog receiver *(check low-frequency response)* | longer reach, connectorized cables |
| SFP, 1x9 multimode, 100 Mbit plastic transceivers, TOSLINK | no *(check)* | made for digital data |

No cheap part with an LED and a photodiode for analog use in one package was
found, other than the optocoupler.

## 11. A standalone radio

**The Due cannot be the standalone radio.** Demodulating on the Cortex-M3 would
have the CPU read the sample stream, against invariants 1 and 2 of the project.
A standalone box moves the host in:

| path | what | project rules |
|---|---|---|
| Due and shield with a Raspberry Pi class computer | the Pi runs the daemon, DSP, display and sound; the daemon already serves clients over TCP | kept |
| A faster microcontroller doing converters and DSP | a new target, like the H7-TOOL one | kept, as a separate target |
| Analog demodulation as the uBitx does | | abandons I/Q |

For the Pi path, to check first: byte conservation over its USB port with the
existing board tests (no ARM host has been measured), a real-time priority
limit for the stream, CPU load of the DSP, and Qt for 64-bit ARM. The daemon
binds all interfaces without authentication, so the Pi stays off untrusted
networks. A radio also needs audio output, a microphone input, controls, a
transmit/receive switch, and for useful power an amplifier with per-band
filters.

## 12. Firmware and host

| item | requirement |
|---|---|
| Transport | the existing DMA path; the CPU never touches samples. Not `SerialUSB` |
| RX rate | 48 k to 520 k complex samples/s |
| TX rate | 48 k to 250 k complex samples/s. **Not yet measured:** independent host-fed data on DAC0 and DAC1 together has not been demonstrated, only a sync square on DAC1 |
| Duplex load | receive alone at 520 k complex is about 2.1 MB/s, and loss began at 1.71 MB/s combined in the measured duplex test (`records/issue41-windows-duplex.jsonl`), so the combined RX and TX rates need a measured ceiling before they are quoted |
| Tuning | host sends the frequency; the signal sits 10 to 20 kHz off the LO, away from DC |
| Receive skew | **corrected on the host, always.** Uncorrected image rejection is about 30 dB at 10 kHz and none at 250 kHz |
| Transmit skew | corrected on the host: Q is one trigger period late, 2 us at 250 k |
| Gain and phase balance | measured per board, corrected on the host |

## 13. Tests

| step | test | needs |
|---|---|---|
| 1 | SPICE of each stage before layout | |
| 2 | Clocks, 90 degrees, supply, pin voltages | bench oscilloscope |
| 3 | Loopback, TX to RX: streaming, balance, skew correction, carrier null | 25 dB of attenuation at the low gain, 55 dB at the high one (section 5) |
| 4 | One shield to another on a second Due: frequency error, two independent clocks | two shields, attenuator |
| 5 | The transmitted signal seen by an RTL-SDR V4 | attenuator |

## 14. Proposed work before any layout

Not approved; simulation and host work only.

| step | what | settles |
|---|---|---|
| 1 | Receive level budget | gain settings, attenuation: done, section 5 |
| 2 | Receive switch and clocks in ngspice at 1, 13.56 and 30 MHz | loss, responses at 3 x and 5 x the LO, whether the switch's enable time fits at 30 MHz. No vendor model of the switch or the divider is in the tree, so they are built from datasheet limits: an estimate, not proof |
| 3 | Receive amplifiers and low-pass in ngspice | noise, bandwidth, recovery from overload, whether the TLV9062 is enough |
| 4 | Transmit in ngspice | level, carrier null, harmonics, the op-amp, the filters |
| 5 | The modem in `host/qam.py` through imbalance, skew, offset and clock error | whether the host correction is enough, and for which constellation. Its one loop for carrier and symbol clock must first be split: here the carrier has its own crystal |
| any time | Independent host-fed data on DAC0 and DAC1, on a Due | the transmit path's one undemonstrated step; the playback driver already feeds both outputs |

| target, proposed | value |
|---|---|
| Image rejection after correction | at least 40 dB |
| Transmit level | 0 dBm, within 2 dB |
| Carrier leakage | at least 40 dB below the signal |
| First frequency to get right | 13.56 MHz; the licence-free slot there is 14 kHz wide |

## 15. Open

| item | to decide or set |
|---|---|
| Cost | **Chips from the assembler's catalogue, cheapest adequate part per line, about 5.5 USD (LCSC search results, not verified at the pages):** Si5351A 2.62, two SN74CB3Q3253 at 0.625, two 74LVC74 at 0.54, three TLV9062 at 0.13, one AP2112K-3.3 at 0.13. The same chips at DigiKey retail are about 17 USD with the TLV9062 and about 29 with the AD8656. Everything else comes to about 3.25 USD per board: two right-angle SMA connectors at 3.49 CNY each, the crystal at 0.29 CNY, filter parts at about 0.5 CNY per filter, and the stacking headers at 11.49 CNY, the largest line. Assembly adds about 18.5 USD per order plus 3.07 USD per Extended part type, so a five-board order comes to about 13 USD a board and ten boards to about 11, before shipping to Canada *(calculated from unverified inputs; stock was not readable)*. The 20 USD of [rf-link.md](rf-link.md) holds only if these prices hold |
| Filters | band-switched filters, since one fixed low-pass cannot remove 3 x and 5 x responses of low carriers; if the 30 MHz corner of the switch fails, restrict to about 20 MHz or use faster switches |
| Targets | agree or change those proposed in sections 5 and 14; set spurs and pass limits for section 13 |
| Parts | op-amps for transmit, regulator, protection, crystal; stock and price at the assembler |
| Layout | continuous ground under RF, SMA ports away from the Due's USB sockets and switching regulator; two layers *(check)* |
| Receive sensitivity | whether weak signals such as WSPR need a preamplifier |
