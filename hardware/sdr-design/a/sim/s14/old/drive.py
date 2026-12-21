#!/usr/bin/env python3
"""Drive file of design A (docs/sdr-interface.md)."""
import argparse

XTAL = 25e6
DEN = 1048575

def divider(carrier):
    """Even output divider, 118 at most: N + the calibration's 9 steps must fit the 7-bit phase register."""
    n = int(870e6 // carrier)
    return min(n - n % 2, 118)

def synth(carrier):
    """Si5351A: CLK0/CLK1 from PLLA, even integer divider N, CLK1 phase offset N quarter VCO periods."""
    n = divider(carrier)
    ratio = n * carrier / XTAL
    a = int(ratio)
    b = round((ratio - a) * DEN)
    return XTAL * (a + b / DEN) / n

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=("rx", "tx", "idle", "reset"), required=True)
p.add_argument("--carrier", type=float, required=True)
p.add_argument("--gain", choices=("low", "high"), required=True)
p.add_argument("--jumper", choices=("LOW", "HIGH", "BASE"))
# One-time receive calibration of each board (architecture.md): HIGH jumper fitted, nothing on the antenna port, low
# gain, CLK2 at LO + 10 kHz (--cal). The host fits the 10 kHz line at A1 and A0 over whole cycles, rejects a capture
# outside 0.05..3.15 V, stores the signed CLK1 time shift, and sends the code at every tune. Nominal = N.
p.add_argument("--trim", type=int, help="CLK1 phase code in receive; default the divider N (a quarter period)")
p.add_argument("--cal", action="store_true", help="receive calibration: CLK2 on at LO + 10 kHz (29.7 MHz, gain low)")
a = p.parse_args()
if a.cal and (a.mode != "rx" or a.gain != "low" or a.carrier != 29.7e6 or a.jumper not in (None, "HIGH")):
    p.error("--cal wants --mode rx --carrier 29.7e6 --gain low and the HIGH jumper")

jumper = a.jumper or ("BASE" if a.carrier < 8e6 else "LOW" if a.carrier <= 14.35e6 else "HIGH")
lo = synth(a.carrier)
per = 1.0 / lo
n = divider(a.carrier)
code = n if a.trim is None or a.mode != "rx" else max(n - 9, min(n + 9, 127, a.trim))
print(f"* design A drive: mode={a.mode} carrier={a.carrier:g} gain={a.gain}")
print(f"* lo_hz {lo:.3f}")
print(f".param jumper={ {'LOW': 0, 'HIGH': 1, 'BASE': 2}[jumper]}")
print(f".param lo_per={per:.12g}")
CONTROLS = ("PWR_EN", "RXEN", "TXEN", "GAINL", "SCLN", "SDAN", "PWR_OFF", "DET")
if a.mode == "reset":
    print("Vpu due33 0 3.3")
    for i, c in enumerate(CONTROLS):
        print(f"Rpu{i} {c} due33 100k")
else:
    # all but PWR_EN and PWR_OFF act through a FET to ground: a high pin pulls the shield node low
    level = {"PWR_EN": 3.3, "RXEN": 3.3 if a.mode == "rx" else 0, "TXEN": 3.3 if a.mode == "tx" else 0,
             "GAINL": 0 if a.gain == "high" else 3.3, "SCLN": 0, "SDAN": 0, "PWR_OFF": 0}
    for c, v in level.items():
        print(f"V{c.lower()} {c} 0 {v}")
if a.mode in ("rx", "tx"):
    edge = 1.7e-9      # 0-100 %; datasheet 1 ns typ, 1.5 ns max 20-80 %
    w = per / 2 - edge
    print(f"Vclk0 clk0 0 PULSE(0 3.3 0 {edge} {edge} {w:.12g} {per:.12g})")
    print(f"Vclk1 clk1 0 PULSE(0 3.3 {code * per / (4 * n):.12g} {edge} {edge} {w:.12g} {per:.12g})")
else:
    print("Vclk0 clk0 0 0")
    print("Vclk1 clk1 0 0")
if a.cal:
    t = 28 / 831.88e6      # PLLB at 831.88 MHz, divided by 28
    print(f"Vclkt clktone 0 PULSE(0 3.3 0 {edge} {edge} {t / 2 - edge:.12g} {t:.12g})")
else:
    print("Vclkt clktone 0 0")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
