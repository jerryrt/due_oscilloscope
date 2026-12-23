# SDR shield: architecture, revision 13 (I2C by a second 74HC14, break-before-make enables, whole host record)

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
  X[25 MHz crystal] --> S[Si5351A] -->|CLK0, CLK1 in quadrature| M
  V5 --> LDO["3.3 V rail, enabled by D2 high and D8 low"]
  CTL["D3, D4, D5"] --> LOG["74HC14 + diode-OR: at most one of RX, TX"] --> M
  SER["D6, D7"] --> OD["Q7, Q8 open drain, 1.2 k pull-ups to the rail"] --> S
```

## Receive gain calibration: once per board (needed at 29.7 MHz)

The mixer's four channels switch with delays the datasheet bounds only one by one, so I and Q can differ by
6 dB at 29.7 MHz. Moving CLK1 (the Si5351A phase register) makes I's two time slots longer and Q's shorter,
or the reverse. One code step at 29.7 MHz is 0.30 ns, about 0.6 dB. Receive gain (RX-5, RX-1) is judged after this.

- **Who and when:** the host, once for each board, after assembly (again only if the mixer or Si5351A is replaced).
  No instrument. HIGH jumpers fitted, nothing on the antenna port (the expected levels assume it open).
- **Set-up:** carrier 29.7 MHz, receive, **low gain**. PLLA 831.6 MHz divided by 28 (CLK0/CLK1), MS_INT clear on
  both; CLK2 on from PLLB, 831.88 MHz / 28 = LO + 10 kHz (AN619 registers 165 to 170 (check)). SDA is released on
  every ninth clock, D7 driven **low** there (the part answers).
- **Register note (SD-38, review 16):** the MSx_INT bit of the CLK0 and CLK1 multisynths is **cleared** (the phase offset needs fractional-capable multisynths), and the PLLs are reset after the whole table is programmed, not before.
- **After every code write:** reset PLLA (register 177 bit 5), wait 1 ms, then take readings until two in a row
  agree within 0.1 dB in I/Q; ten without agreement fails the board. SDA is write-only, so lock cannot be read.
- **One reading:** A1 (I) and A0 (Q) at 500 ksps a channel over **200 whole cycles** of 10 kHz (10,000 samples,
  20 ms), each fitted at 10 kHz. It is **rejected** if any sample is outside 0.05..2.75 V (clipped, SD-42) or either
  line is under the **floor, 20 mV peak** (45 to 101 mV expected); three rejections fail the board. **Control:**
  with CLK2 off each line must be under 5 mV, or the floor proves nothing. On the first boards log both, tone off
  and on (`bench-plan.md`).
- **The code** is `delivery/calib.py`: `calibrate()` (reading, search, rewrite of the winner, record), `store()`,
  `load()`, `tune()`, `tune_code()`. The host supplies three functions that talk to the Due (write code, tone on/off,
  capture); no firmware is written. `drive.py` and the simulation use the same file.
- **Search:** start at code 28 - round(1.6 x signed I/Q in dB) held to 19..37, step while |I/Q| falls. Only the
  codes 19..37 are used: at an end the best legal code is kept. **Tie rule:** of the codes whose |dB| is within
  0.1 of the smallest read, the one nearest 28. **Write check:** each legal neighbour of the result (at an end,
  the inward one) differs from it by +0.3 to +0.9 dB upward in code, as a signed difference, so a reversed slope
  or an ignored write fails the board. The winner is then written again and must read within 0.1 dB.
- **What is stored:** the signed time shift t = (best code - 28) x 0.30 ns (1 / (4 x 831.6 MHz)), for that board.
- **Who applies it:** at every tune in receive the host computes code = N + round(t x 4 x N x LO), held to
  N-9..min(N+9, 127); the Due firmware writes CLK1's phase register (166, 7 bits) and resets PLLA. In transmit:
  code N, CLK2 off. N is the even output divider, at most 118 (so N+9 fits the register). Image correction comes after.

Simulated over the mixer's 2048 delay corners with this procedure (tone's fundamental only; no ADC noise,
harmonics or clock drift): -2.09..-0.41, -0.75..+1.36 and -1.66..+1.87 dB at 6.765, 13.56 and 29.7 MHz
(`sim/s15/calgain.py`, `sim/evidence/calgain.out`; 160 cases end at code 19 or 37,
none fails the write check, up to 1.94 dB of I/Q is left in such a unit). **All parts at their worst together (a warning under SY-23):** mixer delays with the clock chip's duty and skew
corners, 16,384 cases, give -3.79..+0.57, -2.78..+2.35 and -3.41..+2.87 dB, outside ±3 dB, with up to 5.7 dB of
I/Q left. The shortest mixer select state can then be 1.8 ns at code 19, under the switch's delays, so a channel
may fail to open (`sim/s17/corners.py`). Either part alone at its corners passes. Assumed, to check on the bench: the delay difference stays after calibration (15 to
35 C, supply) and the Si5351A's offset repeats after a PLL reset. TX-8 during the calibration tone: the tone exists only in calibration (29.7 MHz, HIGH
jumpers), so that is the state judged: -48.8 dBm over 200 µs after 100 µs (`sim/s14/tx8cal.py`); no tone state exists
at 13.56 MHz. `delivery/drive.py --cal` and `--trim CODE` model it. `delivery/test_calib.py` tests the host code.

## RX and TX are never on together

D3 (RXEN) and D4 (TXEN) are each read once by a 74HC14 Schmitt inverter (U_LOG, 3.3 V rail), and a second inverter
makes the opposite polarity from that same bit. A mixer output enable (active low) is the diode-OR (one BAT54C,
4.7 k to ground) of one output of each line's pair: `rxen_n = not RX or TX`, `txen_n = not TX or RX`, with 220 pF
to ground on each enable.

**By construction, and by enumeration rather than a sweep.** Whatever the input level, threshold or history, each first
stage is in one of two states, and the enables follow from those four states alone: RX only gives (on, off), TX only
(off, on), and the two equal states (off, off). No state has both low, so no threshold pair, equal sources, a source
sitting on a threshold or a slow edge can produce it; the one thing left to show is that the *levels* stay legal with
the loads the circuit puts on them. `sim/interlock.py` (step 20) takes the logic out of the circuit and models the
74HC14 as a Schmitt trigger with a state (VT+ above VT- by at least 0.2 V), a delay, an output resistance and clamps:

- **A, static, 192 states**: four stage states x rail 2.3, 2.45, 2.7, 3.0, 3.3, 3.6 V x output resistance 130 to 1320 ohm x the
  diode typical and at the sheet's maximum drop (BAT54C 0.32 V at 1 mA, a pulsed 25 C figure; the circuit runs at 15 to 35 C ambient).
  Never both below the mixer's VIH (2.0 V; 1.7 V under 2.7 V); ON at most 0.000 V, OFF at least 1.759 V. **The failures above 660 ohm are
  not ignored any more**: the script finds, per state, the largest output resistance that keeps the OFF enable at VIH. The worst state is
  the idle one with **one** source per OFF enable (the step-20 figure of 1800 ohm came from the state with two diodes in parallel):
  847 ohm at 2.3 V, 944 ohm at 2.7 V and 2,354 ohm at 3.3 V (both commands low; the transmit-only and receive-only states have two sources in parallel and allow 1,800, 1,978 and 4,799 ohm). The bound for the part: the sheet's only loaded row is 4.5 V, 4 mA, VOH 3.84 V at 85 C, 165 ohm; the output
  resistance of a CMOS inverter scales with 1 / (VCC - Vt), so about 2.6 x at 2.3 V (425 ohm) and 1.5 x at 3.3 V (250 ohm) *(an
  assumption, check at bench 8a)*; the test requires the margin to 660 ohm. **There is no sheet row for the 74HC14's loaded
  output at 3.3 V or lower**; bench 8a measures both levels against 2.0 / 0.8 V at the normal rail and 1.7 / 0.7 V under 2.7 V.
- **B, transients with true hysteresis, 64 delay and threshold corners**: swaps both ways with the edges 0, 100 and 300 ns
  apart in either order, 2 us apart (the firmware's order) and slews of 10 ns, 1 us and 100 us, a delay of 3 or 155 ns on
  each of the four stages independently, threshold pairs at both ends of the sheet's bands; both lines held at 0.9 to 2.36 V
  (1.0, 1.22, 1.5, 1.516 ...) from four histories (1024 cases). Both enables below VIH at once: **0 ns in every run**, and none
  after 6 us in any hold. The 220 pF is the break-before-make: an enable turns on through 4.7 k (1.33 us to fall under
  0.8 V ideally from 2.9 V, 2.02 us for the discharge alone with the tolerances and 300 pF at most (4747 ohm x 300 pF x ln(3.3/0.8)), 2.4 us with the two logic stages' 155 ns each added) and off through the inverter and a diode (tens of ns). With the previous 22 pF a 1 us slew gives 2 ns of overlap in
  the same test, so the measure can fire; with the cross diodes removed it reports 43.6 us (`sim/il_mut.out`).
- **C**: both Due pins released together (a reset) from RX and from TX: both enables settle at 2.91 V (off), 0 ns both on. The
  rail falling to 0 in 50 us or 2 ms with the controls in each state: **both enables go below VIH only when the rail is 2.0 to 2.04 V or
  less**, under the mixer's 2.3 V minimum; the rail rising: from 2.00 V (receive, transmit) or 2.04 V (idle, released) up.

**What remains, and what was done about it.** The test reports the swap overlap and now fails on any: the simultaneous swap
(both Due bits written in one instruction) is 0 ns at the regulated rail (3.234 to 3.366 V) with the delay capacitors at 176 pF
(220 pF at -20 %, the BOM minimum) and the pull-downs at 4,653 ohm; **below the regulated rail it is not 0**: 20 ns at 2.45 V and 118 ns at 2.7 V
(thresholds held at the 3.3 V values, which is pessimistic), 32 ns for the reviewer's 209 pF case at 2.7 V. So: no direction change is
commanded below the regulated rail (the firmware starts only after the rail is valid and 10 ms old), and **every change leaves both commands low for
10 us, which is 4 times the 2.4 us the enable needs to fall under 0.8 V (2.02 us for the discharge alone: 4.7 k +1 %, 300 pF at most, from 3.3 V, plus the 310 ns of the two logic stages; the CSV said 1 us, and 220 pF
alone needs 1.33 us)**. With a gap the overlap is 0 ns at every rail tested.

**Owner decision SD-40: the brief overlap at a 2.5-3.0 V rail is accepted (up to about 220 ns by the reviewer's replay; section D of `sim/interlock.py` gives 0 ns and the difference is not explained, so the reviewer's figure is the one used); the firmware never changes direction there. It is measured on the first boards before use with a Due (`bench-plan.md` D2).**

*Loss of V5 while transmitting, a reset, and a rising supply, with asynchronous controls and RF present.* What the diode-OR guarantees at a rail
below the mixer's 2.3 V minimum is nothing, and the chip's own conduction there is unspecified. What the circuit has to guarantee there is not
exclusion but **that no Due pin is driven**: the switches on A1, A0 and A2 are off (gate node at 0 V once D2 or the rail is lost) and DAC0 and DAC1
have only resistors, so a both-on mixer at a collapsing rail connects the shield's own transmit path to its own receive path and nothing else.
The 32 protection and 46 extreme runs include transmit, both supply orders, the Due's reset, the rail falling in 50 us and 1 ms and rising in
50 us, with 13.56 MHz at +10 dBm: pins never below -0.2 V (`results.md`). The rail-decay and rail-rise tests of the interlock report the range
in which both enables sit below VIH: from 2.00 to 2.04 V down on the way down, from 2.00 V (receive, transmit) or 2.04 V (idle, released) up. TI's advice (OE pulled up to the supply during power
transitions) cannot be applied to a diode-OR that needs its pull-downs; **a hardware inhibit was weighed and not added**: every circuit that
forces the enables high below the mixer's minimum rail needs a comparator or a second supervisor (an extra extended part, about 0.6 USD a board
in loading fee at 5 boards, past the cost limit's 0.34 USD margin), and what it would protect is the transmit-to-receive connection of a
collapsing rail, which the pin runs show is harmless to every Due pin. The options and their costs are in `STEP21.md`. The mixer's own disable
adds up to 5.4 ns (TI SCDS039K 5.5 ns max).

**Levels, from the sheets:** D3..D5 need only cross the 74HC14's thresholds, VT+ at most 2.36 V and VT- at least 0.61 V
at 3.3 V *(interpolated between the sheet's 2.0 and 4.5 V rows, so valid if the thresholds are monotone between them; the
exclusion above does not depend on them)*. The enable's OFF level is rail minus the inverter's loaded drop minus the
diode's, above.

## Due lines, reset levels and firmware order

D3..D7 each have 4.7 k to ground at the pin: in reset (the Due's 100 k pull-ups, 47 k as stress) they are at 0.15 to
0.30 V, under every input threshold and gate threshold (0.5 V least). D2 has 4.7 k (same level), D8 1 M (high in
reset: rail held off). D8's gate node has 200 pF to ground (Cpo): without it Q3's falling drain pulled the released pin to -0.47 V at
shutdown, past the SAM3X's -0.3 V; with it -0.11 V. D3..D5 reach U_LOG through 4.7 k, which holds the current into its input clamp under 0.6 mA if
a line is ever high with the rail off.

1. Start, in this order: the DACs idle, D3, D4, D5, D6 and D7 low (the I2C lines released), D8 low, then D2 high. **D5 high (low gain) only after the rail is up, including the entry to the low-gain idle state**: with the rail off, D5 high puts about 0.58 mA through the 74HC14's input clamp
   into the rail node (4.7 k, 3.3 V less a diode drop).
2. Wait until the rail is up plus 10 ms (Si5351A TRDY is counted from a valid supply), set D5 high and wait 10 ms for the gain switch, program the clock chip, reset
   the PLLs. **Start-up check, only here:** enable receive (D3 high, D4 low) with CLK2 at LO + 30 kHz, confirm the 30 kHz line, **then switch CLK2
   off before service and before any transmit**; the tone state is a second receive state, TX-8 is judged in it (`sim/s14/tx8cal.py startup`). I2C is write-only, so this proves the
   chip and the receive path, not every later write: **transmit is refused (the host does not raise D4) until a tune check has passed, and the check does not read the clock chip back**: SDA is not read back (D7 only drives the insulated gate of Q8; the chip's SDA is never an input of the Due, and D9 is not used), so "the clock chip is read back" cannot be done on this board without a new sense path. The check is made of what the receiver sees. At every tune: the whole register table is rewritten (never only the changed registers), the PLLs are reset, and the host then runs the **tune check in receive with D3 high and D4 low**: CLK2 is set to LO + a line offset that is **new at every tune** (31 kHz plus 1 kHz times a counter that runs 0 to 6 and wraps, `calib.tune_offset`, so it is never the start-up tone's 30 kHz and never repeats on the next tune; **the output divider is chosen per carrier, `calib.tone_div`**: 118 at 6.765 and 6.78 MHz, 60 at 13.56 MHz, 28 at 27.12 and 29.7 MHz, which keeps PLLB at 800, 816, 760 and 832 MHz inside the 600 to 900 MHz the VCO needs, where the fixed /28 gives 191 and 381 MHz; `drive.py --tune N` makes the same line for the simulation), and the line has to appear at that offset in the I/Q capture within 500 Hz of the offset and with an amplitude of at least 20 mV (45-101 mV expected, as in calibration), and no line may appear at the previous tune's offset. **What this detects:** a tune whose last write did not reach the chip (the old offset would still be there), a CLK2 divider or output enable that is wrong, a CLK0/CLK1 pair that is not at the commanded LO or whose phase code is wrong by enough to move the image by more than the calibrated margin (the same capture reads the image line), a PLL that is not running (no line), and a bus that is stuck (nothing changes). **What it cannot detect:** an LO that is wrong by the same amount as CLK2 (a common-mode error of the VCO, for example a wrong crystal trim: the line stays at the offset and the carrier is off by the error), a CLK0/CLK1 output that is off or wrong while CLK2 is right, a transient loss of PLL lock after the check, and the absolute carrier frequency and its harmonics. The first transmission at a carrier is therefore made only after one external frequency and spectrum measurement (RTL-SDR on the antenna port through 20 dB, TX-2 and TX-3), under SY-19, and the TX-1 power check of the bench plan stays a bench measurement. A read-back of the status register (both PLLs locked, no loss of signal) is the stronger check and is **the owner's option**: it needs a protected sense path (D9 through 100 kohm from the chip's SDA to a Due input, about 0.01 USD, a new control in `header.csv`, and PR-1 and the unpowered-Due cases proved again for that pin); it is not built. The check is made before D3 may be raised for service: D3 high here is the check's own enable, with D4 low.
**Tune-check procedure and thresholds (step 29, review 16).** (a) The CLK0/CLK1 pair is the **final transmit phase code N of this carrier** (the one the transmission will use), not the receive code. (b) The capture is **20 ms (10,000 samples a channel, 500 ksps)**: the line spacing of 1 kHz is 20 bins, so the offset, the previous offset and the image (at minus the offset) are resolved; the readings are fitted whole-cycle as in calibration. (c) A1 is converted first and A0 **0.95 us later**; the Q channel is phase-corrected by that delay (0.035 cycle, 12.7 degrees, at 37 kHz) before the image line is read. (d) Pass: the line within 500 Hz of the new offset and **at least 20 mV peak** on I and Q; the **image line at least 20 dB below the line** *(own)*; **no line above 5 mV peak at the previous tune's offset** (the calibration's own off level, so a stale write is seen); (e) CLK2 off, a second capture: **no line above 5 mV at the offset**, before D4 is raised, so a tone cannot ride into a transmission. (f) Limits of what it proves, said plainly: an error of the LO under 500 Hz **passes** (the window is 500 Hz, the same as RX-9; a stale LO 500 Hz away can pass), so the check shows that a tune reached the chip and is running, not that the carrier is exact; the first transmission still follows the external measurement above. The **start-up check** keeps 30 kHz and the first tune check uses 31 kHz, so the first tune cannot be satisfied by the start-up tone's line. Verified on the model for every carrier and counter value (`delivery/test_calib.py`), not on a board.
3. Service: D3 or D4 high. **Changing direction:** drop the one that is high, wait **10 us or more** with both low (the enable needs 2.4 us at most to fall under 0.8 V), raise the other. Gain: change, wait
   10 ms. Transmit only when the owner has allowed it (SY-19).
4. Shutdown, from any state, in this order: D4 and D3 low, the DACs to idle, D5, D6 and D7 low, **then D2 low explicitly, then D8 high**. D8 high alone
   does not remove the switch gates' drive (the gate node follows D2), so D2 is dropped by the firmware, not left to the rail.

**I2C (step 21: the standard open-drain bus).** D6 and D7 drive the gates of two DMG1012T (Q7 for SCL, Q8 for SDA); each line has a
**1.2 k pull-up to the switched rail** (1.188 to 1.212 k with the tolerance), which is what the Si5351A's Table 20 asks for (external pull-ups, 1 k or more).
A high on the Due pin pulls the line low, so the lines are inverted and released when the pin is low or floating (4.7 k to ground). The
gate takes no current, so an unpowered shield costs the Due's pins nothing, and nothing ever drives the chip's pins from a switching output (the
step-20 drive did, and its rating rested on an inverter at 2.0 V). The Due never reads SDA; the device's ACK pulls the line low against 1.2 k: 2.5 mA at
most with the rail at 3.366 V (the sheet: 3 mA at VOL 0.4 V, Table 9; the pull-up must not be below 1 k at -1 %, 990 ohm gives 3.0 mA). Rise is the pull-up's
(0.8473 x 1.212 k x C: 103 ns at 100 pF, 257 ns at 250 pF, against 1000 ns for a rise), fall is the transistor's (the 70 to 30 percent fall at the pin is
nanoseconds; the DMG1012T's gate is driven direct by the Due pin). No clock row rests on a typical switching time: the Si5351 pins are rated 100 kbit/s by
Table 9 and used at 50 kbit/s; the gates are not clocked parts.

*Firmware timing (half periods of 10 us, 50 kbit/s against the part's 100 kbit/s):* START: SDA falls, SCL falls 10 us later; each bit: SCL falls,
**D7 changes 2 us later** (the standard's data-valid time is 3.45 us at most), SCL rises 8 us after that and falls 10 us later; ninth clock: the master
releases SDA 2 us after SCL falls and the device holds it low for the ACK; after the ACK clock the next data change is 2 us after SCL falls (the device has released; `sim/i2c.py` drives it 2 us after, with the ACK validity checked);
STOP: SDA low 5 us after SCL falls, SCL rises 5 us later, SDA rises 10 us after that; at least 15 us before the next START. **At the pins** (`sim/i2c.py`: two
bytes, 0xC0 whose last bit is 0 and 0xA5 whose last bit is 1, ACK turnaround of 1 and 3 us, STOP, the bus-free gap and the next START; 64 corners: rail 3.234 and 3.366 V with the pull-up
at the matching end, bus 50, 100, 150 and 250 pF per line, gate threshold 0.5 and 1.0 V, Due edges of 10 and 200 ns; every time measured at 30 and 70 percent of the rail on the
edge that gives the least): SCL and SDA rise 0.066 to 0.273 us (0.273 at 250 pF), fall at most 0.007 us, SCL low at least 10.03 us (limit 4.7), SCL high at least 9.50 us (4.0), data setup at least 7.73 us (0.25), data hold at least 1.99 us (0.3), **data valid at most 2.50 us after SCL falls (limit 3.45)**, START hold at least 10.0 us (4.0), STOP setup at least 9.73 us (4.0), bus free at least 14.5 us (4.7), ACK level 0.320 to 0.339 V (0.4); `sim/evidence/i2c.out`. **The bus capacitance is a layout limit and the limit is a simulated one: 100 pF per line is the design figure (the pins are 4 pF each,
Table 9), 250 pF the largest value run, probes included; nothing above it is claimed.** Bench 8b reads the lines at the pins.

## Shutdown and the supply

A released pin is not driven below ground: its 4.7 k takes the gate or clamp capacitance's current. The regulator is
modelled as a source only, with every 100 nF supply capacitor in the circuit. The rail is not always dead in reset:
while V5 ramps first it reaches up to 1.9 V for a moment. Bench checks: an actual power-off, and D2's level with the
gate fed at full swing. D2 is a Due output: with about 1 mA of load (4.7 k pull-down, the two gates and Qk's base) it may sit below 3.3 V.
**Whole-circuit RX-5 against D2.** D2 is a Due output behind its own output resistance (about 50 ohm *(check)*) into the 4.7 k pull-down (Rpe), the gate-clamp base
and the two gate resistors, so the **node** is lower than the source: 3.234 V behind 50 ohm gives about 3.200 V on the pin, and the PW-6 floor of a 3.20 V Due rail gives about 3.17 V.
Every level below is the voltage **at the PWR_EN node** (the simulation holds it directly, `delivery/drive.py --d2`), 13.56 MHz, high gain, nominal, full scale 1.1 V peak about 1.65 V at the pin, 0.55 to 2.75 V (SD-42)
(`sim/evidence/j_rx5d2_*.out`):

| D2 node | residue (limit -30 dBc) | |
|---|---|---|
| 3.234 V | -51.5 | the regulated-rail source with no load |
| 3.2 V | -51.5 | the same source behind 50 ohm |
| 3.17 V | -51.5 | PW-6's 3.20 V Due rail behind 50 ohm; **a diagnostic level (SD-39), reported and not judged**; the gain at +100 kHz is within 1 dB of small-signal at every level (checked in `summary.py`) |
| 3.0 V | -51.4 | reported (a Due rail below PW-6) |

History at the earlier full scales, kept for the record: 1.6 V, -33.3 / -31.4 / -29.9 / -24.0 dBc at 3.234 / 3.2 / 3.17 / 3.0 V; 1.35 V (SD-41), -53.2 / -53.2 / -53.2 / -33.4. With the 1.1 V full scale of SD-42 the gate has more room still, and the residue no longer depends on D2 over this range. **`summary.py` flags (does not fail) any reported level above -30 dBc as an SD-39 flag**, so a regression at 3.17 V is visible. The comparison of variants below was made at 1.6 V and is kept for the record.
What was tried, every change at no cost (no new part type, none dearer), judged against PR-1 (limit 100 uA per 100 us) at its worst cases:

| change | RX-5 at 3.17 V | PR-1 | result |
|---|---|---|---|
| step-20 clamp, Rgf 680 (the circuit) | -29.9 | 26.59 / 29.20 uA (50 us falls, extremes), 15.83 (protection) | RX-5 short by 0.1 dB at the PW-6 floor |
| Rgf 330 | -31.9 | **108.38 uA** (extreme `fall_i_50us`, found in the complete run `sim/evidence/extremes.out`; the 1,000 us case alone read 32.47) | **fails PR-1** |
| Rgf 270 | -32.6 | 56.24 (1,000 us case only; 50 us not run) | **not usable: the 50 us case was not run and Rgf 330 failed it** |
| Rgf 220 | -33.3 | 100.70 (1,000 us case) | fails PR-1 |
| Rgf 150 | -34.8 | 315.95 (1,000 us case) | fails PR-1 |
| Dk1 as a 1N4148W (gate +0.3 V more) | -42.4 at 3.2 V | 3,647 uA (extremes), 270-279 (protection) | fails PR-1, as the withdrawn step-21 diode did |

Lesson recorded: a variant screened on one extreme (the 1,000 us fall) passed and the complete run failed it on the 50 us fall; any gate-clamp change needs all 46 extremes and the 16 current protection cases.
**Untried candidate:** Rgf about 470 ohm (between the 680 that passes at 26.6 uA and the 330 that fails at 108 uA, both on the 50 us fall); expected RX-5 gain about 1 dB, so it would not by itself give 3 dB. It needs the complete extremes and protection runs, which this step's time did not allow.

The gate drive is the only lever that matters: the series switches sit near their threshold at the signal peaks (about 3.1 V on the pin), so every 0.1 V of gate is about 4 dB,
and PR-1 (a gate that stays a diode drop above the Due's rail while the Due is unpowered) is the cliff on the other side, and it is steep (29 to 100 to 316 uA across 330, 220 and 150 ohm).
A larger pull-down on D2 helps only 10 to 17 mV and risks the gate turning on at the Due's reset (its pins hold weak pull-ups), so it is not used. **Owner decision SD-39: the design and the RX-5 limit stay, the loaded D2 and RX-5 are measured on the first five boards before the board is trusted with a Due in a radio setup (`bench-plan.md` D1).** The Due's real
loaded D2 (bench 21). There is **no automatic failure at any D2 value** (SD-39 and SD-42): 3.17 V is a diagnostic reference. At the 1.1 V full scale the simulated residue is -51.4 dBc even at a D2 node of 3.0 V; the board passes or fails RX-5 on its measured +-1 dB compression and -30 dBc residue at the measured D2 over supply and temperature (D1), and a failure there is recorded with its D2 and reported to the owner, who decides among the options then (a D2 buffer, about 0.6 USD, over the 0.35 margin; a lower full scale; a lower residue limit).

## 5 V current (100 mA)

| Mode | Model: resistive loads | Amplifier output current | Chips | Total |
|---|---|---|---|---|
| reset (rail off) | 0.5 | 0 | 0 | 0.5 mA |
| idle | 5.1 | 0.1 | 69.2 | 74.4 mA |
| receive, low gain | 5.1 | 1.3 | 69.2 | 75.6 mA |
| receive, high gain | 5.1 | 0.8 | 69.2 | 75.1 mA |
| transmit | 5.1 | 3.9 | 69.2 | 78.2 mA |
| calibration | 5.1 | 0.1 | 69.2 | 74.4 mA |

Chips at their datasheet maxima: Si5351A 35 mA plus 3 outputs x 5.6 mA, 20 TLV9064 channels x 0.8 mA, 0.2 mA for
the regulator and the logic, and 1.2 mA for U_LOG's outputs into the 4.7 k pull-downs (not in the simulated model); each I2C pull-up draws 2.75 mA from the rail while its line is held low, which happens only while the clock chip is being written (not in any row). The Due's pins also feed the 4.7 k pull-downs, 0.7 mA each when high (from the Due's
rail, not the shield's 5 V). The first two columns are simulated (`sim/s15/supply.py`, `sim/evidence/sup_*.out`, final circuit; nominal parts, 5 V, 100 us
windows, the model's lumped 55 mA removed, amplifier outputs' sourced current added).

## Physical circuit

`delivery/netlist.csv` is the frozen circuit: every part, pin number, pin name and net, including the eleven 100 nF
decoupling capacitors (one per supply pin, Cdc11 at U_LOG pin 14), the SMA, the two 2x3 jumper headers and seven stacking headers: every
Due edge-header pin passes through (MC-9), `delivery/pin_map.csv`. The Due's 6-pin SPI header is left unconnected, no
part (owner, 2026-12-21; its clearance: `layout-notes.md`). `sim/netlist.py` writes it from `circuit.cir` and `parts.csv`. Footprints are not drawn.

## Blocks

| Block | Part |
|---|---|
| Quadrature LO | Si5351A with a 25 MHz crystal, trimmed in software (below), CLK1 offset by a quarter period in its phase registers (no flip-flop). The offset holds only after a PLL reset, so firmware resets the PLL after every retune; idle and reset: clock outputs disabled low and mixer disabled |
| Mixer | SN74CBTLV3253DR (C543079); 33 + 10 ohm in each receive and transmit leg; biased at 1.245 V |
| Op amps | 5 x TLV9064IDR (C388176, SOIC-14) |
| Filters | high-pass plus 5th-order elliptic low-pass, C0G, one inductor value: 560 nH, Fenghua FHW0805UCR56JGT (C139264), 16 a board. BASE for carriers below 8 MHz, LOW to 14.35 MHz, HIGH above |
| Due pin isolation | one DMG1012T-7 (C20512) in series with each of A1, A0, A2, source at the Due pin; gates fed by an AO3401A (C15127) that a fourth DMG1012T drives from D2, clamped to D2 + about 0.95 V (below). DAC0, DAC1 have no switch: 47 k, then 150 k to ground and 33 k to the input |
| Controls | D3 RXEN, D4 TXEN, D5 GAINL (high = low gain) through 4.7 k into a 74HC14 (C5605) and diode-OR (above); D6 SCLN and D7 SDAN drive the gates of Q7 and Q8 (DMG1012T), open drain with 1.2 k pull-ups to the rail, so these two are inverted. SDA is not read back (the tune check of the start-up section replaces the read-back); D9 is not used |
| Rail enable | three DMG1012T-7 (on-resistance stated at 1.8 V gate drive, threshold 0.5..1.0 V): LDO enable is high with D2 (PWR_EN) high and D8 (PWR_OFF) low |
| Rail | ME6211C33, 4.7 uF |

## Parts and assembly

`delivery/bom_jlc.csv` lists every placed part with its factory number, class and stock (JLCPCB parts search,
2026-12-21). 298 placements, 13 extended part types. Values the factory has only as extended parts are made from
two to four basic ones (for example 43 = 33 + 10 ohm, 470 pF = 220 + 220 + 30 pF). Solder by hand: SMA, jumper
headers, stacking headers (`delivery/netlist.csv`). Board area is not checked (no layout).

## Frequency accuracy (RX-1, RX-9, SY-24, TX-9): crystal, trimmed once per board and yearly

**What is judged and met:** the LO steps (1 kHz or finer) and the synthesis (`lo_hz` within 0.43 Hz of the request).
**What the hardware can promise is less.** The interface's 500 Hz at 29.7 MHz is 16.8 ppm. Y1 is Hosonic
E3SB25E00000DE (C5241163) on the Si5351A's XA/XB: 25 MHz, 10 pF (the chip's internal load, register 183), ESR 50 ohm at
most, ±10 ppm at 25 C, ±10 ppm over -20..70 C referred to 25 C, aging ±2 ppm in the first year.

**Trim** (the owner accepts the procedure; it does not change RX-9): with the crystal itself at 25 +- 1 C (a thermocouple at Y1), CLK2 is programmed
with ppm = 0 for 29,710,000.136 Hz (`calib.clk2_hz()`, the synthesiser's own value and not the 29.71 MHz asked) and read at the antenna
port by an SDR receiver whose own offset was read the same day against a broadcast time signal and removed.
**One host path:** `calib.calibrate(write, tone, capture, measure)` returns the *whole* record, code and ppm together, after
the search; `calib.store()` checks it (types, ranges, slope, a code other than N strictly better than N, a record at N only if neither neighbour could read better by more than the tie, which bounds |I/Q| at N to 0.6 dB: n = code = 28 with +5.0 dB twice is refused, exactly the six
keys, JSON text built whole first) and replaces the file atomically. The operating host takes every tune from `calib.tune()`:
it refuses a mode, a carrier outside 6.765 to 29.7 MHz, a divider that is not this board's, a board name that is not non-empty text, a calibration file that is not a table of boards
(a JSON list indexed by 0 is refused), a board without a record, and a transmit carrier outside the guarded ISM bands. `drive.py --record FILE --board NAME` uses that path, corrects CLK0/CLK1 and CLK2 for the board's crystal, and
takes the code from the record, except with `--cal` (a re-search: ppm only); `--startup` is CLK2 at LO + 30 kHz, the start-up
check's second receive state. `--ppm` without a record is a model input for simulations and no operating path reaches it.
**The four callbacks the host supplies** are `write(code)`, `tone(on)`, `capture()` and `measure()`; `measure()` reads **raw CLK2**: programmed with ppm = 0 and no record (`drive.py --cal` without `--record`), the trim receiver already corrected, Y1 at 25 +- 1 C; `drive.py --record ... --cal` applies the stored ppm
and is for a re-search of the code, **not for a raw retrim**. The raw measurement and the open-port phase captures (J3 open against the receiver through its pad) are two separate steps, so J3 is not both open and receiving. A tune without a record
(`--ppm`, no `--record`) is simulation only; no operating path reaches it, TX least of all. **Yearly:** store what `retrim()` returns (`record = calib.retrim(record, hz); calib.store(path, board, record)`); it keeps the phase code. `calib.retrim(record, measured_hz)` makes a new ppm from one CLK2 reading and keeps the phase code. `delivery/test_calib.py`
holds all of it.

| Residual after the trim, worst case | ppm | Rests on |
|---|---|---|
| Temperature, 15..35 C | 10.0 | datasheet |
| Trim at 24..26 C instead of 25 C | 0.5 | **assumption:** under 0.5 ppm/K near 25 C (an AT cut's curve; not on the sheet, cut not confirmed) |
| Aging until the next trim | 2.0 | datasheet, **first year of the part's life only** |
| Reference and reading | 1.5 | **assumption:** SDR's offset known to 1 ppm (maker's figure) plus 0.5 reading |
| Load: chip's internal capacitance over temperature and supply, drive | 1.0 | **assumption:** not specified |
| Sum | 15.0 = 446 Hz at 29.7 MHz | |

**Owner ruling (step 20, RX-9 and SD-38):** the clock's frequency error is judged after a trim of each board against a
receiver, stored and applied by the host; drift with temperature or age is corrected by repeating the trim. The 500 Hz
limit is unchanged. So this design states the procedure (above), the stored record (`calib` record, ppm and code), the 500 Hz
guard (`TX_GUARD_HZ`, transmit only inside an ISM band less 500 Hz) and what a retrim needs (a bench step in
`bench-plan.md`: crystal at 25 +- 1 C, CLK2 read by the trim receiver, `calib.retrim()`). The table above is the honest
statement of the error left after a trim, **not a guarantee**: 15.0 ppm (446 Hz) on three stated assumptions, 24.5 ppm
(728 Hz) without the slope one; untrimmed the crystal alone is up to 30 ppm. No claim is made that 500 Hz holds between trims
without them; a board that has drifted is retrimmed. No TCXO route is pursued.
**Transmit:** 500 Hz or more inside an ISM band.

## Power and pin safety

**Gate clamp.** The switch gates go to the Due's D2 level plus about 0.95 V (SS8550 with its base on D2 and one junction of a BAT54C (C37704, pins 1 to 3), fed through 680 ohm, 680 ohm to the gates, 100 k pull-down), not to V5. **ADC drive (SD-42, owner ruling: 2.75 V maximum at an ADC pin; the old requirement that the pin swing to 3.15 V is retired).** A fixed offset cannot serve every part at the top of the old swing: the pin cuts off at gate - Vth, a pin at 3.15 V needs the gate at least 3.15 V + Vth(max, 1.0 V) + overdrive while PR-1 needs the pin no higher than the Due's rail + about 0.45 V, and the sheet's 0.5 to 1.0 V threshold spread is the gap between the two. At 2.75 V the gate has the room. `sim/adcz.py` judges the source impedance at A1 (A0 is the same network) over **5,832 combined cases, every one at once**: D2 3.10, 3.17 and 3.366 V (3.10 V is the lowest loaded D2 the review found); the A1 switch, the Q-block driver and the AO3401A each with its own threshold at its sheet end (0.48 and 1.02 V, 0.75 V for the switch; 0.5 and 1.3 V for the AO3401A); the BAT54C and PNP saturation currents each at 0.1, 1 and 10 times the model; 15, 25 and 35 C (the junction currents follow it); V5 4.5 and 5.25 V; signal 0.05, 1.65 and 2.75 V. **Result: see results.md; every judged case at most 5 kohm, the exit status of the script is nonzero otherwise, and a control with the clamp's base grounded must fail** (`summary.py` checks the count, a finite worst value of at least 1 kohm, and the control). Reported, not judged: D2 3.0 V and a signal of 3.0, 3.15 and 3.25 V (the review's 3.0 V margin of 34 mV is why the owner chose 2.75 V). A replica clamp (a DMG1012T as the clamp's drop) passes the ADC check but breaks PR-1 when its threshold differs from the switches' by the sheet's range (3,631 uA at replica 1.0 V and switches 0.5 V): withdrawn, not usable. The clamp, with no threshold-tracking, is: while the Due's 3.3 V falls, no op amp can push current through a switch into the Due. Not modelled: the amplifier's real output stage, Roi/Roq tolerance and the Due's own pin; they are LR-4 and bench D3.

No shield source connects to a control pin. D3 to D5 see a resistor, a pull-down and a logic input (which never sources current); D6 to D8 see FET gates; D2 sees two FET gates, its 4.7 k
pull-down and the base of the clamp transistor Qk, which draws or returns that base current. A1, A0 and A2 meet a series FET
whose gate is at 0 V unless D2 is high. With the Due unpowered D2 is 0 V, so the switches are off
whatever V5 does; this rests on datasheet figures that do not depend on any supply (IDSS 100 nA, gate
threshold at least 0.5 V, at 25 C), not on a chip's behaviour with its supply partly up. DAC0 and DAC1
have only resistors and op-amp inputs behind them: 47 k, with 150 k to ground and 33 k to the input. Even with that input
stuck at the rail, a pin of an unpowered Due takes under 38 uA, so the PR-1 bound uses no op-amp figure.

In reset the Due's pull-ups hold D8 high; D2 is pulled down by 4.7 k (at most 0.28 V against a 50 k
pull-up, below the 0.5 V minimum threshold): rail off, switches off. Firmware sets the other controls
first, then drives D8 low and D2 high, and waits until the rail is up plus 10 ms or more (Si5351A power-up, TRDY
max, is counted from a valid supply, not from D2). I2C is
bit-banged, inverted and write-only: there is no ACK check. At start-up, in receive, firmware sets CLK2 to the LO +
30 kHz and the host must see that line at 30 kHz; without it the clock chip or the receive path is not working.

## Choices changed by the review

- Receive low-pass retuned (`sim/bbopt.py`): RX-6 and RX-10 are both met with the same op amps.
- Transmit: DAC divider and gain reset for a held, staggered drive; bias raised from 1.15 to 1.245 V.
- The host corrects I and Q together, so a fixed quadrature or gain error is nulled; only its drift from 25 C counts.
- Receive gain is judged after the one-time calibration above; 29.7 MHz needs it.
- TX-9 limits transmit to the ISM bands, so the filters' gaps between bands no longer carry transmit.

## Mixer current bound (step 31): why the mixer's current is not measured

TI SN74CBTLV3253 section 5.1 (SCDS039K) reads: "II/OK I/O port clamp current, VI/O < 0, -50 mA", "IIK control input clamp current, VIN < 0, -50 mA", "Continuous current through VCC or GND +-128 mA", "VI/O switch I/O voltage -0.5 to 4.6 V" with note (2) "the input and output negative-voltage ratings may be exceeded if the input and output clamp-current ratings are observed". There is no positive clamp rating and no pulse or averaging allowance in the sheet. The design does not sense these currents (no link at U_MIX, LR-15), **and the sweep below establishes no per-clamp current bound: source and FILT limits cannot show individual clamp currents (review 20).** **Step 32 narrowed the claim below to the states and paths actually simulated; it is not a universal bound.** Evidence: `sim/s31/rfbound.py`, outputs `sim/evidence/rfbound.out` (374 runs) and `sim/evidence/pad.out` (48 runs), a 4 us window after a 12 us start for 16 us total, bigben2; the long 4 ms routine and extreme rows of step 21 and 29 (`sim/s29/out`) give the slow rectified build-up on the clamp.

**The bench condition (J3 source).** The RF source on J3 is at most +10 dBm available, 2 V peak EMF behind 50 ohm, an attenuator only lowers it; it is connected to J3 and to no other pin. Its short-circuit current is 2 V / 50 ohm = **40 mA**, below 50 mA, and every watt reaching a pin came through J3 (available power 10 mW). In #11c the generator is also behind a 20 dB pad (0.2 V EMF at most, 4 mA) because the transmit stage drives J3. The bench vr supply in D2 is limited to 100 mA, below 128 mA; V5 is limited to 150 mA (bench-plan Part 1).

**Shown (only these): the 15 supply and enable states of the sweep, RF at fc + 10 kHz at 8 frequencies, the three delivered filters, 16 us windows, CLK1 held low, DAC levels fixed. Not shown, on the todo list: start, release and swap transitions; independent vr forcing; resonant stored energy and Rfb bias; CLK2 injection and transmit backdrive; S0, S1 and OE undershoot; switching supply current and ground returns; loss of the amplifier's virtual ground in receive overload or power transitions; jumper 2 at 50 MHz receive low gain (that one run missed).**

**Per state, what bounds each rating:**

| path | bound and where it comes from | peak | rating |
|---|---|---|---|
| A-pin clamp (FILT, pins 7 and 9 together), RF at J3, any state, any filter | the source is 40 mA at most; swept 1 to 50 MHz, three filters, 15 supply and enable states (V5 4.0 at 1 V steps and 5 V with the Due rail off, receive at vr from 2.0 V to 3.3 V, transmit), with the clamp at 10 ohm (delivered model) and at 0.5 ohm with IS x100; the generator peak 39.6 mA; the clamp's own peak in the 16 us windows 0.21 mA, and in the 4 ms runs (rectified build-up on Dcl1/Dcl2) 12.6 mA | 12.6 mA | 50 mA |
| B-port clamp (eight ports) | a B pin sits at the amplifier's virtual ground (1.65 V) plus the current through Rlr or Rlt plus Rlr b or Rlt b (33 + 10 = 43 ohm, 41.2 ohm at the tolerance): the pin cannot reach -0.5 V (the only clamp the sheet rates; above it the 4.6 V switch I/O limit applies, not vr + 0.5 V as an earlier text said) before the stage current is about (1.65 + 0.5) / 43 = **50 mA**. The largest port current in 374 swept runs, transmit with RF 2 V, was 44 mA (pin at -0.24 V), in transmit with the 0.2 V pad 43.4 mA, normal transmit without RF 25 to 39 mA (start-up included); no swept state reaches it; at 0 V bias 11.6 mA through 43 ohm is already 0.5 V, so a lost virtual ground is not covered | 44 mA port current, 0 clamp | 50 mA |
| VCC and ground, RF test | clamp current (A 12.6 mA, B 0) plus the chip's own supply (a few uA of select leakage; the 5.07 mA figure of the model is the whole board) | below 20 mA | 128 mA |
| VCC and ground, D2 and #8a at a bench vr | the bench supply is limited to 100 mA; the Cdc2 charge is C dV/dt = 100 nF x 3.3 V / 50 us = 6.6 mA at the fastest ramp | at most 100 mA by the limit | 128 mA |
| VCC and ground, normal operation | the board's own supply, 5.07 mA (transmit), amplifiers 0.88 / 0.58 / 3.91 mA | below 10 mA | 128 mA |

**What this does not do.** The clamp model has one diode at FILT (no B-port clamps), so the B row is a voltage argument backed by the port current peaks, not a clamp current measured; its margin is 12 percent on the largest simulated peak (44 against 50 mA) and falls with a 1 percent smaller resistor to about 11 percent. A lossless matching network can raise current over the source's 40 mA (a step-down gain of sqrt(Rs / RL)): the swept filters are the three delivered ones, not any network, and their 12.6 mA peak is the evidence; the bound is the sweep plus the 40 mA source limit, not a proof for every network. The window is 16 us, so slow build-up is read from the 4 ms rows. If a first board shows the clamp conducting (FILT below -1.0 V in #11, the stop of that row), the row stops and the owner is told, as before.

**Why no sensing.** A series current link at pin 7, 9, 8 or 16 cannot be routed: pins 8 and 16 are diagonal on the SOIC-16 (8.9 mm along the rows, 5.4 mm across) so the loop under 6 mm does not fit; a 1 ms mean hides RF peaks and the SD-40 swap; the terminal current includes normal A to B conduction and displacement, so it is not the clamp current.

**CK-1 (frequency against rated frequency), what it depends on.** The select pins are rated by TI at 4 ns (enable) and 5.5 ns (disable) at 3.3 +-0.3 V (section 5.7), so a phase of 5.5 ns suffices: 0.45 x T >= 5.5 ns is 81.8 MHz per pin, and the design runs 29.7 MHz with a shortest phase of 15.15 ns. The Si5351A is rated 2.5 kHz to 200 MHz, 45 to 55 percent duty below 160 MHz, 15 pF maximum load (Table 7, p10). Those four sheet numbers are the whole of CK-1. The capacitance budget (CLK0 and CLK1 10 pF each, CLK2 5 pF on the chip side of Rtt, the pair equal within 1 pF) is an engineering margin: it keeps the clock edge close to the sheet's 5 pF condition and the pair matched; the sheet gives the edge (1.5 ns) and the logic levels only at 5 pF, so a heavier load slows the edge by an amount the sheet does not give. The budget's select-pin allowance is 6 pF, **twice the TI typical 3 pF, an assumption of this design, not a sheet value** (TI gives no maximum). With 4 pF of other load (track 2, pad 1, reserve 1) the Si5351's 15 pF is exceeded when the select pin is above **11 pF**. Ci is measured on the first boards (LCR meter across the net with and without U_MIX; `bench-and-software-todo.md`). If it reads over 11 pF the owner is told; a reading between 6 and 11 pF spends the margin and not the rating. Neither the 6 pF nor a pair match below 1 pF follows from doubling a typical or from equal copper: the budget is measured, not certified.

## Normal switching stress (step 32): is the +229 / -220 mA spike a respin risk

**Answer: not shown to be one, on the evidence here (review 20 agreed: GO), and no copper changes.** The spike is the model's ideal 7 ohm switch discharging the port capacitances at closure. It is mainly internal charge sharing; **how much of it passes the A pins is not shown by this model** (see below).

**What was run** (`sim/s32/swstress.py`, outputs `sim/evidence/swstress.out` 162 runs, `sim/evidence/swstress_abrupt.out` 9 runs): real stimulus from `delivery/drive.py` (quadrature CLK1 delay of a quarter period, enables, filter jumper) at 6.765, 13.56 and 29.7 MHz in transmit (DAC pairs 1.65/1.65, 0.55/0.55, 2.75/2.75, 0.55/2.75 and 2.75/0.55 V) and in receive (0.1 V RF); switch turn-on as a linear conductance ramp of 0.3, 1 and 2.5 ns instead of the ideal step; the sheet's select spread for all eight channels: enable 1 ns with disable 5.5 ns (**overlap** 4.5 ns), enable 4 ns with disable 1 ns (**gap** 3 ns), and the model's 2.5 and 3 ns. The last 250 ns of each run is measured: peak, RMS and mean.

| quantity (worst over all runs, transmit) | peak | RMS | mean | what it is |
|---|---|---|---|---|
| the delivered ideal switch (`sim/evidence/swstress_abrupt.out`) | 240 mA | 12.8 mA | | per channel, internal; reproduces review 19's +229 / -220 mA |
| channel current, 0.3 ns turn-on | 65 mA | 9.2 mA | 5.7 mA | internal charge sharing plus the real load |
| channel current, 1 ns / 2.5 ns | 39 / 32 mA | 9.1 / 9.2 mA | 5.2 / 5.7 mA | |
| through a B pin: the 43 ohm branch, the only path across that terminal in the model | 37 mA | 9.2 mA | 5.7 mA | shown, in the saved windows |
| into the FILT node from outside (filter plus Rfb, both A pins together) | 44 mA | | | shown; this is the combined figure only |
| receive, any run | 1.7 mA | 0.4 mA | 0.2 mA | |
| voltages at the B ports and FILT | 0.12 to 2.54 V | | | inside -0.5 to 4.6 V; no clamp conducts |

**Internal charge against pin current: what is and is not shown.** The sheet gives Cio(OFF) 20.5 pF (A port) and 5.5 pF (B port) typical; closing a switch between a port at 1.6 V and another equalises them: about 8.8 pC in 0.04 to 0.1 ns, the 240 mA of the ideal model. At a **B pin** the model has one path across the terminal, the 43 ohm branch, so the B figure (37 mA peak) is the pin current there. **At the A pins nothing is shown to be limited by an external resistor.** Pins 7 and 9 are joined on the board; each pin's current into the chip is its bank's channel sum (the script's a7 or a9) **plus its own 20.5 pF x dV(FILT)/dt**, and one bank can discharge through the other pin with zero filter current, a pin-to-pin loop that no common filter resistor or Rfb interrupts. The jumper and Rfb measure only the combined current, of opposite sign, with clamps off. What the saved windows give: transmit bank channel sum up to 61 mA (0.3 ns, gap timing), receive 1.7 mA, combined external 44 mA; by Kirchhoff's law with equal A capacitors either A pin is then at most about 54 mA, a figure derived from those peaks and not simulated pin by pin. An added check in review 20 with the capacitor currents included at the ideal closure gave opposing pin peaks of 148 mA with only 47 mA of external drive, and 39.8 mA at pin 9 for a 0.3 ns ramp at 7 ohm; those early edges lie outside the published window. **Not shown:** the pin current including the A capacitances over the whole sweep, package and trace parasitics, the tie impedance and the pre-switch FILT voltage. The earlier statement that the pin current is bounded by the series resistors holds for the B pins only.

**What the sheet says, quoted, and what it does not.** Section 8.2.2: "Load currents must not exceed +-128mA per channel." Section 5.1 (above): 128 mA continuous through VCC or GND and 50 mA clamp. There is **no pulse allowance and no definition of whether internal capacitance charge counts as load current**; none is assumed here. Peak channel current is 65 mA at a 0.3 ns turn-on, below 128 mA; only the ideal step (240 mA, lasting about 0.1 ns, with a model turn-on the sheet does not give) exceeds it, and the sheet's turn-on is given only as select-to-output delay (enable 1 to 4 ns, disable 1 to 5.5 ns at 3.3 +-0.3 V), not as an edge. Mean channel current 5.7 mA and RMS 9.2 mA are far under 128 mA; an estimate (not simulated) of the control-pin charging is 3 pF x 3.3 V x 29.7 MHz x 2, 0.6 mA, from the sheet's Ci; no clamp conducts in the saved windows. Sample averages on adaptive steps do not establish a time RMS or compliance, and the sheet's section 8 labels 8.2.2 application guidance outside the component specification; the 128 mA of 5.1 is the rated continuous VCC and GND current.

**Model limits, said plainly.** The turn-on is linear conductance, not the silicon's; the channel Ron is 7 ohm throughout (the sheet gives 5 typical, 7 maximum at 64 mA and rises at high V); the internal capacitances are the typical figures; the DACs and the amplifier nodes are the simplified ones of the whole-circuit model; the windows are 450 ns. The result is therefore: the B pin currents are bounded in the model by their 43 ohm branch; the A pin currents depend on the A capacitances and a turn-on edge only TI knows, and are to be screened on isolated boards before any stacking, and TI asked.

**Supporting context only, not a rating:** the FST3253, a sibling of this switch family, is used as the commutating switch of a Tayloe quadrature sampling detector in published amateur radio designs (D. Tayloe, RF Design 2003 and his patent; the WB5RVZ Ensemble receiver). They show the part is used in this role in practice. They give no current rating for it.

**If damping or a part change were needed (it is not on this evidence):** the smallest is a series resistor of a few ohms at FILT's A pins, which would add to Ron and so cost mixer conversion loss and noise (about 1 dB per 7 ohm added to the 7 ohm Ron, to be simulated before use), and would not touch the internal charge; the alternative, a different mixer part, changes copper. Neither is applied.

