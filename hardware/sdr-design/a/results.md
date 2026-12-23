# Design A: results (step 29: SD-42, complete run on the final circuit)

**Current evidence: `sim/evidence/`** (90 jobs plus the build, test and step lines, 0 failed, from a clean copy of `delivery/`, `docs/` and `sim/`; `python3 sim/summary.py sim/s29/out` ends `summary: all present and inside the judged limits`). The circuit is unchanged since step 22 (29.65 USD a board at 5, 19.46 at 20). Two files in that directory come from the final code after the run started (`i2c.out`, with the post-ACK valid-time check added; `test_calib.out`, with the tune-check divider tests) and are said so in `STEP29.md`. Figures below that name an earlier step are history, not current evidence.

All figures are simulations or price listings; no layout, no hardware. Long runs are on bigben2 (ngspice 45.2).
`sh sim/run_all.sh OUTDIR` reruns everything below from `delivery/`, `docs/` and `sim/` and exits non-zero on any failure.
`delivery/` regenerates byte-identical from `sim/gen.py` (the clock list text, `clocks.csv`, changed in step 29; nothing else).

## Changes since step 20 (`STEP21.md`)

- I2C: back to the standard open-drain bus: Q7 and Q8 (DMG1012T) driven by D6 and D7, 1.2 k pull-ups to the rail. U_LOG2 and Roda are gone.
- Interlock: static test finds the per-state output resistance limit and fails below the 660 ohm bound; the swap test fails on any overlap at the regulated rail; rail rising added; OE dead time 10 us.
- Gate clamp: a 1N4148W added for RX-5 at low D2 was tried and **withdrawn** (it let the switches conduct with the Due unpowered); the step-20 clamp stands.
- Host: `calib` strict (table, key, carrier range, impossible record), `summary.py` stricter (extremes names, supply abort, startup, i2c).
- Cost: 29.65 USD a board at 5, 19.46 at 20.

## Owner decisions (step 24)

**SD-39:** the design and the RX-5 limit stand; RX-5 at the D2 node (full scale 1.1 V, SD-42) is -51.5 dBc at 3.234, 3.2 and 3.17 V (the PW-6 floor behind 50 ohm) and -51.4 at 3.0 V; at 1.35 V (SD-41) it was -53.2 / -53.2 / -53.2 / -33.4, at 1.6 V -33.3, -31.4, -29.9 and -24.0. The loaded D2 and RX-5 are measured on the first five boards (`bench-plan.md`, D1); D2 is no longer a pre-layout blocker.
**SD-40:** the brief mixer-enable overlap at a 2.5-3.0 V rail is accepted; the reviewer's replay (32 to 218 ns at 2.7 V) is the figure to use, because `sim/interlock.py` section D gives 0 ns and the difference is unexplained. It is checked on the first boards before use with a Due (`bench-plan.md`, D2).

## What the run says (`sim/evidence/`)

