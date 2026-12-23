# Step 9 copy of pr1g.py for the series-FET isolation. PR-1 and pin stress on delivery/circuit.cir: every control, DAC and A pin, every 100 us window sliding.
# An unpowered Due drives nothing (two anti-parallel diodes per pin). Outputs of a Due above 0.5 V drive
# (pessimistic for a partly powered Due). usage: pr1g.py NPROC SET...   SET = prefix of a case name
import subprocess, sys, os, numpy as np
from multiprocessing import Pool
exec(open("sim/run.py").read())
OUT = ["PWR_EN","RXEN","TXEN","GAINL","SCLN","SDAN","PWR_OFF","DAC0","DAC1"]; IN = ["A0","A1","DET"]
CTL = ["RXEN","TXEN","GAINL","SCLN","SDAN","PWR_OFF"]
def pwl(a): return "PWL(" + " ".join(f"{t:.9g} {v}" for t, v in a) + ")"
def up(v, d, r): return pwl([(0,0),(d+1e-9,0),(d+r,v)])
def dn(v, d, r): return pwl([(0,0),(50e-6,v),(d,v),(d+r,0)])     # up first: no operating point at power
def peak(x, t, hi):
    """the extreme of a sampled waveform, refined by the parabola through the extreme sample and its two neighbours
    (a peak between two samples is higher than either): never less extreme than the raw sample"""
    x = np.asarray(x, float); k = int(x.argmax() if hi else x.argmin()); raw = x[k]
    if 0 < k < len(x) - 1:
        h0, h2 = t[k-1] - t[k], t[k+1] - t[k]; d0, d2 = x[k-1] - raw, x[k+1] - raw
        det = h0 * h2 * (h2 - h0)
        if det != 0:
            a_ = (d2 * h0 - d0 * h2) / det; b_ = (d0 * h2 * h2 - d2 * h0 * h0) / det
            if a_ != 0 and (a_ < 0) == hi and abs(b_ / (2 * a_)) <= max(abs(h0), abs(h2)):
                v = raw - b_ * b_ / (4 * a_)
                return float(max(v, raw) if hi else min(v, raw))
    return float(raw)
