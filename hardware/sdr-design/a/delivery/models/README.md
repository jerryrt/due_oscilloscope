# Models used by circuit.cir and noise.cir

All models are written inline in the two netlists by sim/gen.py; no vendor model file is used.
The datasheet and vendor files are NOT included here (not delivered); the pages are cited below.

| Model | Part, source | Figures |
|---|---|---|
| opa | TI TLV9064, SBOS839N p.13 (ds/tlv.pdf) | GBW 10 MHz typ (8..12 assumed (check)); slew 6.5 V/us typ (5..8 assumed (check)); offset +-1.6 mV max 25 C; input noise 10 nV/rtHz typ at 10 kHz (Rn 6.04k); open-loop Zo 100 ohm typ; open-loop gain 100 dB typ; output clamps at the rails. Offset drift (0.53 uV/C typ) not modelled |
| Cin (TX op-amp inputs) | 4 pF at q of each transmit filter | TLV9064 input capacitance, assumed (check) |
| swx (mixer) | TI SN74CBTLV3253, SCDS039K p.5-6 (ds/3253.pdf) | ron 5..15 ohm (min is typ), 7 nominal; ten 1..4 ns, tdis 1..5.5 ns per channel; Cio off A 20.5 pF, B 5.5 pF (lower ends assumed (check)). Charge injection and select feedthrough: not specified, NOT MODELLED |
| mixer logic | ngspice XSPICE gates in circuit.cir | state (S1,S0) selects channel 1,3,2,0 in LO order; enable = rail up and OE# low |
| clock arrival | Si5351A/B/C-B rev 1.3 Table 7 (ds/si.pdf) | duty 45..55 %; edges 1.7 ns 0-100 % (1 ns typ, 1.5 max 20-80 %); CLK1-CLK0 skew +-0.5 ns is an ASSUMPTION, the datasheet gives none (check); jitter not modelled |
| U_SW2 | 74HC4053 | on-resistance 200 ohm (100..350) assumed (check); a voltage-controlled conductance, charge injection and capacitance not modelled |
| nfet (Qset, Q2, Q3, Q7, Q8) | Diodes DMG1012T-7, DS31783 p.2 | level-1, threshold `vth_q` 0.5..1.0 V at 250 uA 25 C (typical 0.75), gate 55 pF, gate-drain 5.4 pF, leak 100 nA max (IDSS at 20 V, 25 C), body diode; this replaced the 2N7002 in step 19 and no 2N7002 remains |
| inv (U_LOG) | Nexperia 74HC14 (C5605), sheet rev. cited in findings/step19/hc14 | whole circuit: a **smooth** threshold (tanh, 20 mV) at `vt_r`, `vt_t`, `vt_g` (nominal 1.5 V, 0.61..2.36 V at 3.3 V *interpolated* between the 2.0 and 4.5 V rows, monotone assumed), output 100 ohm, input 3.5 pF with clamps to both rails. **No hysteresis in the circuit's model.** `sim/interlock.py` uses a separate Schmitt model with a state (`schm`: VT+ above VT- by 0.2 V or more, delay 3..155 ns from the sheet's 2.0 V maximum, output resistance 130..1320 ohm) |
| dbat (Drx, Dtx, Dk1) | Nexperia BAT54C (C37704), findings/step19/bat54c | IS 4.5e-8, N 1.05, RS 2 ohm, 10 pF: 0.27 V at 1 mA, **below the sheet's 0.32 V maximum**; `interlock.py` runs it at IS 7.5e-9 (0.32 V at 1 mA) as well |
| d4148 | 1N4148W generic SPICE figures (check) | port clamps and detector |
| desd | protection diodes, IS=1e-14 (check) | |
| mixer ratings | SN74CBTLV3253, SCDS039K p.4 | I/O and control -0.5..4.6 V; negative voltage may be exceeded if clamp current stays within -50 mA |
| Due-pin switches (A1, A0, A2) and their driver | Diodes DMG1012T-7, DS31783 p.2 | Vth 0.5..1.0 V at 250 uA 25 C (`vth_sw`), Ciss 61 pF, Coss 9.7, Crss 5.4 typ, IDSS 100 nA max at 20 V 25 C, VGS +-6 V. Level-1 model with a 100 nA leak; no subthreshold, gate ESD diodes not modelled |
| switch gate high side | AOS AO3401A | Vth 0.5..1.3 V (`vth_p`), Ciss 645, Coss 80, Crss 55 pF typ, IDSS 1 uA max at 25 C |
| rail | ME6211C33 | 3.3 V +-2 % (check), enable threshold `en_th` 0.3..1.0 V (check), rail = 2 ohm into 4.7 uF (9.4 us; no discharge through the regulator modelled); V5 current = rail resistor current + `i_fixed` (55 mA; 40..72) |
| inductor | Fenghua FHW0805UCR56JGT, C139264 | 560 nH 5 %, DCR 1.9 ohm (0.9..1.9), Q 23 (..60) from the listing (datasheet not read (check)); series loss = rdc + wL/Q at the carrier; self-capacitance 0.3 pF |
| capacitor | generic C0G | series inductance 0.8 nH (check) |

## Mixer noise (noise.cir)

The CBTLV3253 datasheet gives no noise figure. The noise used is the thermal noise of the resistance
each output node sees (4 x (leg + ron + 50 ohm)) plus a current source `in_mix` for noise folded from the
odd LO harmonics, factor `mixfold` = 1.5 (ideal 4-phase sampling gives 1.23). Derived, not a datasheet value.

## Provenance, hashes and licence

Every model is written by this design (`sim/gen.py`) from the datasheet figures cited above; no vendor model file is
used or distributed, and the datasheets themselves are not part of the delivery (they stay in `findings/`, cached
when read). SHA-256 of the PDFs the figures were read from (first 16 hex digits; the files are in `findings/`):

| Part | File | SHA-256 (first 16) |
|---|---|---|
| 74HC14 | findings/step19/hc14/d.pdf | ab7028cdd8c5ce85 |
| SN74CBTLV3253 SCDS039K | findings/step19/ti3253/d.pdf | d6fb46fe6b7ccc5e |
| BAT54C | findings/step19/bat54c/ds.pdf | 38d4cf5982dcaaa3 |
| DMG1012T (DS31783) | findings/step16/C20512/ds.pdf | 2f226aaee67a9007 |
| Si5351A rev 1.3 | findings/step16/C504891/ds.pdf | 0337b52908fdaf4d |
| 74HC4053 | findings/step16/C5647/ds.pdf | 2dd05bcd3aafe141 |
| SS8550 | findings/step16/C8542/ds.pdf | 27fbb2c399ee13c4 |
| AO3401A | findings/step16/C15127/ds.pdf | 0d8e3261ae280e00 |
| ME6211 | findings/step16/C82942/ds.pdf | 7e33d6651f019782 |

The models carry no licence of their own: they are the design's work and go under whatever licence the owner gives the
design (not decided, for the owner). The vendors' figures quoted are theirs and are cited, not copied as files.

The 1N4148W (Dcl1, Dcl2, Ddet) is `d4148` in `circuit.cir`: IS 4 nA, N 1.9, RS 0.6 ohm, CJO 2 pF, TT 4 ns *(fitted to the sheet's forward curve, check)*.
**Licence (MC-6):** no licence is attached to these models yet; the owner chooses one before the order, and until then they are not offered for reuse.
