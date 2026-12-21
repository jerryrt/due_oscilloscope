# PR-1 and pin stress on delivery/circuit.cir: every control, DAC and A pin, every 100 us window sliding.
# An unpowered Due drives nothing (two anti-parallel diodes per pin). Outputs of a Due above 0.5 V drive
# (pessimistic for a partly powered Due). usage: pr1g.py NPROC SET...   SET = prefix of a case name
import subprocess, sys, os, numpy as np
from multiprocessing import Pool
exec(open("sim/run.py").read())
OUT = ["PWR_EN","RXEN","TXEN","GAINL","SCLN","SDAN","PWR_OFF","DAC0","DAC1"]; IN = ["A0","A1","DET","SDAIN"]
def pwl(a): return "PWL(" + " ".join(f"{t:.9g} {v}" for t, v in a) + ")"
def up(v, d, r): return pwl([(0,0),(d+1e-9,0),(d+r,v)])
def dn(v, d, r): return pwl([(0,0),(50e-6,v),(d,v),(d+r,0)])     # up first: no operating point at power
def case(name, v5, due, mode, rf=0, fc=13.56e6, tstop=4e-3, step=1e-6, diodes=True, params={}):
    lv = {"PWR_EN":1,"PWR_OFF":0,"RXEN":1 if mode.startswith("rx") else 0,"TXEN":1 if mode=="tx" else 0,
          "GAINL":1 if mode=="rxlo" else 0,"SCLN":0,"SDAN":0}
    lv["DAC0"] = lv["DAC1"] = (2.55 if mode=="tx" else 1.65)/3.3
    n = f"* {name}\n.param jumper=0 lo_per={1/fc}\n.include ../delivery/circuit.cir\n"
    n += "".join(f".param {k}={v}\n" for k, v in params.items())
    n += f"X1 {PORTS} sdr\nV5 V5 0 {v5}\nVdue due 0 {due}\nVclk0 clk0 0 0\nVclk1 clk1 0 0\nVclkt clktone 0 0\n"
    sense = []
    for p in OUT + IN:
        driven = mode == "reset" or p in OUT
        if driven:
            level, r = (1, 1e5) if mode == "reset" else (lv[p], 50)
            n += f"Bs{p} s{p} 0 V=V(due)*{level:.4f}\nBr{p} s{p} {p} I=V(s{p},{p})*(V(due)>0.5 ? {1/r:.6g} : 1e-12)\n"
        if diodes:
            n += f"Vu{p} {p} u{p} 0\nDu{p} u{p} due DUE\nVl{p} l{p} {p} 0\nDl{p} 0 l{p} DUE\n"
            sense += [f"i(vu{p.lower()})", f"i(vl{p.lower()})"]
        else: n += f"Rl{p} {p} 0 1meg\n"
    n += ".model DUE D(IS=1e-14)\n"
    n += f"Vrf s 0 SIN(0 {rf} {fc+10e3})\nRrf s RF_RX 50\n" if rf else "Rrf RF_RX 0 50\n"
    save = ["v(a0)","v(a1)","v(dac0)","v(dac1)","v(det)","v(filt)","v(x1.sel)","v(x1.vr)","@d.x1.dfm[id]"] + sense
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
    a = c[:4]; filt = c[5]; sel = c[6]; dfm = c[8]
    s = (f"{name}: A0/A1/DAC {a.min():.3f}..{a.max():.3f} V, A2 {c[4].min():.3f}..{c[4].max():.3f}, "
         f"FILT {filt.min():.3f}..{filt.max():.3f} V, FILT clamp {np.abs(dfm).max()*1e3:.2f} mA pk, SEL max {sel.max():.2f} V, rail max {c[7].max():.2f} V")
    if diodes:
        I = np.abs(c[9:]).sum(0)
        q = np.concatenate(([0], np.cumsum(0.5*(I[1:]+I[:-1])*np.diff(t))))
        w = min(100e-6, t[-1])
        starts = np.concatenate((t, t - w)); starts = starts[(starts >= 0) & (starts <= t[-1]-w)]
        avg = (np.interp(starts+w, t, q) - np.interp(starts, t, q))/w
        k = avg.argmax()
        s += f", worst sliding {w*1e6:.0f} us sum {avg[k]*1e6:.1f} uA from {starts[k]*1e3:.3f} ms, peak {I.max()*1e6:.0f} uA"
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
# 4: V5 held part way, Due off, with the tone; all guaranteed-threshold corners of the rail logic
for v in (1.2, 1.6, 2.1, 2.7, 5.25):
    for et, vq in ((0.3, 2.5), (1.0, 1.0)):
        C.append((f"held_{v}_en{et}_q{vq}", dict(v5=up(v,0,20e-6), due="0", mode="rxhi", rf=2.0, step=5e-9, tstop=200e-6,
                                                 params={"en_th": et, "vth_q": vq})))
# 5: the Due's supply held part way (not an unpowered Due; reported)
for v in (0.6, 0.9, 1.05, 1.5, 2.4):
    C.append((f"duehold_{v}", dict(v5="5", due=up(v,0,100e-6), mode="rxhi", tstop=600e-6)))
# 6: shortened forms of cases that hit the time cap, and V5 held part way under a powered Due
C.append(("short_off_v5rise_29.7", dict(v5=up(5,0,250e-6), due="0", mode="rxhi", fc=29.7e6, rf=2.0, step=2.8e-9, tstop=450e-6)))
for v in (1.2, 2.1):
    for m in ("reset", "rxhi", "tx"):
        C.append((f"v5hold_{v}_{m}", dict(v5=up(v,0,100e-6), due=up(3.3,0,100e-6), mode=m, tstop=600e-6, params={"en_th": 0.3, "vth_q": 1.0})))
def job(c): return case(c[0], **c[1])
if __name__ == "__main__":
    with Pool(min(3, int(sys.argv[1]))) as p:
        for o in p.imap_unordered(job, [c for a in sys.argv[2:] for c in C if c[0].startswith(a)]):
            print(o, flush=True)
