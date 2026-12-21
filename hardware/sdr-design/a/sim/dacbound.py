# current into an unpowered Due's DAC pin (pin at 0 V) with the op-amp node behind it stuck at the rail
import csv
R = {r["param"]: r for r in csv.DictReader(open("delivery/parts.csv")) if r["param"]}
def end(p, e): return float(R[p][e]) * (1 + (1 if e == "max" else -1) * float(R[p]["tc_ppm_c"]) * 10e-6)
vr = 3.3 * 1.02
for c in "iq":
    ra, r2, rb = end(f"r_ra{c}", "min"), end(f"r_r2t{c}", "min"), end(f"r_rb{c}", "max")
    print(f"DAC {c}: {vr / r2 / (1/r2 + 1/rb + 1/ra) / ra * 1e6:.1f} uA")
