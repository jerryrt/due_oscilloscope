"""Harness: run delivery/circuit.cir with delivery/drive.py output, the way a test would."""
import subprocess, os, math, cmath, hashlib
PORTS = "RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND PWR_EN RXEN TXEN GAINL SCLN SDAN PWR_OFF DET"
def drive(mode, fc, gain="high", jumper=None):
    a = ["python3", "delivery/drive.py", "--mode", mode, "--carrier", repr(fc), "--gain", gain]
    if jumper: a += ["--jumper", jumper]
    o = subprocess.run(a, capture_output=True, text=True, check=True).stdout
    lo = float([l for l in o.splitlines() if l.startswith("* lo_hz")][0].split()[2])
    return o, lo
def run(tag, mode, fc, extra, save, tstop, tstep, opts="method=gear reltol=1e-2 abstol=1e-9 vntol=1e-4 chgtol=1e-13 trtol=10", gain="high", jumper=None, params={}, tstart=0.0, v5="V5 V5 0 5", temp=25, ctl=None, uic=False, rxonly=False):
    o, lo = drive(mode, fc, gain, jumper)
    src = [l for l in o.splitlines()]
    pp = "\n".join(f".param {k}={v:.10g}" for k, v in params.items())
    net = f"""* {tag}
{chr(10).join(src)}
.include {"circuit_rx.cir" if rxonly else "circuit_tx.cir" if mode=="tx" and ctl is None else "../delivery/circuit.cir"}
{pp}
.temp {temp}
X1 {PORTS} sdr
{v5}
{extra}
"""
    if ctl is None:
        net += f""".options {opts}
.tran {tstep} {tstop} {tstart} {tstep} {'uic' if uic else ''}
.control
set filetype=ascii
run
wrdata _{tag}.dat {' '.join(save)}
.endc
.end
"""
    else:
        net += ctl + "\n.end\n"
    open(f"sim/_{tag}.cir", "w").write(net)
    r = subprocess.run(["ngspice", "-b", f"_{tag}.cir"], cwd="sim", capture_output=True, text=True, timeout=1200)
    out = r.stdout + r.stderr
    if ctl is not None: return out, lo
    if not os.path.exists(f"sim/_{tag}.dat"):
        raise RuntimeError(out[-3000:])
    cols = [[] for _ in range(len(save) + 1)]
    for l in open(f"sim/_{tag}.dat"):
        v = l.split()
        cols[0].append(float(v[0]))
        for i in range(len(save)): cols[i + 1].append(float(v[2 * i + 1]))
    os.remove(f"sim/_{tag}.dat")
    if cols[0][-1] < tstop * 0.99: raise RuntimeError("stopped early\n" + out[-3000:])
    return cols, lo
def line(t, v, f, t0, t1):
    """complex amplitude at f over [t0,t1], trapezoid on the simulator's own points"""
    s = 0j; w = -2j * math.pi * f; prev = None
    for i in range(len(t)):
        if t[i] < t0 or t[i] > t1: continue
        cur = v[i] * cmath.exp(w * t[i])
        if prev is not None: s += (cur + prev[1]) * (t[i] - prev[0]) / 2
        prev = (t[i], cur); tl = t[i]
        if 'tf' not in dir(): pass
    return 2 * s / (t1 - t0)
