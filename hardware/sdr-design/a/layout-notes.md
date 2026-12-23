# Design A: what the layout must honour

Layout is not started. Parts, pins and nets: `delivery/netlist.csv`. A net `NC_<ref>_<pin>` is that one pin left
open: never join two. The simulations have no board parasitics.

## Board and stacking (SY-9 with `docs/afe.md`, SY-10)

- Outline at most 100 x 62.34 mm: the Due's 53.34 mm plus 4.5 mm each long edge (MC-1 as amended). Those two bands
  are top-layer keep-outs (no track, via, pour or pad); the bottom plane fills them.
- Clear the Due's USB connectors and power jack (11 mm): the shield does not cover that end. No mounting holes.
- Header positions come from the V03 board file (`hardware/reference/arduino-due/v03/`), offset rows included,
  never typed from a drawing; continuity on the owner's Dues (unpowered) before the order (MC-4). Each header pin
  carries the Due pin of `delivery/pin_map.csv` (MC-5). Every Due GND pin on a header joins the plane. H5.7, H7.35/36 join ground; H7.1/2 (5 V) stay separate pass-throughs: only H1.5 feeds V5.
- All stacking headers need the same height over the Due. Kits differ in tail length, H7 (2x18, 11 mm) most:
  check the bought parts, and solder them held in loose sockets on a 1:1 template, **not in a Due**.
- **H8, the Due's 6-pin SPI header, is left unconnected (owner, 2026-12-21)**: no part, no pad, no net. **Clearance:
  cut out the board over it.** The Due's male header (body and pins about 8.5 mm above the Due, *(check)*) is as tall as
  the sockets the shield can sit down on (about 8.5 mm, *(check)*), so no margin is shown, and pin 2 carries 5 V under a
  ground plane. Cut a window of the header's outline plus 1 mm (about 9.6 x 7.1 mm), at the V03 position; no track
  crosses it, the bottom plane flows round it (a hole, not a split, LR-1); no copper within 0.5 mm of its edge. An
  internal cut-out is assumed to cost nothing at the factory *(check at the quote)*. The window clears the header body (7.62 x 5.08 mm) by 1 mm a side
  on paper; **on a full-size print check** the V03 position, the cutter's inside corner radius (draw 1 mm), the outline tolerance (0.2 mm assumed *(check)*), the 0.5 mm
  copper setback, the ground returns round the window, the H7 stack and a plug. Fit check with the bought headers
  on the owner's Due (unpowered) before the order.

## Footprints to check against the drawing

- **J3** (BWSMA-KWE-Z001, right angle): five 1.4 mm holes; signal in the middle, four ground posts at
  (±2.55, ±2.55) mm, all pad 2. The forward holes reach 3.25 mm ahead of the signal pin, more with their pads
  (3.65 mm for 2.2 mm pads, 0.35 mm left at 4.0): **signal pin 4.5 mm inside the board edge** (4.0 mm leaves 0.35 mm and is not used).
  Check a plug, the board-edge tolerance and the stack at full size. The thread then
  overhangs about 7 mm; its axis is 6.4 mm above the board, so a plug's nut clears. Not in the top keep-out band.
  Check mating and body on a 1:1 print.
- **Y1** (Hosonic E3SB25E00000DE, C5241163, 3.2 x 2.5): pads 1 and 3 the crystal, 2 and 4 ground. Maker's land: pads
  1.4 x 1.2 mm, 0.8 and 0.4 mm apart.

## Routing rules

