# Design A, step 15: review 7 answered

All figures are simulations or price listings; no layout, no hardware. Long runs are on bigben2 (ngspice 45.2).

## Changes

- One search rule, `delivery/calib.py`, used by `drive.py`, the written procedure and `sim/trim.py`.
- Crystal: a 10 pF load part (C20612972) instead of the 12 pF one; no other circuit change.
- J3's four shell posts are pad 2 in `netlist.csv`.

## Calibration

2,048 mixer corners at 6.765/13.56/29.7 MHz after calibration: -2.09..-0.41, -0.75..+1.36, -1.66..+1.87 dB
(`sim/s15/calgain.out`); 160 units end at code 19 or 37, none fails the write check.

## 5 V current (100 mA): pass, at most 77.3 mA (transmit)

Table in `architecture.md`; chip currents are datasheet maxima, not simulated.

## PR-1 and SY-16 with RF, combined extremes, 25 C

32 runs (`sim/s15/prot_all.out`): 13.56 MHz +10 dBm, mixer switching, FET thresholds split (two sets), FET leakage
x10, R +1 %, gate and pin C -5 %, rail 3.366 V, both supply orders, reset, both gains and transmit, with diodes
and with 1 Mohm: A0/A1/DAC0/DAC1 -0.043..3.367 V, at most 14.6 uA per 100 us: pass. One control pin reaches
-0.21 V in reset with V5 first (PR-1's voltage limit names A0, A1, DAC0, DAC1; the current sum includes controls).
Two threshold sets, not every combination.

## PR-1 and SY-16, 25 C

| Cases | Result (-0.2..3.45 V, 100 uA) |
|---|---|
| The interface's routine cases, all ten, nominal, 13.56 MHz +10 dBm, 50 us ramps 100 us apart up and down, transmit with the DACs swinging 0.9 V; each with the Due's diodes and with 1 Mohm (`sim/s14/routine_all.out`) | pins -0.10..3.30 V, at most 12.8 uA: pass |
| Combined extremes, clocks off (`sim/s14/extremes.out`): thresholds at both ends, FET leakage x10, R and C at tolerance, rail 3.366 V with no load or full load; A pins forced, falls of 50 us and 1 ms (32 runs) | pins -0.0..3.37 V, at most 29 uA |
| Shutdown from reception at both gains and transmit, V5 4.5 and 5.25 V (12 runs) | controls at least -0.001 V, at most 0.00 uA |
| D2 dropped with the rail already off (2 runs) | lowest pin -0.16 V |

## RX-5, whole circuit, 300 us transients fitted over the last 200 us, after calibration

| Carrier, gain, mixer corner, V5 (code) | Gain from small-signal | Residue (-30 dBc) |
|---|---|---|
| 6.765 high, late corner, 5.25 V (127) | -0.20/-0.19 dB | -42.0 dBc |
| 13.56 high, nominal mixer, pass FET 1.0 V, 4.5 V (64) | -0.23/-0.20 dB | -38.2 dBc |
| 29.7 high, late corner, 4.5 V (37) | +0.21/-0.16 dB | -39.6 dBc |
| 29.7 low, early corner, 4.5 V (19) | -0.18/+0.02 dB | -40.7 dBc |

All pass, pins 0.09..3.20 V (`sim/s14/rx5full.out`). The two "corner" cases are the mixer delay sets that need the
end codes of the calibration search.

## TX-8 during calibration (CLK2 on, port loaded with 50 ohm)

-48.8 dBm total at the port over 100 and 200 us windows (limit -40 dBm): pass. A1 sees 1.61..1.69 V. 29.7 MHz only;
the mixer model's select feedthrough is limited (`sim/s14/tx8cal.py`).

## Cost (CO-1, 30 USD): 28.85 USD a board at 5, 18.91 at 20

290 placements, 696 joints, 13 extended types; connectors 7.50. Not checked: a checkout quote, stock at the
same time, fit of the 2x18; no footprint or placement is drawn.

## Not run

TX-1 to TX-7, TX-8 outside calibration, RX-3, RX-4, RX-6, RX-7, LK-1, full SY-23, the longer PR-1 check.
RX-5 and TX-8 above are step-14 runs (the crystal is not in the circuit model). Earlier results:
`sim/s14/old/results.md`.

## For the owner

Nothing to decide.
