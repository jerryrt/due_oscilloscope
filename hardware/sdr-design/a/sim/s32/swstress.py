# Step 32: ordinary-operation switching stress of the mixer (U_MIX). usage: swstress.py NPROC OUT [limit]
# Real stimulus from delivery/drive.py (quadrature CLK1 delay, enables, jumper), the board's own tx DAC levels, finite switch turn-on and
# the sheet's enable/disable spread (overlap and gap). Each of the eight channels is a linear-conductance ramp Ron over T (the model limit: the
# sheet gives no turn-on edge, only ten/tdis from S to the output, 1 to 4 / 1 to 5.5 ns at 3.3 V +-0.3 V; T brackets it), so the channel current
# is derived: I_sw = I(R in series with the port) + I(port capacitance). Reports, per class of current: peak, RMS and mean over the last 250 ns.
import subprocess, sys, os, re, numpy as np
from multiprocessing import Pool
PY = os.environ.get("VPY", "python3")
PORTS = "RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND PWR_EN RXEN TXEN GAINL SCLN SDAN PWR_OFF DET"
JMP = {6.765e6: ("BASE", 2, "rj1bs"), 13.56e6: ("LOW", 0, "rj1l"), 29.7e6: ("HIGH", 1, "rj1h")}
TIM = {"nominal": (2.5e-9, 3e-9), "overlap": (1e-9, 5.5e-9), "gap": (4e-9, 1e-9)}      # ten, tdis for all eight channels
DAC = [(1.65, 1.65), (0.55, 0.55), (2.75, 2.75), (0.55, 2.75), (2.75, 0.55)]
def circ(T):
    s = open("delivery/circuit.cir").read()
    if os.environ.get("ABRUPT"): return s       # the delivered ideal SW model, for comparison with review 19 (limits: no finite turn-on)
    s = re.sub(r"^S(rx|tx)(\d) FILT l([rt])\d (g[rt]\d) 0 swx$", lambda m: f"B{m[1]}{m[2]} FILT l{m[3]}{m[2]} I = V(FILT,l{m[3]}{m[2]})*min(max(V({m[4]}),0),1)/{{ron}}\nRoff{m[1]}{m[2]} FILT l{m[3]}{m[2]} 20meg", s, flags=re.M)
    s = s.replace("dac_bridge(out_low=0 out_high=1 t_rise=0.3n t_fall=0.3n)", f"dac_bridge(out_low=0 out_high=1 t_rise={T:g} t_fall={T:g})")
    return s
def job(a):
    fc, mode, T, tim, dac = a
    jn, jx, rj = JMP[fc]
    tag = f"s{fc/1e6:g}_{mode}_{T*1e9:g}_{tim}_{dac[0]}_{dac[1]}"
    o = subprocess.run([PY, "-B", "delivery/drive.py", "--mode", mode, "--carrier", repr(fc), "--gain", "high", "--jumper", jn], capture_output=True, text=True, check=True).stdout
    ten, tdis = TIM[tim]
    par = "".join(f".param ten_{c}{k}={ten}\n.param tdis_{c}{k}={tdis}\n" for c in "rt" for k in range(4))
    rfv = "Vrf s 0 SIN(0 0.1 %g)\nRrf s RF_RX 50\n" % (fc + 10e3) if mode == "rx" else "Rrf RF_RX 0 50\n"
    dv = f"VDAC0 DAC0 0 {dac[0]}\nVDAC1 DAC1 0 {dac[1]}\n"
    save = []
    for k in range(4): save += [f"@r.x1.rlr{k}[i]", f"@c.x1.clr{k}[i]", f"@r.x1.rlt{k}[i]", f"@c.x1.clt{k}[i]", f"v(x1.lr{k})", f"v(x1.lt{k})"]
    save += ["v(filt)", f"@r.x1.{rj}[i]", "@r.x1.rfb[i]"]
    n = (f"* {tag}\n{o}\n.include _{tag}.circ\nX1 {PORTS} sdr\nV5 V5 0 5\n{dv}{rfv}Vc0 junk 0 0\nRa1 A1 0 1meg\nRa0 A0 0 1meg\nRdet DET 0 1meg\n{par}"
         f".options reltol=2e-3 abstol=1e-9 vntol=1e-5 method=gear\n.control\nsave {' '.join(save)}\ntran 0.1n 0.45u 0.15u 0.1n\nwrdata _{tag}.dat {' '.join(save)}\n.endc\n.end\n")
    open(f"sim/s32/_{tag}.circ", "w").write(circ(T).replace("../delivery", "../../delivery")); open(f"sim/s32/_{tag}.cir", "w").write(n)
    try:
        rr = subprocess.run(["ngspice", "-b", f"_{tag}.cir"], cwd="sim/s32", capture_output=True, text=True, timeout=900, env={**os.environ, "OMP_NUM_THREADS": "1"})
        if os.environ.get("DBG"): print((rr.stdout + rr.stderr)[-1500:], flush=True)
        x = np.loadtxt(f"sim/s32/_{tag}.dat")
    except Exception as e:
        return (a, None, str(e)[:80])
    finally:
        for f in (f"_{tag}.dat", f"_{tag}.cir", f"_{tag}.circ"):
            if os.path.exists("sim/s32/" + f): os.remove("sim/s32/" + f)
    t = x[:, 0]; c = x[:, 1::2].T
    w = t >= t[-1] - 250e-9
    def st(v): v = v[w]; return [float(np.abs(v).max()), float(np.sqrt((v * v).mean())), float(v.mean())]
    sw = []; bp = []; vb = []
    for k in range(4):
        r0, c0, r1, c1, vlr, vlt = c[6 * k:6 * k + 6]
        sw += [r0 + c0, r1 + c1]; bp += [r0, r1]; vb += [vlr, vlt]
    rx_sw = [sw[2 * k] for k in range(4)]; tx_sw = [sw[2 * k + 1] for k in range(4)]
    ext = c[25] + c[26]       # current from the filter and from Rfb into the FILT node (both A pins together)
    res = {"sw": max(st(s)[0] for s in sw), "sw_rms": max(st(s)[1] for s in sw), "sw_mean": max(abs(st(s)[2]) for s in sw),
           "pin": max(st(s)[0] for s in bp), "pin_rms": max(st(s)[1] for s in bp), "pin_mean": max(abs(st(s)[2]) for s in bp),
           "a7": st(sum(rx_sw)), "a9": st(sum(tx_sw)), "ext": st(ext),
           "vmin": float(min(np.min(v[w]) for v in vb + [c[24]])), "vmax": float(max(np.max(v[w]) for v in vb + [c[24]]))}
    return (a, res, "")
if __name__ == "__main__":
    if os.environ.get("ABRUPT"): jobs = [(fc, "tx", 0.3e-9, tim, (2.55, 2.55)) for fc in JMP for tim in TIM]
    else: jobs = [(fc, "tx", T, tim, d) for fc in JMP for T in (0.3e-9, 1e-9, 2.5e-9) for tim in TIM for d in DAC]
    if not os.environ.get("ABRUPT"): jobs += [(fc, "rx", T, tim, (1.65, 1.65)) for fc in JMP for T in (0.3e-9, 1e-9, 2.5e-9) for tim in TIM]
    if len(sys.argv) > 3: jobs = jobs[:int(sys.argv[3])]
    with Pool(int(sys.argv[1])) as p, open(sys.argv[2], "w") as out:
        for a, r, e in p.imap_unordered(job, jobs): out.write(repr((a, r, e)) + "\n"); out.flush()