| Rule | Here |
|---|---|
| LR-1 | Two layers, one unbroken bottom ground, no split. No bottom trace under the mixer, TIAs, filters or clocks; elsewhere hops of at most 3 mm the plane flows around. A crossing that cannot be avoided in an analog block is a 0 ohm 0603 Basic bridge on top, never a bottom hop under it; every bridge and hop is listed (their cost is not in the BOM: about 0.02 USD each). Every ground pad has its own via |
| LR-2 | Blocks in a line: J3, J2, filter, J1, mixer, TIA / gain / low-pass, series FET, ADC pin; DAC pins, transmit filters, mixer. Nothing crosses a receive or transmit chain. **The I and Q chains are separated by a strip of ground stitched with vias at most 3 mm apart, and power reaches each block by its own feed from the decoupling, never through another block's copper** |
| LR-4 | **The total load on A0 and A1 is extracted, and the drive impedance at the Due pin stays at most 5 kohm.** The ADC path is the RX output amplifier (f2i, f2q) -> **Roi, Roq (1 k)** -> **Qsw1, Qsw2** (the series switch) -> A1, A0; the TX isolation resistors Risip/n, Risqp/n are on the DAC side and not in this path. The load at each A pin is the fitted 470 pF (Cpini + Cpinip + Cpiniq, 220 + 220 + 30 pF) plus the extracted trace, header pad, switch drain and the Due's own pin; **the extraction is added to the 470 pF and the corner of each is stated**. Source impedance at the pin = Roi (1 k, 1 percent) + the switch's on-resistance + the amplifier's output impedance, at most 5 kohm over the whole swing while the switch conducts (the switch model's Ron is 1/(Vgs - Vth) ohm plus 0.3 ohm, so 4 kohm of switch needs Vgs only 0.25 mV over Vth: the swing limit is where the gate drive runs out, which RX-5 measures). Feedback, gain resistors and 4053 at the inverting pin; inverting nodes shortest; top pour at least 0.5 mm from them; 100 nF within a few mm; Roi and Roq at the amplifier outputs (the track from them to the switch and the Due pin is part of the extracted load, below). Isolation of the TX outputs (Risip/n, Risqp/n) sits at the amplifier output and is extracted separately: TX-4 (both modes, 1-250 kHz) at least 5 kohm and at most 50 pF *(extract after routing)* |
| LR-9 | Clock and data lines (D6, D7, SCL, SDA, and D2..D8 up to their first part) along the edges, **in corridors outside every analog zone of LR-11 (CLK0, CLK1, CLK2, XA, XB too)**, never across an analog block; Q7, Q8 and their 1.2 k pull-ups beside U_CLK, SCL and SDA at most 20 mm and **100 pF extracted each including probes and test pads; 250 pF is the largest value `sim/i2c.py` runs, and nothing above it is claimed**; each clock net CLK0, CLK1 at most 10 pF extracted and the two equal within 1 pF, CLK2 at most 5 pF on the chip side of Rtt (Loads to budget; an engineering margin, CK-1 itself rests on the sheet maxima); U_CLK near the edge by D6/D7, U_LOG near the edge by D3..D5. Static lines by the shortest path: Drx, Dtx, Rrxn, Rtxn, Crxs, Ctxs **at the mixer's enable pins**, Rgs and Cgns **at the 4053's select pins**. `gain_s` at most 100 pF in all, and **lower where the layout allows it: 142 ns/V at 3.234 V against the sheet's 139 at 4.5 V (no 3.3 V row), and 97.9 pF is where the two are equal (74HC4053 edge limit with 1 k and the 74HC14's 660 ohm output)** |
| LR-10 | 0.15 mm track and space, 0.3 mm via drill at least; KiCad 10.x ERC and DRC clean with those values |
| LR-11 | Functional blocks, each one area, outlined and named (1 RX, 2 TX, 3 FILTERS, 4 CLOCK, 5 POWER, 6 PROTECT); **designators numbered by block** (1xx..6xx: rename at schematic capture and keep the map to `netlist.csv`); each designator nearer its own part's courtyard than any other by 0.25 mm, or the part in its cluster's key; pin-1 and polarity marks; name, revision and S/N space; named test pads on top, reachable stacked: A0, A1, the TX points (vp, vn), `gain_s`, `rxen_n_s`, `txen_n_s`, each rail; jumper positions BASE / LOW / HIGH; Due pin names in the edge bands |
| LR-13 | **The only exception to the leg and angle rule is a short breakout leg inside 0.8 mm of a fine-pitch pad (U_CLK, the SOIC and MSOP pads)**; it is not an exception for angles or for any other part of a route from those pads: tracks at 0/45/90 degrees, no leg under 0.6 mm elsewhere, square entry, no track over another part's pad |
| LR-14 | Top pour with straight keep-outs, no slivers or dead fingers, 0.3 mm clearance, minimum width 1 mm on top and 0.5 mm on the bottom, every island stitched, thermal reliefs (0.3 mm gap and spoke) on SMD ground pads and on hand-soldered pins |