def case(name, v5, due, mode, rf=0, fc=13.56e6, tstop=4e-3, step=1e-6, diodes=True, params={}, en=None, loose=()):
    lv = {"PWR_EN":1,"PWR_OFF":0,"RXEN":1 if mode.startswith("rx") else 0,"TXEN":1 if mode=="tx" else 0,
          "GAINL":1 if mode=="rxlo" else 0,"SCLN":0,"SDAN":0}
    lv["DAC0"] = lv["DAC1"] = (2.55 if mode=="tx" else 1.65)/3.3
    n = f"* {name}\n.param jumper=0 lo_per={1/fc}\n.include ../delivery/circuit.cir\n"
    n += "".join(f".param {k}={v}\n" for k, v in params.items())
    n += f"X1 {PORTS} sdr\nV5 V5 0 {v5}\nVdue due 0 {due}\nVclk0 clk0 0 0\nVclk1 clk1 0 0\nVclkt clktone 0 0\n"
    sense = []
    for p in OUT + IN:
        driven = (mode == "reset" or p in OUT) and p not in loose
        if p == "PWR_EN" and en:
            n += f"Ven sPWR_EN 0 {en}\nBrPWR_EN sPWR_EN PWR_EN I=V(sPWR_EN,PWR_EN)*0.02\nRlPWR_EN PWR_EN 0 1meg\n"
            continue
        if driven:
            level, r = (1, 1e5) if mode == "reset" else (lv[p], 50)
            n += f"Bs{p} s{p} 0 V=V(due)*{level:.4f}\nBr{p} s{p} {p} I=V(s{p},{p})*(V(due)>0.5 ? {1/r:.6g} : 1e-12)\n"
        if diodes:
            n += f"Vu{p} {p} u{p} 0\nDu{p} u{p} due DUE\nVl{p} l{p} {p} 0\nDl{p} 0 l{p} DUE\n"
            sense += [f"i(vu{p.lower()})", f"i(vl{p.lower()})"]
        else: n += f"Rl{p} {p} 0 1meg\n"
    n += ".model DUE D(IS=1e-14)\n"
    n += f"Vrf s 0 SIN(0 {rf} {fc+10e3})\nRrf s RF_RX 50\n" if rf else "Rrf RF_RX 0 50\n"
    save = ["v(a0)","v(a1)","v(dac0)","v(dac1)","v(det)","v(filt)","v(x1.swg)","v(x1.vr)","@d.x1.dfm[id]","v(pwr_en)"] + [f"v({p.lower()})" for p in CTL] + sense
    tag = "g_" + name
    n += (f".options reltol=5e-3 abstol=1e-9 vntol=1e-4 method=gear\n.control\nsave {' '.join(save)}\n"
          f"tran {step:g} {tstop:g} 0 {step:g}\nwrdata _{tag}.dat {' '.join(save)}\n.endc\n.end\n")
    open(f"sim/_{tag}.cir", "w").write(n)
    try:
        subprocess.run(["ngspice","-b",f"_{tag}.cir"], cwd="sim", capture_output=True, text=True,
                       timeout=500, env={**os.environ, "OMP_NUM_THREADS": "1"})
        x = np.loadtxt(f"sim/_{tag}.dat")
    except Exception as e:
        return f"{name}: NOT RUN ({type(e).__name__})"
    finally:
        for f in (f"sim/_{tag}.dat",):
            if os.path.exists(f): os.remove(f)
    t = x[:,0]; c = x[:,1::2].T
    if t[-1] < tstop*0.99: return f"{name}: NOT RUN (stopped at {t[-1]:.3g} s)"
    if os.path.exists(f"sim/_{tag}.cir"): os.remove(f"sim/_{tag}.cir")
    a = c[:4]; filt = c[5]; swg = c[6]; dfm = c[8]; ctl = c[9:10+len(CTL)]
    mn = lambda v: peak(v, t, False); mx = lambda v: peak(v, t, True)
    pk = [mn(v) for v in ctl]; ck = [mx(v) for v in ctl]; names = ["PWR_EN"] + CTL
    s = (f"{name}: min A0/A1/DAC0/DAC1 " + "/".join(f"{mn(x):.3f}" for x in a) + f", max {max(mx(x) for x in a):.3f} V, A2 {mn(c[4]):.3f}..{mx(c[4]):.3f}, "
         f"FILT {mn(filt):.3f}..{mx(filt):.3f} V, FILT clamp {np.abs(dfm).max()*1e3:.2f} mA pk, gate node max {swg.max():.3f} V, D2 max {mx(c[9]):.2f} V, "
         f"controls min {min(pk):.3f} V ({names[pk.index(min(pk))]}), controls max {max(ck):.3f} V ({names[ck.index(max(ck))]}), rail max {c[7].max():.2f} V")
    if diodes:
        I = np.abs(c[10+len(CTL):]).sum(0)
        if os.environ.get("PINDBG"):
            for j, nm_ in enumerate([q_+d_ for q_ in ['PWR_EN']+CTL+['A0','A1','A2','DAC0','DAC1'] for d_ in ('_u','_l')][:0]): pass
            pk_ = np.abs(c[10+len(CTL):]).max(1); print(name, 'per-source peak uA', ' '.join(f'{v*1e6:.0f}' for v in pk_), 'order', ' '.join(p_+d_ for p_ in OUT+IN for d_ in ('u','l')), flush=True)
        q = np.concatenate(([0], np.cumsum(0.5*(I[1:]+I[:-1])*np.diff(t))))
        w = min(100e-6, t[-1])
        starts = np.concatenate((t, t - w)); starts = starts[(starts >= 0) & (starts <= t[-1]-w)]
        avg = (np.interp(starts+w, t, q) - np.interp(starts, t, q))/w
        k = avg.argmax()
        s += f", worst sliding {w*1e6:.0f} us sum {avg[k]*1e6:.2f} uA from {starts[k]*1e3:.3f} ms, peak {I.max()*1e6:.0f} uA"
    return s
M = ("reset","rxlo","rxhi","tx")
C = []
# 1: 1 ms ramps, every order, no tone (diodes, then 1 Mohm for pin voltages)
for m in M:
    for d, tag in ((True,"i"),(False,"v")):
        for nm, v5, due in (("v5up_first", up(5,0,1e-3), up(3.3,1.3e-3,1e-3)), ("due_first", up(5,1.3e-3,1e-3), up(3.3,0,1e-3)),
                            ("v5down_first", dn(5,.2e-3,1e-3), dn(3.3,1.5e-3,1e-3)), ("due_down_first", dn(5,1.5e-3,1e-3), dn(3.3,.2e-3,1e-3))):
            C.append((f"{tag}_{m}_{nm}", dict(v5=v5, due=due, mode=m, diodes=d, tstop=2.8e-3)))
