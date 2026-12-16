# SDR shield: architecture, revision 3 (step 5)

Written for a 20 USD ceiling and TX-1 within 2 dB. The
[requirements](../../../docs/sdr-requirements.md) now allow 25 USD and 3 dB and
let the switch chip be the mixer, with a derived select-pin rating, which
answers questions 1, 2 and 5 at the end. Nothing below is revised for that.

No board is built. Figures marked "sim" come from the scripts in `sim/`, which use ideal or simplified part models and no board layout; the rest are calculations or *(check)*. Prices are USD each from search snapshots of 2026-12-14, not live quotes.

**Idea.** One bought switch chip is the mixer both ways. The receive half charges four capacitors in turn at the LO rate; the transmit half picks four DAC-derived voltages in turn. **Three jumper-selected filters** (the third only for 6.765 MHz), one SMA, no RF relay, no hand-wound part. It depends on final-decision question 1.

## Blocks

```mermaid
flowchart LR
  ANT[SMA + clamp] --- J1[jumper] --- F["BASE, LOW or HIGH<br/>filter"] --- J2[jumper] --- M["switch mixer<br/>2 x 4:1"]
  M -->|RX half| D[difference amps] --> G[30/60 dB] --> AA[low-pass] --> SW[isolation switch] --> ADC[A1 = I, A0 = Q]
  DAC[DAC0, DAC1] --> R["low-pass, inverters"] -->|TX half| M
  X[25 MHz] --> S[Si5351A] -->|4 x LO| FF["74LVC74: divide by 4"] -->|S0, S1| M
  S -.->|test tone| ANT
  ANT -.->|envelope detector| SW2[buffer, switch] -.-> A2
  V5 --> LDO[3.3 V, enabled by a Due pin]
```

