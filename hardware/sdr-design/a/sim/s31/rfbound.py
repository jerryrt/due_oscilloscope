# Step 31: worst-case bound on the mixer's clamp (50 mA per port) and VCC/ground (128 mA) currents under RF at J3, for D2, #11, #11b, #11c and normal operation.
# The RF source is a bench condition: at most 2 V peak EMF behind 50 ohm (+10 dBm available; an attenuator only lowers it). Swept: the three filters, 1 to 60 MHz at 16
# frequencies including the three carriers, four board states (V5 on with the Due rail off = mixer unpowered; receive both gains; transmit), the model's clamp at Rs 10 ohm (as delivered)
# and at 0.5 ohm and IS x100 (a much harder clamp: a bound, not the part). Reads: peak current in the FILT clamp (both A pins together), peak current through each of the
# eight B-port series resistors, and the peak current in the generator. usage: rfbound.py NPROC OUT
import subprocess, sys, os, re, numpy as np
from multiprocessing import Pool
PORTS = "RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND PWR_EN RXEN TXEN GAINL SCLN SDAN PWR_OFF DET"
BR = [f"@r.x1.{n}[i]" for n in ("rlr0","rlr1","rlr2","rlr3","rlt0","rlt1","rlt2","rlt3")]
TS = int(os.environ.get('RF_T', 16))
STATES = {"dead": (0, 0, "rxhi"), "v5_1": (1, 0, "rxhi"), "v5_2": (2, 0, "rxhi"), "v5_3": (3, 0, "rxhi"), "v5_4": (4, 0, "rxhi"), "off": (5, 0, "rxhi"),
          "rx_v2": (2, 3.3, "rxhi"), "rx_v3": (3, 3.3, "rxhi"), "rx_v4": (4, 3.3, "rxhi"), "rxhi": (5, 3.3, "rxhi"), "rxlo": (5, 3.3, "rxlo"),
          "tx_v2": (2, 3.3, "tx"), "tx_v3": (3, 3.3, "tx"), "tx": (5, 3.3, "tx")}
def netlist(tag, jumper, fc, state, hard, amp=2.0):
    v5, due, mode = STATES[state]
    lv = {"PWR_EN": 1 if due else 0, "PWR_OFF": 0, "RXEN": 1 if mode.startswith("rx") else 0, "TXEN": 1 if mode == "tx" else 0, "GAINL": 1 if mode == "rxlo" else 0, "SCLN": 0, "SDAN": 0}
    n = f"* {tag}\n.param jumper={jumper} lo_per={1/fc}\n.include ../delivery/circuit.cir\n"
    if hard: n += ".model desd D(IS=1e-12 RS=0.5)\n"
    n += f"X1 {PORTS} sdr\nV5 V5 0 {v5}\nVdue due 0 {due}\nVclk1 clk1 0 0\nVclkt clktone 0 0\n"
    for p, v in lv.items():
        n += f"V{p} {p} 0 {v*due}\n" if p in ("PWR_EN", "RXEN", "TXEN", "GAINL", "SCLN", "SDAN", "PWR_OFF") else ""
    lvd = (2.55 if mode == "tx" else 1.65)
    n += f"VDAC0 DAC0 0 {lvd}\nVDAC1 DAC1 0 {lvd}\nRa1 A1 0 1meg\nRa0 A0 0 1meg\nRdet DET 0 1meg\n"
    if due:      # the select clock runs in the powered states: a 1 ns edge square at the carrier
        per = 1 / fc; w = per / 2 - 1e-9
        n += f"Vclk0 clk0 0 PULSE(0 3.3 0 1n 1n {w:.9g} {per:.9g})\n"
    else: n += "Vclk0 clk0 0 0\n"
    n += f"Vrf s 0 SIN(0 {amp} {fc + 10e3})\nRrf s RF_RX 50\n"
    save = ["@d.x1.dfm[id]", "i(vrf)", "v(filt)"] + BR
    step = min(2e-9, 1 / fc / 24)
    n += (f".options reltol=5e-3 abstol=1e-9 vntol=1e-4 method=gear\n.control\nsave {' '.join(save)}\ntran {step:g} {TS}u {TS - 4}u {step:g}\n"
          f"wrdata _{tag}.dat {' '.join(save)}\n.endc\n.end\n")
    return n
def job(a):
    jumper, fc, state, hard, amp = a
    tag = f"b{jumper}_{fc/1e6:g}_{state}_{int(hard)}_{amp:g}"
    open(f"sim/s31/_{tag}.cir", "w").write(netlist(tag, jumper, fc, state, hard, amp).replace("../delivery", "../../delivery"))
    try:
        subprocess.run(["ngspice", "-b", f"_{tag}.cir"], cwd="sim/s31", capture_output=True, text=True, timeout=600, env={**os.environ, "OMP_NUM_THREADS": "1"})
        x = np.loadtxt(f"sim/s31/_{tag}.dat")
    except Exception as e:
        return (a, None, str(e)[:60])
    finally:
        for f in (f"sim/s31/_{tag}.dat", f"sim/s31/_{tag}.cir"):
            if os.path.exists(f): os.remove(f)
    c = x[:, 1::2].T
    return (a, [float(np.abs(c[0]).max()), float(np.abs(c[1]).max()), float(np.abs(c[2]).max())] + [float(np.abs(v).max()) for v in c[3:]], "")
if __name__ == "__main__":
    fs = [float(m) * 1e6 for m in os.environ.get('RF_FS', '1,3,6.765,10,13.56,20,29.7,50').split(',')]
    jobs = [(j, f, s, h, 2.0) for j in (0, 1, 2) for f in fs for s in STATES for h in ((False, True) if s == "dead" else (False,))]
    jobs += [(0, 13.56e6, s, False, 0.0) for s in STATES]       # control: no RF, the start-up transient alone
    if os.environ.get('RF_PAD'):       # #11c: transmit with the 20 dB pad between the generator and J3 (0.2 V EMF)
        jobs = [(j, f, s, False, 0.2) for j in (0, 1, 2) for f in fs for s in ('tx', 'tx_v3')]
    if len(sys.argv) > 3: jobs = jobs[:int(sys.argv[3])]
    with Pool(int(sys.argv[1])) as p, open(sys.argv[2], "w") as out:
        for a, r, e in p.imap_unordered(job, jobs):
            out.write(repr((a, r, e)) + "\n"); out.flush()
