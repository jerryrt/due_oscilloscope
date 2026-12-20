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
    for net in "TXEN GAIN CLK0 CLK1 CLK2 CLK3".split():
        print(f"Rpu{net} {net} due33 100k")
else:
    print(f"Vtxen TXEN 0 {3.3 if a.mode == 'tx' else 0}")
    print(f"Vgain GAIN 0 {3.3 if a.gain == 'high' else 0}")
    for k in range(4):
        if a.mode == "idle":
            print(f"Vclk{k} CLK{k} 0 0")
        else:
            print(f"Vclk{k} CLK{k} 0 PULSE(0 3.3 {k * T / 4:.12g} 1n 1n {T / 4 - 1e-9:.12g} {T:.12g})")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
