import re
def sub(f, a, b):
    s = open(f).read(); assert a in s, (f, a); open(f, "w").write(s.replace(a, b, 1))
A = "architecture.md"
s = open(A).read(); i = s.index("  No instrument. HIGH jumpers"); j = s.index("- **Set-up:**")
s = s[:i] + "  No instrument. HIGH jumpers fitted, nothing on the antenna port (the expected levels assume it open).\n" + s[j:]
i = s.index("- **Search:**"); j = s.index("- **What is stored:**")
s = s[:i] + """- **Search** (`delivery/calib.py`, the one copy that host, `drive.py` and the simulation use): start at code
  28 - round(1.6 x signed I/Q in dB) held to 19..37, step while |I/Q| falls. Only the codes 19..37 are used: at
  an end the best legal code is kept, whatever lies beyond. Two codes within 0.1 dB of each other: the one
  nearer 28. The result's neighbours inside 19..37 (at an end, the inward one only) must differ from it by
  0.3 to 0.9 dB, signed, which shows the writes arrive; else the board fails. CLK2 off.
""" + s[j:]
s = s.replace("(`sim/s13/calgain.py`).", "(`sim/s15/calgain.py`; 160 cases end at code 19 or 37,\nnone fails the write check, up to 1.94 dB of I/Q is left in such a unit).")
open(A, "w").write(s)
sub(A, "DAC0, DAC1 have no switch: they meet 22 k |", "DAC0, DAC1 have no switch: 47 k, then 150 k to ground and 33 k to the input |")
i = open(A).read(); a = i.index("`delivery/bom_jlc.csv` lists"); b = i.index("Board area with")
i = i[:a] + i[a:b].replace("285 placements, 12 extended part types", "290 placements, 13 extended part types").split("The crystal load capacitors")[0] + \
    "The crystal is a 10 pF\nload part (TKD SX32Y025000BA1T001, C20612972), matched to the Si5351A's internal 10 pF (register 183, its reset\nvalue); no external load capacitors. Frequency pull from board stray capacitance is not calculated.\n" + i[b:]
open(A, "w").write(i)
sub(A, "supply capacitor in the circuit.", """supply capacitor in the circuit. The rail is not always dead in reset: while V5 ramps first it reaches up to 1.9 V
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
windows, the model's lumped 55 mA removed, amplifier outputs' sourced current added).""")
r = open("results.md").read()
r = r.replace("# Design A, step 14: review 6 answered", "# Design A, step 15: review 7 answered")
a = r.index("## Changes"); b = r.index("## PR-1 and SY-16, 25 C")
r = r[:a] + """## Changes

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

""" + r[b:]
r = r.replace("(Older heading)", "")
r = r.replace("## Cost (CO-1, 30 USD): 28.29 USD a board at 5, 18.79 at 20", "## Cost (CO-1, 30 USD): 28.85 USD a board at 5, 18.91 at 20")
r = r.replace("12 extended types; connectors 7.50", "13 extended types; connectors 7.50").replace("LK-1, full SY-23, the longer PR-1 check, board current.", "LK-1, full SY-23, the longer PR-1 check.\nRX-5 and TX-8 above are step-14 runs (the crystal is not in the circuit model).")
open("results.md", "w").write(r)
