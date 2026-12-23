#!/usr/bin/env python3
"""Drive file of design A (docs/sdr-interface.md)."""
import argparse
import calib

XTAL, DEN, divider, synth = calib.XTAL, calib.DEN, calib.divider, calib.synth      # one home for the synthesis

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=("rx", "tx", "idle", "reset"), required=True)
p.add_argument("--carrier", type=float, required=True)
p.add_argument("--gain", choices=("low", "high"), required=True)
p.add_argument("--jumper", choices=("LOW", "HIGH", "BASE"))
# One-time receive calibration of each board (architecture.md): HIGH jumper fitted, nothing on the antenna port, low
# gain, CLK2 at LO + 10 kHz (--cal). The host fits the 10 kHz line at A1 and A0 over whole cycles, rejects a capture
# outside 0.05..2.75 V, stores the signed CLK1 time shift, and sends the code at every tune. Nominal = N.
p.add_argument("--trim", type=int, help="CLK1 phase code in receive; default the divider N (a quarter period)")
p.add_argument("--cal", action="store_true", help="receive calibration: CLK2 on at LO + 10 kHz (29.7 MHz, gain low)")
p.add_argument("--tune", type=int, default=None, help="tune check: CLK2 on at LO + 31 kHz + 1 kHz x (N mod 7) in receive, at any receive carrier (the divider follows the carrier)")
p.add_argument("--startup", action="store_true", help="start-up check: CLK2 on at LO + 30 kHz in receive (a second receive state)")
p.add_argument("--d2", type=float, default=3.3, help="the level the Due holds on D2 (PWR_EN), volts: the gate drive of the series switches follows it (bench 21, RX-5 at 2.6 and 3.2 V)")
p.add_argument("--ppm", type=float, default=0.0, help="the board's measured crystal error")
p.add_argument("--record", help="calibration records (calib.store); with --board: ppm (and, outside --cal, the code) from it, transmit guarded")
p.add_argument("--board", help="this board's name in --record")
a = p.parse_args()
if (a.record is None) != (a.board is None):
    p.error("--record goes with --board")
if a.record and (a.ppm or (a.trim is not None and not a.cal)):
    p.error("--record gives the ppm, and the code unless --cal is searching: no --ppm, and --trim only with --cal")
if a.cal and a.startup:
    p.error("--cal and --startup are two different tones")
code_ = None
if a.record:
    try:
        a.ppm, code_ = calib.tune(a.record, a.board, a.carrier, a.mode, divider(a.carrier))
    except calib.CalError as e:
        p.error(str(e))
    if a.cal: code_ = None                  # the search is what finds the code; the record supplies the crystal only
if not abs(a.ppm) <= calib.PPM_MAX:
    p.error("--ppm out of range")
if a.startup and (a.mode != "rx" or a.carrier != 29.7e6):
    p.error("--startup wants --mode rx --carrier 29.7e6")
if a.tune is not None and a.mode != "rx":
    p.error("--tune wants --mode rx (the tune check runs in receive, D3 high and D4 low)")
if a.cal and (a.mode != "rx" or a.gain != "low" or a.carrier != 29.7e6 or a.jumper not in (None, "HIGH")):
    p.error("--cal wants --mode rx --carrier 29.7e6 --gain low and the HIGH jumper")

jumper = a.jumper or ("BASE" if a.carrier < 8e6 else "LOW" if a.carrier <= 14.35e6 else "HIGH")
lo = synth(a.carrier, a.ppm)
per = 1.0 / lo
n = divider(a.carrier)
code = n if a.trim is None or a.mode != "rx" else calib.hold(a.trim, n)
if code_ is not None:
    code = code_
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
    # RXEN, TXEN and GAINL read through 74HC14 inputs (4.7 k pull-downs); SCLN and SDAN drive the gates of the open-drain FETs Q7 and Q8 (a high on D6/D7 pulls the bus line low), idle here
    level = {"PWR_EN": a.d2, "RXEN": 3.3 if a.mode == "rx" else 0, "TXEN": 3.3 if a.mode == "tx" else 0,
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
if a.cal or a.startup or a.tune is not None:      # PLLB from this board's crystal, divided by the carrier's divider (28 at 29.7 MHz): the line the synthesiser really makes
    t = 1 / calib.clk2_hz(a.ppm, a.carrier, 10e3 if a.cal else 30e3 if a.startup else calib.tune_offset(a.tune))
    print(f"Vclkt clktone 0 PULSE(0 3.3 0 {edge} {edge} {t / 2 - edge:.12g} {t:.12g})")
else:
    print("Vclkt clktone 0 0")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