| Step | Result |
|---|---|
| Build, `test_calib`, `test_summary`, `rx9` | pass |
| **ADC drive (`sim/adcz.py`, step 29)** | **5,832 judged combined cases** (D2 3.10 / 3.17 / 3.366 V; switch, driver and AO3401A thresholds independent at their ends; BAT54C and PNP saturation currents x0.1, x1, x10; 15 / 25 / 35 C; V5 4.5 / 5.25 V; signal 0.05 / 1.65 / 2.75 V): **worst 1,013 ohm, 0 over 5 kohm** (at D2 3.10 V, switch 1.02 V, driver 1.02 V, AO3401A 1.3 V, both currents x10, 35 C, 4.5 V, 2.75 V). 192 reported points (D2 3.0 V; signals 3.0, 3.15, 3.25 V): 60 over 5 kohm, as expected above 2.75 V. Controls: the replica clamp (90 points) passes at 1,003 ohm, the clamp with its base grounded fails 4,368 of 5,832 |
| Full factorial protection (`sim/s27/fullfact.py`, step 29) | **384 runs**: the five gate-network FETs each at its own sheet end (32 combinations) with the Q block as four patterns (all low, all high, Q1-Q3 high with Q7/Q8 low, Q7/Q8 high with Q1-Q3 low) on the 50 us and 1,000 us falls: current cases 256 runs, **voltage cases 128 runs added**; pins -0.0..3.37 V, **at most 26.59 uA per 100 us** (limit 100). Q1-Q3 stay one group, Q7 and Q8 stay one group inside a pattern |
| Routine, 18 runs | pins -0.096..3.301 V, at most 16.76 uA per 100 us, controls -0.005..3.266 V, FILT -0.846 V, clamp 12.53 mA peak |
| Protection, 32 runs | pins -0.043..3.367 V, **PR-1 sum at most 15.83 uA per 100 us** (limit 100), controls -0.103..3.267 V, FILT clamp 12.14 mA. One case, `i_B_rxlo_duefirst`, stalls in ngspice at 0.325 ms at steps of 5 ns and 4 ns and completes at 6 ns (`j_prot_i_B_rxlo_duefirst.note`); its figures sit inside the others' range |
| Extremes, 46 runs | pins -0.089..3.370 V, at most 29.20 uA per 100 us, controls -0.109 V |
| RX-5 whole circuit, 4 corner runs at D2 3.3 V (full scale 1.1 V) | gain change at most 0.20 dB, residue -51.6 (13.56 MHz high), -47.2 (29.7 MHz high), -56.6 (29.7 MHz low) and -56.2 dBc (6.765 MHz high); the drive peaks at the pin read 2.74 to 2.76 V, i.e. up to 10 mV over the 2.75 V top at the low-gain case (the level is set from the small-signal gain) |
| **RX-5 against D2** (13.56 MHz, high gain, nominal, full scale 1.1 V) | **-51.5 dBc at D2 3.234, 3.2 and 3.17 V, -51.4 at 3.0 V** (limit -30). 3.17 V and 3.0 V are reported, and any reported level above -30 dBc prints an SD-39 flag; the loaded D2 is **measured** on the five boards (D1) and no guarantee is claimed below that. Compression (gain within 1 dB at +100 kHz) is checked at every D2 level in the table |
| Mixer calibration, 2,048 corners each | 6.765: -2.09..-0.41, 13.56: -0.75..+1.36, 29.7 MHz: -1.66..+1.87 dB; 160 units, none fails the write check |
| TX-8, calibration tone and start-up tone | -48.8 dBm and -48.8 dBm (limit -40) |
| 5 V, model and amplifiers | reset 0.51 + 0.00, idle 5.07 + 0.11, rx low 5.07 + 0.88, rx high 5.07 + 0.58, transmit 5.07 + 3.91, **calibration 5.07 + 0.11 mA (converged)** |
| I2C, 64 corners | pass (table below) |
| I2C gate-capacitance sweep (step 35, `sim/s35/i2c_*.out`) | the FET has no sheet maximum for Ciss or switching time (DS31783: typical 60.67 pF, typical delays), so `clocks.csv` rates SCLN and SDAN by the bus (Si5351 Table 9, 100 kHz) and shows the FET transparent: all limits pass at 10 times the model's 55 pF gate capacitance (`I2C_CG=550`), fail at 100 times (5,500 pF: data valid time) and 1,000 times; the rating assumes Ciss under 550 pF, an own assumption |
| Interlock | pass (below) |
| Controls (each must fail its check; `sim/s21/post/`, `post2/`, circuit unchanged in what they test) | old 4.7 k pull-up at 250 pF fails `i2c.py`; data 4 us after the fall fails it; 22 pF delay capacitor: 2 ns overlap, `interlock.py` exits 1; cross diodes removed: exits 1; summary and calib mutants fail their tests |

**`sup_cal` converges now.** On the final circuit ngspice stalled at 45 us on the first edge of the calibration tone (CLK2) against the mixer node `x1.s1q` (earlier
reports named `vpwr_off#branch`, the node it happened to be solving). It is not the I2C bus: six variants of the circuit (no open-drain FETs, no bus capacitors, no pull-ups, a 0.25 ns step, trap integration) all stalled the same way, while **six tone phase offsets from 0.3 to 9.1 ns all converge to the same figure, 5.07 mA and 0.11 mA**.
`supply.py cal` now starts the tone 0.7 ns late (`SUP_TDLY`): a phase offset of an unsynchronised tone, which changes nothing the figure depends on.

