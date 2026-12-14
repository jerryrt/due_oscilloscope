#!/usr/bin/env python3
"""The stand-in's drive script, in the form docs/sdr-interface.md fixes."""
import argparse

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=("rx", "tx", "idle", "reset"), required=True)
p.add_argument("--carrier", type=float, required=True)
p.add_argument("--gain", choices=("low", "high"), required=True)
p.add_argument("--jumper", choices=("LOW", "HIGH", "BASE"))
a = p.parse_args()

jumper = a.jumper or ("LOW" if a.carrier < 14.35e6 else "HIGH")
print(f"* stand-in drive: mode={a.mode} carrier={a.carrier:g} gain={a.gain}")
print(f"* lo_hz {round(a.carrier / 1000) * 1000}")
print(f".param jumper={dict(LOW=0,HIGH=1,BASE=2)[jumper]}")
if a.mode == "reset":
    # the Due drives nothing: each control sees only its pull-up
    print("Vpu due33 0 3.3\nRpu1 TXEN due33 100k\nRpu2 GAIN due33 100k")
else:
    print(f"Vtxen TXEN 0 {3.3 if a.mode == 'tx' else 0}")
    print(f"Vgain GAIN 0 {3.3 if a.gain == 'high' else 0}")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
print(f".param fc={a.carrier} high={int(a.gain == 'high')}")
