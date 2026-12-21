# SDR shield: architecture, revision 9 (gate clamp)

No board is built. Figures marked sim come from the scripts in `sim/`, which use simplified part models and
no board layout. `results.md` holds every figure and what was not run; `delivery/` is the design.

**Idea.** One bought switch chip is the mixer both ways. Receive charges capacitors in turn at the LO rate;
transmit picks four DAC-derived voltages in turn. Three jumper-selected filters, one SMA, no RF relay, no
hand-wound part.

```mermaid
flowchart LR
  ANT[SMA + clamp] --- J2[jumper] --- F["BASE, LOW or HIGH filter"] --- J1[jumper] --- M["SN74CBTLV3253<br/>mixer"]
  M -->|RX| D[TIAs + difference amps] --> G["30/60 dB (74HC4053)"] --> AA[low-pass] --> ISO[series FETs] --> ADC[A1 = I, A0 = Q]
  DAC[DAC0, DAC1] --> R["low-pass, inverters"] -->|TX| M
  X[25 MHz] --> S[Si5351A] -->|CLK0, CLK1 in quadrature| M
  V5 --> LDO["3.3 V rail, enabled by D2 high and D8 low"]
  CTL[D3-D7] --> FET["FETs, gate only"] --> M
```

## Receive gain calibration: once per board (needed at 29.7 MHz)

The mixer's four channels switch with delays the datasheet bounds only one by one, so I and Q can differ by
6 dB at 29.7 MHz. Moving CLK1 (the Si5351A phase register) makes I's two time slots longer and Q's shorter,
or the reverse. One code step at 29.7 MHz is 0.30 ns, about 0.6 dB. Receive gain (RX-5, RX-1) is judged after this.

- **Who and when:** the host, once for each board, after assembly (again only if the mixer or Si5351A is replaced).
  No instrument. HIGH jumpers fitted, nothing on the antenna port (the expected levels assume it open).
- **Set-up:** carrier 29.7 MHz, receive, **low gain**. PLLA 831.6 MHz divided by 28 (CLK0/CLK1), MS_INT clear on
  both; CLK2 on from PLLB, 831.88 MHz / 28 = LO + 10 kHz (AN619 registers 165 to 170 (check)). D7 is released on
  every ninth clock (the part answers there).
- **After every code write:** reset PLLA (register 177 bit 5), wait 1 ms, then take readings until two in a row
  agree within 0.1 dB in I/Q; ten without agreement fails the board. SDA is write-only, so lock cannot be read.
- **One reading:** A1 (I) and A0 (Q) at 500 ksps a channel over **200 whole cycles** of 10 kHz (10,000 samples,
  20 ms), each fitted at 10 kHz. The reading is **rejected**, and the board fails after three, if any sample is
  outside 0.05..3.15 V (clipped) or either line is under 20 mV peak (weak; 45 to 101 mV expected).
- **Search** (`delivery/calib.py`, the one copy that host, `drive.py` and the simulation use): start at code
  28 - round(1.6 x signed I/Q in dB) held to 19..37, step while |I/Q| falls. Only the codes 19..37 are used: at
  an end the best legal code is kept, whatever lies beyond. Two codes within 0.1 dB of each other: the one
  nearer 28. The result's neighbours inside 19..37 (at an end, the inward one only) must differ from it by
  0.3 to 0.9 dB, signed, which shows the writes arrive; else the board fails. CLK2 off.
- **What is stored:** the signed time shift t = (best code - 28) x 0.30 ns, in the host's record for that board.
- **Who applies it:** at every tune in receive the host computes code = N + round(t x 4 x N x LO), held to
  N-9..min(N+9, 127); the Due firmware writes CLK1's phase register (7 bits) and resets the PLL. In transmit:
  code N, CLK2 off. N is the even output divider, at most 118 (so N+9 fits the register). Image correction comes after.

Simulated over the mixer's 2048 delay corners with this procedure (tone's fundamental only; no ADC noise,
harmonics or clock drift): -2.09..-0.41, -0.75..+1.36 and -1.66..+1.87 dB at 6.765, 13.56 and 29.7 MHz
(`sim/s15/calgain.py`; 160 cases end at code 19 or 37,
none fails the write check, up to 1.94 dB of I/Q is left in such a unit). Assumed, to check on the bench: the delay difference stays after calibration (15 to
35 C, supply) and the Si5351A's offset repeats after a PLL reset. TX-8 during the calibration tone was not
judged (nothing is connected then). `delivery/drive.py --cal` and `--trim CODE` model it; no host or firmware
code is written.

## Shutdown and the supply

47 k from each of D3 to D7 to ground: a pin the Due has released is not driven below ground by its FET's gate-drain
capacitance while the rail falls. In reset the Due's pull-ups then hold those pins near 1 V with the rail off (D2
low). Firmware drives D3 to D7 before it raises D2. The regulator is modelled as a source only, with every 100 nF
supply capacitor in the circuit. The rail is not always dead in reset: while V5 ramps first it reaches up to 1.9 V
for a moment. Bench checks: an actual power-off, and D2's level with the gate fed at full swing (residue was
-29 dBc at D2 3.2 V, under the 3.3 V the interface specifies, against -35 at 3.3 V).

## 5 V current (100 mA)