## Interlock (`sim/interlock.py`, `sim/evidence/interlock.out`)

A: 192 static points, 0 failures. **Per-state limit on the output resistance of the first stage**, one source per enable (the worst case: the other inverter's diode is off): 847 ohm at a rail of 2.3 V, 944 ohm at 2.7 V,
2,354 ohm at 3.3 V (states with two sources: 1,800, 1,978 and 4,799 ohm). The bound for the part is 165 ohm at 4.5 V on the sheet and about 425 ohm at 2.3 V
by the (VCC - Vt) scaling *(assumption, no sheet row)*: the smallest ratio is 2.0. The step-20 text quoted the two-source figure as the margin; it is not. The script exits 1 if any limit is under 660 ohm.
B: 64 swap runs, 32 hold runs: 0 ns both on in every one at the regulated rail; 1,024 hold cases clean. C: reset from receive or transmit 0 ns; rail 3.3 -> 0 V and **0 -> 3.3 V** in 50 us or 2 ms: both enables are below VIH only within 2.00 to 2.04 V of ground.
D (176 pF, 4,653 ohm, 330 ohm outputs, worst delays): 0 ns at 3.234, 3.3 and 3.366 V; **20 ns at 2.45 V and 118 ns at 2.7 V** with simultaneous opposite edges, reported as a residual (the model does not scale its thresholds with the rail; pessimistic).
The firmware therefore changes direction only on a regulated rail, with both commands low for 10 us. Below the mixer's 2.3 V no Due pin is driven (the switches are off), checked by the transmit, reset, rail-fall and rail-rise protection runs.
The OE node falls under 0.8 V in 1.33 us ideally, 2.02 us at 4.7 k +1 % and 300 pF by the discharge alone, and 2.4 us with the two logic stages (155 ns each, 5.4 ns for the mixer disable); the dead time is 10 us.
Controls: with a 22 pF delay capacitor the simultaneous swap shows 2 ns and the script fails; with the cross diodes removed it fails (both on, enables low at 2.3 V) (`sim/s21/post2/interlock_22pF.out`, `interlock_mutant.out`).

## I2C at the Si5351A's pins (`sim/i2c.py`, 64 corners)

Open-drain bus, 1.212 k and 1.188 k pull-ups at rails of 3.234 and 3.366 V, bus 50 / 100 / 150 / 250 pF per line (plus the 4 pF pin), gate thresholds 0.5 and 1.0 V, Due edges 10 and 200 ns, ACK turnaround 1 and 3 us, two bytes
(0xC0, 0xA5), STOP, bus free and the next START. Every time is measured between the 30 and 70 percent crossings the standard names.

| Quantity | Range at the pins | Standard-mode limit |
|---|---|---|
| rise 30-70 % (SCL, SDA) | 0.066 .. 0.273 | <= 1 |
| fall 70-30 % (SCL, SDA) | 0.001 .. 0.007 | <= 0.3 |
| SCL low | 10.031 .. 10.224 | >= 4.7 |
| SCL high | 9.496 .. 9.901 | >= 4.0 |
| data setup | 6.768 .. 10.224 | >= 0.25 |
| data hold after SCL falls | 0.943 .. 3.079 | >= 0.3 |
| data valid after SCL falls (the zero after an ACK included, step 29) | 0.000 .. 3.351 | <= 3.45 |
| START hold | 9.999 .. 10.000 | >= 4.0 |
| STOP setup | 9.727 .. 9.934 | >= 4.0 |
| bus free (STOP to START) | 14.496 .. 14.901 | >= 4.7 |
| ACK low level | 0.320 .. 0.339 V | <= 0.4 V |

Capacitance: 100 pF per line is the design figure (4 pF pins, probes included); 250 pF is the largest value run and gives a 0.273 us rise. Nothing above 250 pF is claimed. Rise time only; the standard's 400 pF is not reached by this circuit's pull-up (the 1.2 k limits the sink current to 2.75 mA, inside the chip's 3 mA at 0.4 V).

## Calibration

2,048 mixer corners at 6.765/13.56/29.7 MHz after calibration: -2.09..-0.41, -0.75..+1.36, -1.66..+1.87 dB
(`sim/evidence/calgain.out`); 160 units end at code 19 or 37, none fails the write check. The clock chip's duty and skew
corners alone: -2.15..+1.27 dB.

**Warning (SY-23, all parts at their worst together):** 16,384 mixer and clock-chip corners give -3.79..+0.57,
-2.78..+2.35 and -3.41..+2.87 dB, outside ±3 dB; the shortest mixer select state reaches 1.8 ns
(`sim/evidence/corners.out`).

## 5 V current (100 mA): pass, at most 77.4 mA (transmit)

Table in `architecture.md`; chip currents are datasheet maxima, not simulated. Model (resistive) 4.33 mA in every powered mode (reset 0.51); amplifier outputs idle 0.11, receive 1.27 and 0.80, transmit 3.91 mA (`sim/evidence/sup_*.out`). **Calibration: `sup_cal` did not converge** (ngspice "timestep too small" at 45 us, fifteen option and step variants in `sim/s21/post2/sup_opts.txt`; it converged on the step-20 circuit): the state is receive at low gain plus a CLK2 line, so the low-gain figure (4.33 + 1.27 mA) bounds it, and `summary.py` reports FAIL for exactly this row.

## RF on the unpowered or idle mixer: FILT below ground

In every run with +10 dBm the port clamp's node FILT (mixer pins 7 and 9) swings to -0.85 V, below the chip's
-0.5 V input limit; the TI sheet (section 5.1, `findings/step19/ti3253/`) allows it while the I/O clamp current stays within 50 mA
and the current through VCC or GND within 128 mA. The model's clamp takes at most 12.55 mA peak (`sim/evidence/routine_all.out`):
inside the absolute maximum, outside recommended operation, only under this abuse input. One diode model stands for the chip's clamp; bench #11.
Step 31 (narrowed in steps 32 and 33; this is a sweep result, not a per-clamp bound): a 422-run sweep (`sim/evidence/rfbound.out`, `pad.out`; `architecture.md`, Mixer current bound): the source at J3 at most 40 mA (simulated 39.6), the A clamp at most 12.6 mA, the largest B-port current 44 mA with no clamp reached, supply and ground below 20 mA (100 mA bench limit in D2); nothing is sensed at U_MIX. Step 32: normal switching stress (`sim/s32/`, 171 runs): channel peak 65 mA at a 0.3 ns turn-on (240 mA only for the ideal step), pin peak 37 mA, RMS 9.2 mA, mean 5.7 mA, no clamp reached; `architecture.md`, Normal switching stress.

## Cost (CO-1, 30 USD): 29.65 USD a board at 5, 19.46 at 20

298 placements, 723 joints, 13 extended types; connectors 7.81. Prices and stock of 2026-12-21. 0.35 USD a board
is left (step 20: 0.41; the I2C bus FETs and two 1.2 k pull-ups cost 0.06). The BAT54C (3 parts) and the other preferred types (27 pF, 68 pF) are counted without a loading fee *(check at the quote)*;
one fee gives 30.20, still over the line by 0.20. Not in it: the 0 ohm bridges of LR-1 (about 0.02 USD each), the H7 stacking header's own price
(a straight proxy is used), the kit, the unfitted tap pads. Not checked: a checkout quote, the 2x18 header's height; no footprint is drawn.

## Not run

TX-1 to TX-7, TX-8 outside calibration and the start-up tone, RX-3, RX-4, RX-6, RX-7, LK-1, full SY-23, the longer PR-1 check, the I2C bus with the real chip's input model (4 pF), programming and brownout on real hardware.
The controls were run on the step-21 pass with the same I2C and interlock netlists. Every protection run is at 25 C, nominal tolerances combined as listed in `STEP20.md`.
Earlier results: `sim/s14/old/results.md`.

Older outputs this file cites (`sim/s21/post*`, `sim/s23_run`, step-12 to step-26 directories) were not committed; the judged outputs of the current run are in `sim/evidence/`, and the controls named here are rerun by `sim/run_all.sh`.
