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
| nfet | 2N7002, level-1 model (check) | threshold `vth_q` 1.6 V (1.0..2.5 (check)), gate 30 pF, gate-drain 5 pF, body diode |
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