# 2: routine form: 13.56 MHz +10 dBm, 50 us ramps 100 us apart
R = dict(rf=2.0, step=5e-9)
for m in M:
    C.append((f"rf_{m}_v5_first", dict(v5=up(5,0,50e-6), due=up(3.3,150e-6,50e-6), mode=m, tstop=400e-6, **R)))
    C.append((f"rf_{m}_due_first", dict(v5=up(5,150e-6,50e-6), due=up(3.3,0,50e-6), mode=m, tstop=400e-6, **R)))
    if m in ("reset","rxhi"): C.append((f"rfv_{m}_due_first", dict(v5=up(5,150e-6,50e-6), due=up(3.3,0,50e-6), mode=m, tstop=400e-6, diodes=False, **R)))
# 3: Due off, V5 rising or falling in 1 ms with the tone (the review's case), three carriers
for f in (6.765e6, 13.56e6, 29.7e6):
    C.append((f"off_v5rise_{f/1e6:g}", dict(v5=up(5,0,1e-3), due="0", mode="rxhi", fc=f, rf=2.0, step=min(5e-9, 1/f/12), tstop=1.25e-3)))
C.append(("off_v5fall_13.56", dict(v5=dn(5,.1e-3,1e-3), due="0", mode="rxhi", rf=2.0, step=5e-9, tstop=1.25e-3)))
C.append(("off_v5off_13.56", dict(v5="0", due="0", mode="rxhi", rf=2.0, step=3e-9, tstop=200e-6)))
# 4: V5 held part way, Due off, with the tone; switch-FET threshold at its guaranteed ends
LO = {"vth_sw": 0.5, "vth_p": 0.5, "vth_q": 1.0, "en_th": 0.3}
HI = {"vth_sw": 1.0, "vth_p": 1.3, "vth_q": 2.5, "en_th": 1.0}
for v in (0.3, 0.6, 1.0, 1.5, 2.1, 5.25):
    for tag, p in (("lo", LO), ("hi", HI)):
        C.append((f"held_{v}_{tag}", dict(v5=up(v,0,20e-6), due="0", mode="rxhi", rf=2.0, step=5e-9, tstop=200e-6, params=p)))
# fast V5 edges under an unpowered Due (coupling into the gate node)
C.append(("edge_v5up", dict(v5=up(5.25,10e-6,1e-6), due="0", mode="rxhi", step=20e-9, tstop=300e-6, params=LO)))
C.append(("edge_v5dn", dict(v5=dn(5.25,100e-6,1e-6), due="0", mode="rxhi", step=20e-9, tstop=300e-6, params=LO)))
# 5: the Due's supply held part way (reported)
for v in (0.6, 0.9, 1.5, 2.4):
    C.append((f"duehold_{v}", dict(v5="5", due=up(v,0,100e-6), mode="rxhi", tstop=600e-6, params=LO)))
for v in (1.2, 2.1):
    for m in ("reset", "rxhi", "tx"):
        C.append((f"v5hold_{v}_{m}", dict(v5=up(v,0,100e-6), due=up(3.3,0,100e-6), mode=m, tstop=600e-6, params=LO)))
# 7: PWR_EN taken low by a running Due, pins loaded 1 Mohm only and not driven (turn-off coupling)
for tag, p in (("lo", LO), ("hi", HI)):
    for rail, m in (("on", "rxhi"), ("off", "rxhi"), ("on", "tx")):
        q = dict(p, en_th=10) if rail == "off" else p
        C.append((f"d2off_{tag}_rail{rail}_{m}", dict(v5="5", due="3.3", mode=m, en=pwl([(0,3.3),(1.0e-3,3.3),(1.00001e-3,0)]),
            loose=("A0","A1","DET","DAC0","DAC1") if m != "tx" else ("A0","A1","DET"), diodes=False, step=50e-9, tstop=1.3e-3, params=q)))
def job(c): return case(c[0], **c[1])
if __name__ == "__main__":
    with Pool(min(3, int(sys.argv[1]))) as p:
        for o in p.imap_unordered(job, [c for a in sys.argv[2:] for c in C if c[0].startswith(a)]):
            print(o, flush=True)
