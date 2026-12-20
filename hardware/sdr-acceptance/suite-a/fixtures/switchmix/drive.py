#!/usr/bin/env python3
import argparse

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=("rx", "tx", "idle", "reset"), required=True)
p.add_argument("--carrier", type=float, required=True)
p.add_argument("--gain", choices=("low", "high"), required=True)
p.add_argument("--jumper", choices=("LOW", "HIGH", "BASE"))
a = p.parse_args()

jumper = a.jumper or ("LOW" if a.carrier < 14.35e6 else "HIGH")
lo = round(a.carrier / 1000) * 1000
T = 1 / lo
print(f"* lo_hz {lo}")
print(f".param jumper={dict(LOW=0, HIGH=1, BASE=2)[jumper]}")
if a.mode == "reset":
    print("Vpu due33 0 3.3")
    for n in ("P0", "P1", "P2", "P3", "GAIN"):
        print(f"R{n} {n} due33 100k")
else:
    edge = 1e-9
    for k in range(4):
        print(f"Vp{k} P{k} 0 PULSE(0 3.3 {k * T / 4:.17g} {edge} {edge} {T / 4 - edge:.17g} {T:.17g})")
    print(f"Vgain GAIN 0 {3.3 if a.gain == 'high' else 0}")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