| Block | Part, price, stock, source |
|---|---|
| Synthesizer | Si5351A-B-GTR (C504891); 1.27; 4,000-20,000; [LCSC](https://www.lcsc.com/product-detail/C504891.html) |
| Crystal, with two capacitors to reach 12 pF | X322525MOB4SI 25 MHz (C9006); 0.07; 80,000+; [LCSC](https://www.lcsc.com/product-detail/C9006.html) |
| Quadrature | SN74LVC74APWR (C350561); 0.33; 312-2,100; [LCSC](https://www.lcsc.com/product-detail/C350561.html), [datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc74a.pdf) |
| Mixer, biased at 1.15 V; 220 ohm in each RX leg, 39 ohm in each TX leg | SN74CBTLV3253DR (C543079); 0.56; 1,986; [LCSC](https://www.lcsc.com/product-detail/C543079.html), [datasheet](https://www.ti.com/lit/ds/symlink/sn74cbtlv3253.pdf) |
| Filters and amplifiers: 4 quad op amps | TLV9064IPWR (C779410); 0.40; 28,000+; [LCSC](https://www.lcsc.com/product-detail/C779410.html) |
| Gain and ADC-isolation switches, 2 | 74HC4053D (C5647); 0.21; 8,000+; [LCSC](https://www.lcsc.com/product-detail/C5647.html) |
| 3.3 V rail | ME6211C33M5G-N (C82942); 0.05; 100,000+; [LCSC](https://www.lcsc.com/product-detail/C82942.html) |
| All filter inductors: **one value**, 560 nH, 15 per board | Sunlord SDWL2012CR56JSTF (C279898); 0.088; **JLC shows 53, 75 needed for 5 boards**; [JLC](https://jlcpcb.com/partdetail/Sunlord-SDWL2012CR56JSTF/C279898). A second 560 nH 0805 must be picked before layout *(check)* |
| Clamp: two 1N4148W to ground at the SMA | 0.02 *(check)* |
| Port | KH-SMA-KE-Z (C504007); 0.45; 2,300+; [LCSC](https://www.lcsc.com/product-detail/C504007.html) |

**Filters** (sim). Each is a high-pass (C, L, C) and a 5th-order elliptic low-pass, serving both directions. Capacitors are C0G in only six values (10, 22, 47, 100, 220, 330 pF, in parallel). BASE passes 6.765 and stops 13.53 MHz; LOW serves 13.56; HIGH serves 29.7. Over all tolerance corners (L, C 5 %): loss 2.9 dB at most, AM broadcast 34 dB down or more. Values: `sim/filt.json`.

**Receive** gain 60 / 30 dB after the filter and mixer losses; AC coupling 300 Hz; 5th-order low-pass near 125 kHz; 1 kOhm and switch to A1, A0. **Transmit:** 4th-order low-pass near 140 kHz, 10 kOhm input, about 1.0 V peak into the mixer, set by the chain's gain (the DAC drive stays under 0.9 V). **Controls** D22-D27: SCL, SDA (bit-banged, pulled up to the shield rail), RXEN#, TXEN#, GAIN, PWR_EN. **Clock:** LO = carrier; the Si5351 makes 4 x LO; PLL steps of 1 kHz or finer.

## Requirements

| ID | State | How, or why |
|---|---|---|
| RX-1, RX-5, RX-6, RX-9, RX-10 | met expected | switch overlap costs under 1 dB with the leg resistors (sim); 29.7 MHz needs a fuller switch model |
| RX-3, RX-7, TX-2, TX-7 | met expected | host correction; overload tail moves the reading 0.25 dB |
| RX-4 | met expected | about 4 dB margin |
| RX-8 | met (sim) | all three filters |
| TX-1, TX-6 | **not met on the combined worst case**, by 0.5 dB | with the drive centred, -2.5 to +2.5 dBm against 0 +-2 (sim); nominal is within 0.5 dB of centre at all three carriers |
| **TX-3** | **met (sim)**, datasheet worst case, three carriers, to 200 MHz | table below |
| TX-4, TX-5 | met expected | 10 kOhm input; images about 49 dB down |
| TX-8 | at risk receiving | LO leak estimate -51 dBm from amplifier offsets; leak from select pins unknown |
| CO-1 | **met: 17.4** | below |
| CK-1 | **at risk** | switch select pins have no rated frequency (question 2); flip-flop 8.2 ns in 8.42 |
| PR-1 | met (behavioural sim) | switch opens A0, A1, A2 before the rail falls |
| LK-1, V5 100 mA | met expected | about 81 mA worst |

**TX-3, worst line found**, all lines within 2 MHz of every harmonic up to 200 MHz (`sim/full.py`, transient: worst flip-flop 1-5.2 ns, switch enable 1-4, disable 1-5.5, on-resistance 5-15 ohm, worst filter tolerance, inductor Q 25 and self-resonance):

| Carrier, filter | nominal | worst corner | limit |
|---|---|---|---|
| 6.765, BASE | -64 dBc | -62 dBc | -40 |
| 13.56, LOW | -55 dBc | -50 dBc | -40 |
| 29.7, HIGH | -74 dBc | -54 dBc | -40 |

The same 6.765 MHz corner through LOW gives -18 dBc.

## Cost, one board of 5

| Item | USD | Source |
|---|---|---|
| Chips and diodes | 4.34 | table above |
| 15 inductors | 1.32 | JLC, above |
| About 180 capacitors and resistors | 0.61 | [100 pF C0G 0.0052](https://www.lcsc.com/product-detail/C14858.html), [1 k 0.0006-0.0016](https://www.lcsc.com/product-detail/C21190.html); count estimated |
| Extended-part fees, 7 types x 3.07 / 5 | 4.30 | [JLC fees](https://jlcpcb.com/help/article/pcb-assembly-price) |
| Setup 8.18, stencil 1.53, / 5; about 700 joints x 0.0016 | 3.07 | same page |
| Bare 2-layer board | 0.40 | [JLC 2 USD for 5](https://jlcpcb.com/features/pcb-prototyping-promotion) *(check: prices changed in 2026)* |
| SMA 0.45; two 2x3 headers 0.05; two shunts 0.02 | 0.52 | above; [header](https://lcsc.com/datasheet/lcsc_datasheet_2409302330_HanElectricity-2541WV-2x03P_C5383104.pdf), [shunt](https://www.lcsc.com/product-detail/C100114.html) |
| Stacking headers: long-pin 1x40 strips, 15 for 5 boards | 2.80 | [two 10-packs at 6.99](https://www.ebay.com/itm/172798484305) |
| **Total** (ceiling 20) | **17.4** | |
| Self-calibration, extra | +0.08 | below |

With the reviewer's 4.79 header set: 19.4. A 3.49 switch chip I could not reproduce: the [listing](https://www.lcsc.com/product-detail/C543079.html) shows 0.56; at 3.49 and 4.79 together the total would be 22.3. Needs JLC **Economic** assembly; the fee page's "pre-reflow 0.016 per joint" is taken as a typo *(check)*. At 20 boards about 12.

## Self-calibration (wanted, not a limit)

- **Receive test tone:** Si5351's second output at carrier + offset, through about 100 kOhm to the antenna node; about -56 dBm, under TX-8's -40 while on; off otherwise. Two resistors.
- **Transmit detector:** 100 pF, biased diode, 47 k with 47 pF at the antenna node; a spare op amp buffers it to A2 through the spare section of the isolation switch, so it is protected like A0 and A1. Three resistors, two capacitors, one diode. LO leak shows as a line at the tone offset, the unwanted sideband at twice the offset; the host nulls each.
- **Can it see a fault 40 dB down? Yes** (sim, `sim/det.py`): such a fault gives a 1.3-1.4 mV line against 0.02 mV or less with no fault, at 6.765 and 29.7 MHz. Averaged over 0.1 s, the stated ADC noise leaves about 0.008 mV. It gives size, not phase (enough for nulling), and does not see harmonics. Not proven: leak reaching the diode through the board rather than the port.
- Cost +0.08 (diode as a basic part *(check)*; 0.7 if extended).

## Board and house rules

2 layers, parts on one side, unbroken bottom ground. Outline 100 x 62.34 mm (MC-1), 4.5 mm name bands on both long edges, nothing over the Due's USB and power jack, about 15 mm overhang at the other end for the SMA. **You solder:** stacking headers, SMA, two 2x3 jumper headers; put both shunts on the same filter name.

```
 USB/jack end          . band: pin names, no top copper .
 (not covered)  [digital header: unused pins pass through]
               | LDO     | RX amps, ADC switch | LO | MIX |D| jumper, BASE,  |
               |         | TX filters (DAC0/1) |    |     |2| LOW, HIGH,    SMA
               [power header]  [A0 A1 A2 ..]  [DAC0 DAC1]    jumper, detector
                       . band: pin names, no top copper .
```

LR and PW rows: as layout rules (blocks and labels, test points, zones, short op-amp loops, control lines on edges); 3V3 and AREF untouched; no switching converter; no Due change; works at 4.50 V. **PW-4 unproven** until measured. Part types: about 30, 7 extended *(estimate)*.

## Answers

**Round 3.**
1. **TX-3: circuit changes first.** (a) Better-matched logic: each datasheet gives one delay window for both edges, so no rise/fall match within the needed 0.6 ns is promised. (b) Si5351 driving the switch directly: its 45-55 % duty is worse than the flip-flop. (c) A second switch half and transformer: shared select timing, nothing cancels; two chips on inverted selects rest on unpromised matching between packages. (d) Select-line trim: the fixed host correction cannot set it. (e) A trap in LOW: LOW must pass 13.56 +-0.1 MHz, 30 kHz above 13.53. So the **third filter** is used; the table above is the result.
2. **CO-1: met**, mainly because all inductors are one value (fees fell from 11 types to 7, paying for the third filter).
3. **Still open:** TX-1 (question 5), CK-1, TX-8 receiving, PW-4, the switch and filter models (no layout, ideal drivers), inductor stock.

**Round 2.** PR-1 fixed (`sim/pr1.py`: under 1 uA with the Due off or falling). Bias fixed (1.15 V, signals 0.13-2.17 V with the raised drive). Switch overlap fixed (leg resistors; it cost 15 dB at 29.7 MHz without them). Flip-flop margin rejected (both datasheet limits, met). Second harmonic: now met, above. Fallback without the switch ruling: SA612-type mixer chips, not designed, over cost at the NXP price. Full scale rejected (under 0.01 dB loss). Crystal, AM, overload recovery, SMA position, LR-9, MC-12 and mixer gain fixed or shown.

## For the final decision

1. **Changes the outcome.** Is a bought switch chip used as the mixer a "bought part", not a "home-built mixer"? *Recommend yes:* nothing is wound or matched.
2. **Changes the outcome.** CK-1: accept a select-pin rating derived from switching times, 1 / (2 x 5.5 ns) = 91 MHz? *Recommend yes,* marked derived, confirmed on the bench.
3. **Confirmation only.** TX-3 is shown at the three judged carriers. BASE works to about 7.3 MHz and LOW from about 10 MHz; **between them a worst-case chip would exceed -40 dBc** (LOW barely cuts twice the carrier). Typical chips should pass. *Recommend accept,* and measure.
4. **Confirmation only.** One SMA, LOW for 13.56 MHz, BASE for 6.765 MHz. *Recommend yes.*
5. **Changes the outcome.** TX-1: with every switch delay and filter part at its worst, the level spread is 5.0 dB where 4 is allowed (-4.1 to +0.9 dBm at 0.85 V into the mixer; 1.6 dB more gain centres it). The largest part is the switch's enable and disable times in an 8.4 ns slot at 29.7 MHz. Other leg resistors or a capacitor at the mixer did not close it (`sim/level.py`, `sim/lv29.py`). *Recommend* go on and measure; the design review shows TX-1 as not passed.
