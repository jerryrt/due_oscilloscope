# PR-1 and SY-16, step 13: every FET threshold on its own. usage (from design-a): pr1s.py NPROC SET OUT
import sys, re, itertools, random
from multiprocessing import Pool
exec(open("sim/pr1k.py").read().split('R = dict(rf=2.0')[0])
t = open("delivery/circuit.cir").read()
def sub(a, b):
    global t; assert a in t, a; t = t.replace(a, b)
a, b = t.index(".subckt nsw"), t.index("* AO3401A")
nsw = t[a:b]; extra = ""
for ref, k in (("Xqsi oi swg A1", "si"), ("Xqsq oq swg A0", "sq"), ("Xqdet od swg DET", "dt"), ("Xqdrv pg PWR_EN 0", "dr")):
    sub(ref + " nsw", ref + " nsw" + k)
    extra += nsw.replace(".subckt nsw", ".subckt nsw" + k).replace(".ends nsw", ".ends nsw" + k).replace("mnsw", "mnsw" + k).replace("{vth_sw}", "{vth_" + k + "}").replace(".model dsw D(IS=1n N=1.5 RS=0.5 CJO=4p)\n", "")
sub("* AO3401A", extra + "* AO3401A")
a, b = t.index(".subckt nfet"), t.index("* DMG1012T")
nf = t[a:b]; extra = ""
for ref, k in (("Xq1 nx PWR_EN 0", "q1"), ("Xq2 ce nx 0", "q2"), ("Xq3 ce PWR_OFF 0", "q3"), ("XqSCLN scl_s SCLN 0", "qs"), ("XqSDAN sda_s SDAN 0", "qd")):
    sub(ref + " nfet", ref + " nfet" + k)
    extra += nf.replace(".subckt nfet", ".subckt nfet" + k).replace(".ends nfet", ".ends nfet" + k).replace("mfet", "mfet" + k).replace("{vth_q}", "{vth_" + k + "}").replace(".model dbody D(IS=1n N=1.5 RS=0.5 CJO=10p)\n", "")
sub("* DMG1012T", extra + "* DMG1012T")
for k in ("si", "sq", "dt", "dr", "q1", "q2", "q3", "qs", "qd"): sub(".param vth_sw=", f".param vth_{k}={0.75}\n.param vth_sw=")
open("sim/_s13.cir", "w").write(t)
ENDS = dict(vth_si=(0.5,1.0), vth_sq=(0.5,1.0), vth_dt=(0.5,1.0), vth_dr=(0.5,1.0), vth_p=(0.5,1.3), vth_q1=(0.5,1.0), vth_q2=(0.5,1.0), vth_q3=(0.5,1.0), vth_qs=(0.5,1.0), vth_qd=(0.5,1.0), en_th=(0.3,1.0))
def corner(i):
    """every FET has its own threshold (step 27: the two I2C gates Q7 and Q8 were one parameter before). 0 all low, 1 all high, 2/3 pass low with driver and PMOS high and the reverse, then random ends"""
    if i < 2: return {k: v[i] for k, v in ENDS.items()}
    if i < 4: return {k: v[(i == 2) == (k[-2:] not in ("si","sq","dt"))] for k, v in ENDS.items()}
    r = random.Random(i); return {k: r.choice(v) for k, v in ENDS.items()}
C = {}
FALL = []
for i in (0, 1, 2, 3, 4, 5, 6, 7):
    for T in (50e-6, 1e-3):
        for v5 in (4.5, 5.25):
            FALL.append((f"fall_c{i}_{T*1e6:g}us_v{int(v5*100)}", dict(corner(i), vos_skbi=-3.0, vos_skbq=-3.0), v5, T))
for tag, k in (("isbat_x10", dict(is_bat=4.5e-7)), ("isbat_d10", dict(is_bat=4.5e-9)), ("ispnp_x10", dict(is_pnp=2e-13)), ("ispnp_d10", dict(is_pnp=2e-15))):
    for i in (0, 1):
        for T in (50e-6, 1e-3):
            FALL.append((f"sens_{tag}_c{i}_{T*1e6:g}us", dict(corner(i), vos_skbi=-3.0, vos_skbq=-3.0, **k), 5.25 if i == 0 else 4.5, T))
for n, p, v5, T in FALL:
    due = pwl([(0,0),(1e-9,0),(20e-6,3.3),(100e-6,3.3),(100e-6+T,0)])
    C[n] = dict(v5=up(v5,0,20e-6), due=due, mode="rxhi", tstop=220e-6+T, step=50e-9 if T < 5e-4 else 200e-9, params=p)
for i in (0, 1, 2, 3):
    p = corner(i); v = 5.25 if i in (0, 2) else 4.5
    for m in ("reset","rxlo","rxhi","tx"):
        for d, tag in ((True,"i"),(False,"v")):
            for nm, v5, due in (("v5up_first", up(v,0,1e-3), up(3.3,1.3e-3,1e-3)), ("due_first", up(v,1.3e-3,1e-3), up(3.3,0,1e-3)),
                                ("v5down_first", dn(v,.2e-3,1e-3), dn(3.3,1.5e-3,1e-3)), ("due_down_first", dn(v,1.5e-3,1e-3), dn(3.3,.2e-3,1e-3))):
                C[f"slow{tag}_c{i}_{m}_{nm}"] = dict(v5=v5, due=due, mode=m, diodes=d, tstop=2.8e-3, params=p)
def seq(a, b):   # 50 us ramps; (rise start, fall start) in us, None = stays up
    out = []
    for v, (r, f) in zip((5.25, 3.3), (a, b)):
        p = [(0,0),(1e-9,0),(r[0]*1e-6,0),((r[0]+r[1])*1e-6,v)]
        if f is not None: p += [(f*1e-6,v),((f+50)*1e-6,0)]
        out.append(pwl([(0,0),(r[0]*1e-6+1e-9,0),((r[0]+r[1])*1e-6,v)] + p[4:]))
    return out
RF = dict(v5first=(((0,50),None), ((60,50),None)), duefirst=(((60,50),None), ((0,50),None)),
          duedown=(((0,20),90), ((0,20),30)), v5down=(((0,20),30), ((0,20),90)))
for m in ("rxhi","tx","reset"):
    for d, tag in ((True,"i"),(False,"v")):
        for order, (x, y) in RF.items():
            v5, due = seq(x, y)
            p = corner(0 if order in ("v5first","duedown") else 2)
            C[f"rf{tag}_{m}_{order}"] = dict(v5=v5, due=due, mode=m, diodes=d, tstop=(150e-6 if "down" in order else 130e-6), rf=2.0, step=5e-9, params=p)
def job(n):
    global CLK, CIR
    CLK = RUNCLK if n.startswith("rf") and "reset" not in n else OFFCLK; CIR = "_s13.cir"
    return re.sub(r"FILT clamp.*?controls", "controls", case(n, **C[n]))
if __name__ == "__main__":
    names = [k for s in sys.argv[2].split(",") for k in C if k.startswith(s)]
    out = open(sys.argv[3], "w")
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, names): out.write(o + "\n"); out.flush()