## Loads to budget (extracted, with the probe)

- `rxen_n_s`, `txen_n_s`: Crxs and Ctxs (220 pF) within 5 mm of U_MIX pins 1 and 15; total at most 300 pF each so the enable falls under 0.8 V in 2.02 us from 3.3 V by the discharge alone (4.7 k +1 %) and 2.4 us with the logic delay; the firmware leaves 10 us.
- `gain_s`: at most 100 pF extracted, the pins included: (1 k + 0.25 k of the 74HC14 output) x 100 pF x 2.197 / (0.8 x 3.3 V) = 104 ns per volt against the 74HC4053 sheet's 139 ns/V at 4.5 V (625 at 2 V, so the 4.5 V row is the bound). At 160 pF it would be 166 ns/V, over it; the step-20 figure of 107 left out the 10-90 % factor and the driver.

- DAC0, DAC1 pins: TX-4 allows 50 pF and at least 5 kohm. A0, A1: keep Cpin* (and Cad on A2) on the nets and
  copper on the Due side of the FETs short; a 10x probe adds about 15 pF *(check)*.
- **CLK0, CLK1, CLK2: what CK-1 depends on, and the capacitance budget that sits outside it (step 31).**
  **CK-1 is a frequency against a rated frequency, and it rests on sheet maxima only.** The select pins: TI SN74CBTLV3253 section 5.7 at 3.3 +-0.3 V gives select enable and disable times of at most 4 and 5.5 ns, so a select state must last at least 5.5 ns; at 29.7 MHz with a 45 to 55 percent duty the shortest phase is 0.45 x 33.67 ns = 15.15 ns, which clears 5.5 ns, and the same arithmetic rates the pin at 81.8 MHz (0.45 / 5.5 ns). The source: Si5351A Table 7 (p10) gives 2.5 kHz to 200 MHz output, 45 to 55 percent duty below 160 MHz, **15 pF maximum load**; 29.7 MHz is inside. **Nothing in this argument uses a typical value and nothing in it depends on the load capacitance** as long as the load is inside the sheet's 15 pF. The joint select-state dwell of the two clocks (`corners.out`, 1.84 ns at code 19) is a radio matter (SY-23), not CK-1.
  **The budget is an engineering margin, outside CK-1.** Table 7's 1.5 ns edge and its logic levels are specified at 5 pF only, so a heavier load slows the edge by an amount the sheet does not give; to keep that small and to keep the pair matched, each clock net is held to **at most 10 pF extracted (CLK0, CLK1) and 5 pF (CLK2)**:

  | part of CLK0 / CLK1 (each) | allowance | basis |
  |---|---|---|
  | U_MIX select pin (S0 or S1) | 6 pF | **assumption on Ci**: TI gives only 3 pF typical (section 5.5) and no maximum; 6 pF is twice that and is **not** a sheet figure |
  | track U_CLK pin to U_MIX pin, at most 25 mm | 2 pF | about 0.8 pF per 10 mm *(check)* |
  | unfitted tap pad (0603) and its test pad behind it | 1 pF | pad area |
  | reserve (coupling, fitted bench tap of under 1 pF) | 1 pF | |

  **CLK2** drives Rtt (47 k) and then Ctt to `ant` (the 47 k path continues through Ctt to the antenna node): at most 5 pF on the Si5351 side of Rtt (pad, track at most 30 mm, tap), and Ctt and the antenna node are on the far side of 47 k. **CLK0 and CLK1 equal within 1 pF** (equal length and pads; a difference acts as skew, about 0.3 ns per pF if the sheet's 1.5 ns at 5 pF is scaled in proportion, an assumption, so this is only a margin and the joint-dwell warning above is where skew is judged). **How heavy Ci can be before the sheet's own limit is exceeded:** with 4 pF of board load (2 + 1 + 1) the Si5351 sees 15 pF when Ci = **11 pF**; above 11 pF the 15 pF maximum is exceeded. The budget's 6 pF assumption is therefore 5 pF inside that limit and **the real Ci is measured on the first boards** (the clock-net capacitance with and without U_MIX fitted, LCR meter, bench to-do list); if it reads over 11 pF, CK-1's load condition is not shown and the owner is told. **A bench probe (10x, 15 pF) is never put on a clock net**: a tap is the 4.7 k series tap into 50 ohm (under 1 pF, bench #24). Extraction after routing includes pads, tracks, coupling and the fitted tap.
- TX-4: extract the DAC pins' admittance in **both modes, 1 to 250 kHz: at least 5 kohm and at most 50 pF**, after routing.

## Clocks, supply, RF

- CLK0, CLK1 to U_MIX pins 14 and 2: short, equal length, ground between. CLK2 (to Ctt and the antenna node) away
  from CLK0/1 and the receive path. All clocks, XA and XB away from J3, J2, filters, TIA inputs, A0/A1.
- Y1 at U_CLK pins 2 and 3, short and equal, ground around, no external load capacitors (the chip's 10 pF, register 183); no clock or data track beside XA/XB (Si5351 sheet section 7). Room for a thermocouple at Y1 (the trim is made at its temperature).
- Si5351 decoupling: capacitor straight to the supply pin, then the via (section 7). CLK0 and CLK1 matched within 10 mm.
- One 100 nF per supply pin (**Cdc1..11**: Cdc11 at U_LOG pin 14) with its own via; Cm, Rm1/Rm2 and `vb` short, away from clocks.
- Receive legs and the I and Q parts placed alike. Neighbouring 0805 inductors at right angles or well apart;
  the three filters not interleaved (TX-3, RX-8). C0G parts to ground with their own vias.

## Protection parts

- Dcl1, Dcl2, Rant at J3, on the track before anything else.
- Qsw1..3 close to header pins A1, A0, A2: **source on the Due side**, no shield copper between switch and pin.
- **Cpo and Cpop, both 100 pF pads, are kept** (neither may be dropped, the pair is the 200 pF) at Q3's gate, on the D8 pin side: it holds D8 above -0.3 V at shutdown (simulated -0.11 V). `swg`, `pg`, `cl`, `ke` short; Qp, Qk, Dk1 together. Rai, Raq at the DAC0/DAC1 pins; Rpe, Rpo, Rpd* at their
  pins. No 5 V copper beside the Due side of D2..D8 or A0..A2: a bridge there bypasses the protection.

## For bring-up (`bench-plan.md`)

Copper test pads: vr (TPvr, on the plane side of the vr break), V5, GND (two), swg, pg, cl, oi, oq, od, FILT, CLK0, CLK1, CLK2 (through the tap pads), ce, rxen_n_s, txen_n_s, gain_s, SCL, SDA.
Hand soldered: SMA, J1, J2, stacking headers; keep 0603 parts 2 mm or more from their pads.

## Added in step 21

- **The regulator U_LDO and its feed:** the 3.3 V regulator is placed on the V5 feed (H1.5) away from the RF, filter, mixer and clock areas, with its input and output
  capacitors at its pins; the rail leaves it by one track to the star near U_LOG, never through an analog block. The 4.7 uF Crl, Cdc1 and the feed track are one loop.
- **LR-4, total ADC load:** the extracted load on each of A0 and A1 includes the Due's own pin and trace, the switch source, the header pad and the fitted 470 pF, with the extraction added to the 470 pF; the DACs are extracted in both modes, 1 to 250 kHz, at least 5 kohm and at most 50 pF; the drive impedance at the Due pin is also an output of `sim/adcz.py` (step 26) over the whole swing; the drive impedance at the Due pin
  stays at most 5 kohm (SD-interface, A1/A0 row) with the corner values of Roi/Roq, the switch and the 470 pF; this is checked after routing, not before. The simulated bound (step 29, SD-42: 5 kohm up to 2.75 V) is 1,013 ohm at the worst of 5,832 combined cases.
- **MC-6, the models:** the models in `delivery/models/` are this design's own and carry no licence yet; the owner chooses it before the order (`delivery/models/README.md`).
- **Bus capacitance:** the extracted SCL and SDA capacitance (pins 4 pF each, track, pull-up pads, Q7 and Q8's drains, test pads, any probe) is at most 100 pF each; a bench probe adds 10 to 15 pF and is part of that.
- **LR-15, bench access (step 31):** layout features with no part on the bill of materials, cut or bridged on the first five boards only for the measurement named; each has a 1 mm test pad (0.5 mm clear of other nets) and a silk label. **There are two, and only two.**
  (1) **vr break (bench D2, SD-40):** a **solder-bridge link between the U_LDO output (pin 5) and the vr plane**. **Crl (4.7 uF) is on the U_LDO.5 side of the break**, so the open regulator keeps its own output capacitor and stays stable. **TPvr and every load of the vr plane (Cdc2 to Cdc11, U_MIX pin 16, U_CLK, U_LOG and the rest) are on the plane side.** Open, the plane is fed from a bench supply through a meter at TPvr without the regulator fighting it; with the link open D2 does not control the rail. This serves bench D2 (the SD-40 overlap at a bench vr of 2.5 to 3.0 V), which no other step can set up.
  (2) **ADC break (bench D3, the interface's 5 kohm source impedance at A1 and A0 up to 2.75 V):** each of f2i and f2q has a **two-pad solder-bridge link between the amplifier side and Roi / Roq**. **Upstream (amplifier side) of the break:** U_OP2 pins 6 and 7 and U_OP3 pins 13 and 14 with their respective C1b* feedback branches, and the amplifier's own output. **Downstream:** only Roi.1 and Roq.1 (and what follows them: the switch, the 470 pF, the pin). A bench source sets the DC level on the Roi side and a current is injected at the pin test pad of LR-11 (within 10 mm of its header pin).
  (3) Both links are closed on a board that goes to a Due, **and #9, #10 and dry #12 are repeated on the board after they are restored**; a board with an open link is marked and never stacked.
  **Deleted in step 31: the links at U_MIX pins 7, 8, 9 and 16, their test pads and the island rules (the pin-8 ground-via exception to LR-1 is gone).** Pins 8 and 16 are diagonal on the SOIC-16 (7 x 1.27 mm = 8.9 mm along the rows, 5.4 mm across) so a local loop through two links cannot be routed small, and the readings could not show peaks. The 50 mA clamp and 128 mA VCC/ground ratings of TI section 5.1 are guarded by a bound computed from the largest source the bench can deliver (`architecture.md`, "Mixer current bound"), not by sensing. **Cdc2 is an ordinary bypass: top side beside U_MIX pin 16, its ground pad with its own via to the bottom plane as LR-1 says, and a short track or the plane to pin 8 (the pin has its own via).**

## Settle before freezing copper (step 31)

Each item is open on purpose and changes copper if it moves; none is a requirement edit.

1. **Y1 lands:** the crystal's land pattern and keep-out against the datasheet drawing of the part bought, before the clock area is routed.
2. **H7 stacking footprint:** the stacking header's pad pattern and height against the Due V03 reference and the shield above or below it.
3. **H8 cutter clearance:** the clearance between the board outline cutter path and H8's pads and the nearest track.
4. **J3 fit:** the SMA's footprint and edge-launch or through-pin fit with the real part's drawing, and the 50 ohm launch geometry that follows.
5. **LR-13 scope:** which breakout parts and retained pads LR-13 covers, and the returns that go with them; enforce it as written before the ground pours are drawn.
6. **TX-4 routing:** the DAC-pin tracks (admittance at least 5 kohm and at most 50 pF, 1 to 250 kHz, both modes) are routed and extracted before the transmit stage is frozen.
7. **Cost-sensitive substitutions:** the board stands at 29.65 USD per board at 5 boards against the 30 USD limit (CO-1), a margin of 0.35. One more extended part type (a 3.07 USD fee over 5 boards, 0.61 per board) or a substitution that adds one breaks CO-1; any part swap is priced with `sim/cost.py` first.