| Mode | Model: resistive loads | Amplifier output current | Chips | Total |
|---|---|---|---|---|
| reset (rail off) | 0.5 | 0 | 0 | 0.5 mA |
| idle | 5.1 | 0.1 | 68.0 | 73.2 mA |
| receive, low gain | 5.7 | 1.3 | 68.0 | 75.0 mA |
| receive, high gain | 5.4 | 0.8 | 68.0 | 74.2 mA |
| transmit | 5.4 | 3.9 | 68.0 | 77.3 mA |
| calibration | 5.7 | 0.1 | 68.0 | 73.8 mA |

Chips at their datasheet maxima: Si5351A 35 mA plus 3 outputs x 5.6 mA, 20 TLV9064 channels x 0.8 mA, 0.2 mA for
the regulator and the logic. The first two columns are simulated (`sim/s15/supply.py`, nominal parts, 5 V, 100 us
windows, the model's lumped 55 mA removed, amplifier outputs' sourced current added).

## Physical circuit

`delivery/netlist.csv` is the frozen circuit: every part, pin number, pin name and net, including the ten 100 nF
decoupling capacitors (one per supply pin), the SMA, the two 2x3 jumper headers and eight stacking headers: every
Due pin passes through (MC-9), `delivery/pin_map.csv`. `sim/netlist.py` writes it from `circuit.cir` and `parts.csv`. Footprints are not drawn.

## Blocks

| Block | Part |
|---|---|
| Quadrature LO | Si5351A, CLK1 offset by a quarter period in its phase registers (no flip-flop). The offset holds only after a PLL reset, so firmware resets the PLL after every retune; idle and reset: clock outputs disabled low and mixer disabled |
| Mixer | SN74CBTLV3253DR (C543079); 33 + 10 ohm in each receive and transmit leg; biased at 1.245 V |
| Op amps | 5 x TLV9064IDR (C388176, SOIC-14) |
| Filters | high-pass plus 5th-order elliptic low-pass, C0G, one inductor value: 560 nH, Fenghua FHW0805UCR56JGT (C139264), 16 a board. BASE for carriers below 8 MHz, LOW to 14.35 MHz, HIGH above |
| Due pin isolation | one DMG1012T-7 (C20512) in series with each of A1, A0, A2, source at the Due pin; gates fed by an AO3401A (C15127) that a fourth DMG1012T drives from D2, clamped to D2 + 0.8 V (below). DAC0, DAC1 have no switch: 47 k, then 150 k to ground and 33 k to the input |
| Controls | D3 RXEN, D4 TXEN, D5 GAINL (high = low gain), D6 SCLN, D7 SDAN drive a 2N7002 gate only (D7 through 4.7 k); its drain pulls the shield node low against 10 k to the rail, so these five are inverted. SDA is not read back; D9 is not used |
| Rail enable | three 2N7002: LDO enable is high with D2 (PWR_EN) high and D8 (PWR_OFF) low |
| Rail | ME6211C33, 4.7 uF |

## Parts and assembly

`delivery/bom_jlc.csv` lists every placed part with its factory number, class and stock (JLCPCB parts search,
2026-12-19). 290 placements, 13 extended part types. Values the factory has only as extended parts are made from
two to four basic ones (for example 43 = 33 + 10 ohm, 470 pF = 220 + 220 + 30 pF). The crystal is a 10 pF
load part (TKD SX32Y025000BA1T001, C20612972), matched to the Si5351A's internal 10 pF (register 183, its reset
value); no external load capacitors. Frequency pull from board stray capacitance is not calculated.
Board area with 49 more 0603 parts is not
checked (no layout). Solder by hand: SMA, jumper headers, stacking headers (`delivery/netlist.csv`).

## Power and pin safety

**Gate clamp.** The switch gates go to the Due's D2 level plus about 0.8 V (SS8550 with its base on D2, one junction of a BAT54C (C37704, pins 1 to 3), fed through 680 ohm, 680 ohm to the gates, 100 k pull-down), not to V5: while the Due's 3.3 V falls, no op amp can push current through a switch into the Due.

No shield source connects to a control pin: D2 to D8 see only FET gates. A1, A0 and A2 meet a series FET
whose gate is at 0 V unless D2 is high. With the Due unpowered D2 is 0 V, so the switches are off
whatever V5 does; this rests on datasheet figures that do not depend on any supply (IDSS 100 nA, gate
threshold at least 0.5 V, at 25 C), not on a chip's behaviour with its supply partly up. DAC0 and DAC1
have only resistors and op-amp inputs behind them: 47 k, with 150 k to ground and 33 k to the input. Even with that input
stuck at the rail, a pin of an unpowered Due takes under 38 uA, so the PR-1 bound uses no op-amp figure.

In reset the Due's pull-ups hold D8 high; D2 is pulled down by 4.7 k (at most 0.28 V against a 50 k
pull-up, below the 0.5 V minimum threshold): rail off, switches off. Firmware sets the other controls
first, then drives D8 low and D2 high, and waits 10 ms or more (Si5351A power-up, TRDY max). I2C is
bit-banged, inverted and write-only: there is no ACK check. At start-up, in receive, firmware sets CLK2 to the LO +
30 kHz and the host must see that line at 30 kHz; without it the clock chip or the receive path is not working.

## Choices changed by the review

- Receive low-pass retuned (`sim/bbopt.py`): RX-6 and RX-10 are both met with the same op amps.
- Transmit: DAC divider and gain reset for a held, staggered drive; bias raised from 1.15 to 1.245 V.
- The host corrects I and Q together, so a fixed quadrature or gain error is nulled; only its drift from 25 C counts.
- Receive gain is judged after the one-time calibration above; 29.7 MHz needs it.
- TX-9 limits transmit to the ISM bands, so the filters' gaps between bands no longer carry transmit.
