<style>
@media print { @page {size:A4;margin:12mm} body{font:9.4pt/1.16 Arial,sans-serif;color:#172633} h1,h2{font-size:15pt;margin:0 0 6pt} h3{font-size:12pt;margin:7pt 0 3pt} p,pre,ol{margin:5pt 0} pre{font:9pt/1.14 monospace} table{border-collapse:collapse;font-size:8.9pt;line-height:1.12;width:100%} body{margin:0} h1,h2,h3{text-align:left} code{font-size:8.5pt} td,th{padding:1.7pt 3pt;border-bottom:1px solid #ccd5db} a{color:#005482} a:after{content:none!important} }
</style>

# HF shield · 1 of 3 · What the builder gets

**Hold at step 5.** The third filter clears the 40 dB target in the model on page 2. The cheapest complete estimate is **$29.19 per board**, $9.19 over budget. One cable or whip serves both directions, one at a time. The local oscillator (LO) sets the carrier. Its clocks, a quarter cycle apart, split a received signal into I and Q or combine them for transmission.

```text
SMA ↔ AM blocker ↔ jumper ↔ BASE / LOW / HIGH ↔ jumper ↔ FILT ↔ direction switch
  Receive  → buffer → two mixers → gain and filters → isolation → A1/I, A0/Q
  Transmit ← driver ← two mixers ← filters and buffers ← isolation ← DAC0/I, DAC1/Q
25 MHz crystal → programmable LO → both pairs       Due controls → safety gates
Due 5 V → clock and ADC driver regulator, mixer boost supply and other stages
```

### Parts for five boards

Buy counts cover five boards. Prices are USD per piece or pack. † marks LCSC estimates for JLC assembly. The [itemized basket](review/basket.csv) lists each price source, stock and pad count. B means Basic, E Extended and H hand-fitted. Recheck tiers, feeder classes, waste and [assembler stock](https://jlcpcb.com/parts) before freezing the design. Use only house stock on the machine.

| Block and reason | Part and source | Buy | USD | Stock |
|---|---|---:|---:|---:|
| One coil value for all bands | [SDWL2012CR22JSTF](https://jlcpcb.com/partdetail/Sunlord-SDWL2012CR22JSTF/C49816) | 190 | .0611 | 257 |
| Balanced mixer with adjustable gain | [MC1496BDR2G](https://jlcpcb.com/partdetail/MC1496BDR2G/C512980) | 20 | .2771 | 1,432 |
| RF buffers, gates and output pair | [MMBT3904†](https://www.lcsc.com/product-image/C20526.html) / [MMBT3906](https://jlcpcb.com/partdetail/WildGoose-MMBT3906/C22368850) | 100 / 20 | .0117 / .0065 | 158,150 / 698 |
| Four fast amplifiers per chip | [TLV9064IPWR](https://jlcpcb.com/partdetail/TLV9064IPWR/C779410) [†](https://www.lcsc.com/product-detail/C779410.html) | 15 | .3750 | 7,215 |
| Power-off isolation, direction and gain | [TMUX1574PWR](https://jlcpcb.com/partdetail/TexasInstruments-TMUX1574PWR/C2673443) | 15 | .4747 | 7,623 |
| Paired clamps limit both polarities | [BAT54S](https://jlcpcb.com/partdetail/HighDiode-BAT54S/C571351) | 30 | .0131 | 2,573 |
| Adjustable power checks | [TPS3808G01DBVR(XBLW)](https://jlcpcb.com/partdetail/XBLW-TPS3808G01DBVR_XBLW/C54796672) | 15 | .1963 | 596 |
| Both phases from one chip | [Si5351A-B-GTR C504891](https://jlcpcb.com/partdetail/SiliconLabs-SI5351A_BGTR/C504891) | 5 | 1.1893 | 9,302 |
| 8 pF clock reference | [YE25MBBCD2X](https://jlcpcb.com/partdetail/Yajingxin-2016_25MHz_8PF_10PPM/C54427947) | 5 | .0724 | 3,057 |
| Low dropout regulator | [TLV75533PDBVR](https://jlcpcb.com/partdetail/TexasInstruments-TLV75533PDBVR/C404027) [†](https://www.lcsc.com/product-image/C404027.html) | 5 | .1623 | 49,840 |
| Raise voltage for mixer headroom | [MT3608](https://jlcpcb.com/partdetail/C84817) | 5 | .0544 | 79,271 |
| Boost energy storage | [CD32YP0302-100M](https://jlcpcb.com/partdetail/YJYCOIN-CD32YP0302100M/C492261) | 5 | .0443 | 24,451 |
| Low loss rectifier | [SS14](https://jlcpcb.com/partdetail/Mdd-SS14/C2480) | 5 | .0190 | 2,069,033 |
| Pass-through stacking headers | [Treedix STRX2-0223](https://treedix.com/products/treedix-2-sets-of-stacking-headers-pins-kit-stackable-female-headers-compatible-with-arduino-mega-256028pcs-in-total), two sets | 3 packs | 7.99 | In stock |
| One 50 Ω socket | [HL-SMA-KE-02](https://www.lcsc.com/product-image/C20617215.html) | 5 | .3344 | 10,890 |
| Three-way selector at each end | [PH2.54-02-03PWS-R](https://jlcpcb.com/partdetail/XUNPU-PH2_54_02_03PWSR/C49286562) | 10 | .1936 | 285 |
| Removable caps | [BOOMELE C5305](https://www.lcsc.com/category/171.html) | 50 | .0101 | 810,050 |

**Hand solder** the stacking headers and SMA only. With power off, put one cap on each machine-fitted selector, both on the same band. Check the kit contains five 8-way, one 10-way and one double 18-way strip per board. **MC-12** uses 29 top-side types plus three hand items. Prefer Basic values and reuse Extended types. No BGA or passives below 0603.

**CO-1 fails.** Run [`python3 review/cost.py`](review/cost.py). Machine parts $11.6263 include $2.7906 of resistors, bridges and capacitors. Hand items $5.2294 include $4.794 in headers. Add [PCB](https://jlcpcb.com/help/article/how-do-i-place-an-order) $2/5 and [Economic assembly](https://jlcpcb.com/help/article/pcb-assembly-price) ($8.18 setup + $1.53 stencil + 13 × $3.07 feeders)/5 plus 1,255 joints × $.0016. **$29.1877** before freight, tax and duty. Budget **$30.92** with $.45/order placement review and $1.64/board crystal X-ray if charged *(check)*.

Sharing the AM blocker saves 20 coils at this tier. BASE itself adds 14 coils, 38 × 100 pF and 3 × 33 pF, **$1.30** with joints at these rates. Feeders and headers alone cost $12.78. Removing all LCSC assembly estimates († here, `*` in CSV), their pads and feeders still leaves **$25.34**. Counts are design allocations pending schematic capture. No $20 build found.

### Top view · USB and power jack clear on the left

```text
100 × 62.34 mm  PWMH0 ───── PWML0 ───── COMMUNICATION0    east extension
                       LO    I/Q mixers   switch     XIO0    filters ↔ SMA
                power     RX + TX filters  isolator  2×18    selectors
                POWER0      ADCL0         ADCH0
```

[V03 board coordinates](reference/v03/source/Arduino-DUE-V03.brd) in mm give a west edge at x = 16.6, beyond both USB outlines (x < 9) and jack (11.69). The first header centre is at 18.796. East edge 116.6 leaves 15 beyond the Due.

**MC-1, MC-3–6/9/10/12, LR-1/2/4/9–11/13/14.** Centre 100 × 62.34 mm across [V03](reference/v03/README.md), two 4.5 mm pin-name bands without top copper or vias. Pass all edge sockets through, SPI0 untouched, no mounting holes. Check print, continuity and plug access. KiCad 10, clean ERC/DRC, hashed licensed models. Two layers, solid bottom ground, stitched zones, short feedback, local 100 nF, extract pin capacitance. Apply [routing and silk checks](docs/afe.md) including labelled blocks and test pads. Use only SMA cables for board-to-board loops.

<div style="break-after:page"></div>

## 2 of 3 · Keeping harmonics out of the antenna

**TX-3 meets 40 dB in this architecture model.** A negative dBc number says how far a line falls below the wanted tone. The [interface](docs/sdr-interface.md) counts *every* line within 2 MHz of each harmonic through 200 MHz.

**Why change the filter?** At 6.765 MHz, LOW passes the second harmonic at 13.53 MHz. With 45% duty, 1.5 ns edges and +30 kHz modulation, the [mixer simulation](review/clock.cpp) gives −18.80 dBc through LOW. Halving LO voltage gives −18.70. Adding two buffered 8 MHz RC poles gives −27.05, or −26.08 with half drive. A toggle divider would need about 0.47 ns pulse-width accuracy even for a single square wave into a flat load (|cos πd| ≤ .01). [SN74LVC74A §5.11](https://www.ti.com/lit/ds/symlink/sn74lvc74a.pdf#page=8) permits 1–5.2 ns clock delays with no such rise/fall matching guarantee. None of these fixes secures 40 dB. Use **BASE only at 6.765 MHz**, in both directions.

**Build the ladders from the SMA inward.** Common high-pass series capacitors 1100, 333, 1100 pF alternate with two shunt strings of five coils each. Then select a low-pass row. Start and end with a capacitor to ground. Bridge each intervening coil string with its own capacitor to block harmonics. Each coil is 220 nH. Values below are mirrored about the centre.

| Band · MHz tested | Five shunts, pF | Four coil counts | Four bridges, pF | Loss at carrier | Worst TX-3 bound |
|---|---|---|---|---:|---:|
| BASE · 6.765 | 400 700 833 700 400 | 3 4 4 3 | 300 133 133 300 | 5.82 dB | −43.09 dBc |
| LOW · 13.56 | 116.5 266 233 266 116.5 | 2 3 3 2 | 83 33 33 83 | 2.14 dB | −43.54 dBc |
| HIGH · 29.7 | 83 116.5 100 116.5 83 | 1 1 1 1 | 19.88 33 33 19.88 | 0.93 dB | −47.01 dBc |

Use [100](https://jlcpcb.com/partdetail/15530-CL10C101JB8NNNC/C14858) and [33 pF](https://jlcpcb.com/partdetail/2015-CL10C330JB8NNNC/C1663) C0G capacitors in parallel. Two equal parts in series give half. Thus 83 = 50 + 33, 116.5 = 100 + 16.5 and 19.88 is 50 in series with 33. Across 262,144 ±5.5% ladder corners, **RX-8** AM rejection at FILT is at least 37.3/38.0/39.2 dB respectively at the test points including 1.5275 MHz. LOW uses 6.765 as reference here. Verify 30 dB in transient.

**Clock simulation.** Run `sh review/run.sh` ([output](review/results.txt)). [Si5351 Table 7](https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/data-sheets/Si5351-B.pdf#page=10) gives 45–55% duty, 1 ns typical and 1.5 ns maximum edges (20–80%, 5 pF). Sweep each edge independently including instantaneous, alternating periods ±75 ps, divider ±1%, clock swing 2.126–3.424 V and 15/25/35 °C. Model each mixer’s switching as tanh(v/2VT) with AC-coupled LO voltage v and thermal voltage VT. Allow independent I and Q extremes and 1 ns skew stress *(check, no specified output skew)*. Combine timing and filter tolerances for ±10/30/100 kHz and held DAC images. At 4,096 samples/cycle the worst individual contributions are bounded by −59.72/−68.64/−69.53 dBc at 20.395/67.9/148.6 MHz. At 2,048 the verdict holds.

**Worst case including coincident lines.** The [network calculation](review/disks.h) carries a centre value and an error radius for each voltage and current. It allows every driver waveform confined to 0–5.25 V, including timing error, imbalance and clipping. A line peaks at most at 2 × 5.25/π V open circuit (high over the positive half-cycle only). Relative to −2 dBm into 50 Ω, the matched limit is +16.46 dB before filtering. Minimum attenuation in 10 kHz intervals is 59.55/60.00/63.48 dB near 11.535/25.125/180.195 MHz. At 5 kHz resolution it is 59.62/60.00/63.48. This covers harmonics 2–29, 2–14 and 2–6 with no gaps inside the windows.

Allow independent ±5% L and C plus 0.5 percentage point drift, 50 Ω source ±5 Ω including switch and clamps, 50 Ω load. [Coils](https://www.sunlordinc.com/uploads/files/20221118/SDWL-C_Series_of_Wire_Wound_Chip_Ceramic_Inductor.pdf) have 1.1 Ω DCR and 850 MHz self-resonance. Stress 0–0.16 pF and 0 to (1.2 + .02 × MHz) Ω per coil, capacitor 0–.1 Ω and .2–1 nH, 0–2 pF per low-pass node and 0–5 nH/0–.1 Ω per jumper *(check)*. **Conditional on TX-1 and no bypass.** With −2 dBm wanted, keep combined stray pickup below 0.74 mV peak per line. Extract coil coupling and jumper leakage first. No full-circuit pass claimed.

**Tuning · RX-1, RX-9, CK-1.** LOW spans 6.765–14.35 MHz and HIGH 13.553–29.7 MHz. Use LOW in the overlap including 13.56. Choose even D nearest 720 MHz/carrier (106, 54, 24 at 6.765, 13.56, 29.7). Multiply calibrated 25 MHz to D × carrier with denominator 1,000,000. Divide both outputs by D with integer mode off. Set [registers 165–166](https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/application-notes/AN619.pdf#page=57) to 0 and D quarter-cycle counts, reset the loop and await lock muted. Step ≤25/24 Hz. Check gain, ≤1 kHz steps and ±500 Hz including drift (16.8 ppm at the top). [Clock](https://www.skyworksinc.com/-/media/SkyWorks/SL/documents/public/data-sheets/Si5351-B.pdf) limits are 600–900 MHz internally, 200 MHz out and 400 kbit/s control. Audit every input, especially the mixer listed at 10 MHz by JLC.

**Mixer operating point.** [Onsemi pp. 3–4](https://www.onsemi.com/pdf/datasheet/mc1496-d.pdf) lists 300/80 MHz LO/signal bandwidths, 50 dB suppression at 10 MHz and port impedances as typical. No guaranteed even-harmonic balance. Check folded noise. Ground pin 14. Target 1 mA at pin 5 through 10.75 kΩ from filtered 12 V (pin ≈1.25 V). Bias 1/4 at 4.6 V, 8/10 at 7.9 V and 6/12 at 11 V through 1 kΩ loads. Gaps 3.35/3.3/3.1 V exceed 2.7/2.7/2 V. Recheck under load and drift. AC couple LO through loaded 28.55:1 attenuation (1 kΩ parallel 10 kΩ into 33 Ω). A 1.68 V rms square gives 59 mV rms. The datasheet uses sine. Limit normal RF to 51 mV peak (1.6/31.6) and DC-coupled DAC drive to 90 mV after 10:1 attenuation and level shift. Use three parallel 1 kΩ resistors between pins 2 and 3 (RE). Peak limit I5 × RE ≥0.8 mA × 330 Ω = 264 mV *(check current floor)*.

**Due pins and LR-9.** Due 90 MHz exceeds 84 MHz rating. PWML0.3–7 are D2–6 for enable, TX, gain, 100 kHz clock and data. Drive D4 from PC26 only. Keep [PA29](reference/v03/source/Arduino-DUE-V03.sch) an input. 4.7 kΩ pull-downs beat 100 kΩ reset pulls (0.15 V). Buffer programming with transistors. Digital routes stay beside headers outside analog zones. Only static selects enter their own block by the shortest path through RC. ADCL0.2/1 receive I/Q, ADCH0.5/6 transmit I/Q.

**RX-5 headroom.** [TLV75533 DBV](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) drops ≤215 mV at 500 mA through 85 °C. Lift its ground with 1.5 kΩ to output and 33 Ω to zero. Allow ±1% parts, 6 mV regulation, 40 µA ground current and ±5 mV ripple for 3.326–3.424 V *(check loaded lift)*. This rail bounds ADC drivers. For 1.65 ±1.60 V through 66 Ω plus the switch into 47 kΩ, the driver needs 3.255 V, leaving 71 mV above and 50 mV below. [TLV9064](https://www.ti.com/lit/gpn/tlv9064) quotes 20 mV at 10 kΩ, 5.5 V. Verify both ends at actual rail, centring and 1.01 V/µs. At 3.20 V AREF the specified crest exceeds conversion range by 50 mV.

<div style="break-after:page"></div>

## 3 of 3 · What to check before committing

**Except for the model result on page 2, all electrical limits remain at risk.** Screen each component end and drift sign, combine worse ends at all nine temperature/supply pairs and repeat at half time step. Hold each 25 °C, 5 V correction across 15–35 °C and 4.50–5.25 V. Include 200 seeded RX-4 and TX-4 cases. These full [tests](docs/sdr-interface.md) await the schematic.

| Limits | Targets and first checks |
|---|---|
| RX-5, RX-6, RX-10, TX-5 | Switch RX gain to 31.6× or 1,000×, ±3 dB at 10 kHz. Five-pole 125 kHz Butterworth each way ideally loses 0.44 dB at 100 kHz and 50.5 at 400 kHz. Require ≤3 dB variation, ≥40 dB rejection at RX offsets 0.4–5 MHz and DAC images to 2 MHz. Check 100 kHz full scale within 1 dB, residue ≤−30 dBc. |
| RX-4, RX-7 | At 1,000×, −100 dBm allows 3.16 mV rms per pin per 25 kHz including 0.38 mV converter noise. Sum aliases to 10 MHz. Block DC ahead of high gain. Check recovery within 1 dB by 1 ms after 10 ms at 0 dBm. |
| RX-3, TX-2, TX-7 | At 500 ksample/s per channel correct Q delay (0.95 µs RX, 1 µs TX), gain and phase per offset and RX gain. Conjugate for negative offsets. Require 40 dB both signs, RX at −20 dB full scale and 10/30/100 kHz. Null LO with DAC offsets for 40 dB at 30 kHz. |
| TX-1, TX-6 | Use 0.70 V peak about 1.65 V (≤0.9 corrected). In TX reuse D4 and a spare gain-switch pole for 1.236 V peak open on BASE, 0.755 V otherwise. At fixed drive the six offset tests across filter corners give −1.18 to +0.74 dBm into 50 Ω. Check active gain and drift against 0 dBm ±2 after correction, ≤3 dB variation before. |
| TX-4 | 10 kΩ shunt, four series 100 pF parts, switch then follower. [1–250 kHz screen](review/dac.py) gives ≥9.88 kΩ, ≤48.38 pF TX and 36.38 pF RX against 5 kΩ/50 pF. Includes 12 pF on, 6 pF amplifier and 4 pF wiring *(check)*. |
| LK-1 | Cable nominal and worst pairs, all carriers and gains, 0.8 V peak, ±30 ppm together and opposed. Require zero errors in 100,000 bits at 100 ksymbol/s, 16-QAM with root raised cosine 0.35. |

**V5, PW-1, PW-4 to PW-6.** Only POWER0.5 supplies power. Return via POWER0.6/7. Leave 3V3 and AREF unloaded and the Due unchanged. At 4.50 V budget 46.2 mA for the clock (35 + 2 × 5.6 at 5 pF), 9.6 for twelve amplifiers, 2.4 for regulator and divider, 10 for drive and controls *(check)*, and 13 × 7.5/(4.5 × 75%) = 28.9 for boost (one active mixer pair draws 6 mA plus 1.5 bias). **97.1 mA**, 397.1 with Due. Check all modes against 100/450 mA. Break-even efficiency is 68.13%. At 400 mA [fuse](https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf) and [switch](https://www.onsemi.com/pdf/datasheet/fdn340p-d.pdf) could lose 0.4 × (1 + .11) = .444 V after a trip. Verify ≥4.50 V at header (3.20 + 1.30 Due dropout).

**PW-2.** [1.2 MHz](https://assets.ebee.com/datasheet/1811151539_XI-AN-Aerosemi-Tech-MT3608_C84817.pdf) permits a compact 10 µH coil. Its first four multiples fall inside RX-6. At 7.5 mA, 10 µF effective and assumed 0.25 A pulses into 50 mΩ, I/(fC) + resistive step ≈13.2 mV peak-to-peak. Filter 13 V through four 33 Ω/6.8 µF sections (three 10 µF each, require ≥6.8 µF after bias, 50 mΩ). DC drop 0.99 V. The unloaded ladder rejects 92.4 dB at 10 kHz and more at 1.2 MHz in the ideal model. Even 6.6 mV rms at 10 kHz then gives 0.158 mV at 1,000×. Require ≤20 mV ripple at amplifier pins. Budget ≤0.30 mV rms per ADC and ≤1 mV rms at SMA from supplies. Test light-load bursts, actual rejection, coupling, aliases and barrel power. RX-6 subtracts the quiet waveform. TX-8 counts all lines. Measure added 3V3 and reference noise by quadrature subtraction ≤0.30 mV rms DC–1 MHz.

**PR-1, TX-8.** AC couple FILT, terminate at 50 Ω in receive, bias at half V5 and clamp both ways with current-limited BAT54S pairs before switching. Pull [TMUX1574](https://www.ti.com/lit/ds/symlink/tmux1574.pdf) active-low EN up to V5 against its internal pull-down. A transistor pulls low only after monitors see V5/local/D2 above 4.25/3.1/3 V for 20 ms. Any fault releases it. Require that permission AND D3 for driver connection and TX bias. D2 low cuts clock power, boost and both paths in reset, boot and idle. Retune by restarting with D3 low, programming during the delay and waiting for lock. Check each silent state including receive for ≤−40 dBm summed 10 kHz–200 MHz (2.24 mV rms into 50 Ω).

**[PR-1 ramp screen](review/protect.py).** Four states, 1 ms ramps both ways and orders, five modes, three supplies, 1 and 0.5 µs steps. Assume rail-limited overload, 20 µs trip, 2 µA leakage, typical 3.5 pC charge and +10 dBm (2 V peak open at each carrier and +10 kHz) coupled through 0.1 pF per pin. With ADC 47 kΩ/466 pF, DAC 10 kΩ/25 pF and 1 MΩ loads, **−0.177 to 3.433 V** against −0.2 to 3.45 V. Unpowered, nine diode pairs with fixed saturation current 10⁻¹⁴ A give <0.001 µA even instantaneously versus 100 µA per 100 µs. Above 4.05 pC the DAC low limit is at risk. Verify supervisor delay, coupling, charge, clamp backfeed and diode dynamics.

### Answers · round 2 with the final ruling applied

1. CO-1 fails by $9.19 with all filters. See the priced basket on page 1.
2. Added boost filtering and budgets. Burst noise and current remain open.
3. Replaced the shield AMS1117. Dropout fits.
4. Drive changes fail. BASE clears TX-3 by 3.09 dB in the model. LOW and HIGH also clear it.
5. Rail headroom is 71 mV. ADC reference clipping remains.
6. Set three biases and drive. Marked typical mixer data.
7. Corrected enable and screened ramps. RF proof pending.
8. Fixed outline, routing rules, selector assembly, D4 and hardware mute. Check leakage in RX.

**Owner decisions · changes the outcome** — Accept one-at-a-time screening at nominal supply, combined extremes at every supply and temperature, the listed frequency samples and nominal/worst link pairs? Recommend yes to each. **Confirmation only** — Judge RX-1 by gain and tuning at three carriers? Recommend yes.

