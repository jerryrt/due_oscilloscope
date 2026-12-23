"""One function per limit: f(design, case) -> {figure: (margin, value)}; margin >= 0 meets the limit."""
import re
import harness as H
from harness import *
OFFS = [s*f for f in (10e3, 30e3, 100e3) for s in (1, -1)]
def G(g): return 10**(GAINS[g]/20)
RUN_GAINS = list(GAINS)
ONLY, OFFS_TX = ["TX-1"], []
FAR = (400e3, 500e3, 1e6, 2e6, 5e6)
MODES = ("reset", "idle", "rx")
PR_STEPS = (0, 10e3)
PR_PORTS = 2
LINK_CLOCKS = (0, 60, -60)
def small(g): return FS/10/G(g)
def atleast(v, lim): return (v-lim+1e-6*abs(lim), v)
def atmost(v, lim): return (lim-v+1e-6*abs(lim), v)
def both(out, key, e, lim):
    """the two bounds of a two-sided limit stay separate figures."""
    out[key+" upper"] = (lim-e, e); out[key+" lower"] = (lim+e, e)
SWEEP = [float(f) for f in range(10000, 100001, 5000)]
SCREEN = [False]            # screening uses 10, 30 and 100 kHz only
def offs(extra=()):
    return [10e3, 30e3, 100e3] if SCREEN[0] else sorted(set(SWEEP)|set(extra))
def halfway(fs, worst):
    i = fs.index(worst); return [(fs[i]+fs[j])/2 for j in (i-1, i+1) if 0 <= j < len(fs)]

def rx3(d, c):
    """one run holds the three offsets of one sign (each 20 dB below full scale at nominal gain)."""
    out = {}; s = polarity(d, "rx"); fs = sorted({abs(x) for x in OFFS})
    for g in RUN_GAINS:
        cal = Case(c.fc, dict(c.cal), 25, c.h, v5=c.v5); amp = small(g)
        ref = rx_multi(d, cal, g, fs, amp)
        runs = {sg: rx_multi(d, c, g, [sg*f for f in fs], amp) for sg in (1, -1)}
        for f in fs:
            pi, pq = ref[f]
            if max(abs(pi), abs(pq))/amp < .05*G(g): out[f"{g} {f:g}"] = (-40.0, 0.0); continue
            k = -1j*s*pi/pq
            for sg in (1, -1):
                i, q = runs[sg][sg*f]; t = sg*s
                out[f"{g} {sg*f:g}"] = atleast(db(abs(i+1j*t*k*q)/max(abs(i-1j*t*k*q), 1e-12)), 40)
    return out

def rx5(d, c):
    out = {}
    for g in GAINS:
        for off in (10e3, -10e3):
            p = rx_tone(d, c, g, off, small(g), check_clip=False)
            for n, x in zip("IQ", p): both(out, f"gain {g} {off:g} {n}", db(x/small(g))-GAINS[g], 3)
        for off in (100e3, -100e3):
            ps = rx_tone(d, c, g, off, small(g), check_clip=False)
            f = d.lo("rx", c.fc, g)+off
            for n, p0 in zip(("A1", "A0"), ps):
                amp = FS/max(abs(p0)/small(g), 1e-6)
                t, v = sim(d, "rx", c.fc, g, SUP+load(d, "RF_TX")+rf(amp, f), [n], c.over, c.T, tran=(SETTLE+2*WIN, c.h/(14*f)), start=SETTLE)
                k = t_win() + 2.5e-9*np.arange(80000); x = np.interp(k, t, v[n]); p = phasor(k, x, 100e3)
                res = x-x.mean()-np.real(p*np.exp(2j*np.pi*100e3*k))
                both(out, f"compression {g} {off:g} {n}", db(p/FS), 1)
                out[f"residue {g} {off:g} {n}"] = atleast(db(abs(p)/np.sqrt(2)/max(np.std(res), 1e-12)), 30)
    return out

def rx6(d, c):
    out = {}
    for g in RUN_GAINS:
        lo = d.lo("rx", c.fc, g); level = {}
        for sg in (1, -1):
            p = rx_tone(d, c, g, sg*10e3, small(g), check_clip=False)
            level[sg] = max(abs(x) for x in p)/small(g)
            if level[sg] < 1: raise NotRun("no 10 kHz response, so no level to apply")
        def wave(stim):
            t, v = sim(d, "rx", c.fc, g, SUP+load(d, "RF_TX")+stim, ["A1", "A0"], c.over, c.T,
                       tran=(SETTLE+2*WIN, c.h/(14*(c.fc+5e6))), start=SETTLE)
            k = np.linspace(t_win(), t_win()+WIN, 100001)
            return {n: np.interp(k, t, v[n]) for n in v}
        z = wave(rf(0, lo))
        for off in [s*f for f in FAR for s in (1, -1)]:
            w = wave(rf(FS/level[1 if off > 0 else -1], lo+off))
            out[f"{g} {off:g}"] = atmost(db(max(np.abs(w[n]-z[n]).max() for n in w)/FS), -40)
    return out

def rx7(d, c):
    out = {}
    T0 = 10e-3; fc = c.fc
    for g, sg in [(g, sg) for g in RUN_GAINS for sg in (1, -1)]:
        lo = d.lo("rx", fc, g)
        amp = FS/10/(max(abs(x) for x in rx_tone(d, c, g, sg*30e3, small(g)))/small(g) or 1e-9)
        def run(big):
            st = (sup(c)+load(d, "RF_TX")+f"Brf src 0 V = time < {T0} ? {2*big}*sin({2*np.pi*(lo+sg*20e3)}*time) : "
                  f"{2*amp}*sin({2*np.pi*(lo+sg*30e3)}*time)\nRsrc src RF_RX 50\n")
            t, v = sim(d, "rx", fc, g, st, ["A1", "A0"], c.over, c.T, tran=(T0+2.07e-3, c.h/(8*fc)), start=T0+0.99e-3)
            levels = {}
            for n in v:
                lv = []
                for j in range(15):
                    k = T0+1e-3+j*66.7e-6+np.linspace(0, 66.7e-6, 1334); x = np.interp(k, t, v[n])
                    if x.min() < .05 or x.max() > 2.75: raise NotRun("A0 or A1 clips in a measuring window")
                    lv.append(abs(phasor(k, x, 30e3)))
                levels[n] = np.array(lv)
            return levels
        a, b = pmap(run, [10**(-10/20), 0.0])
        for n in a:
            if b[n].min() < 1e-3: raise NotRun("no settled recovery tone")
            es = [db(x/y) for x, y in zip(a[n], b[n])]
            out[f"{g} {sg:+d} {n} upper"] = (1-max(es), max(es)); out[f"{g} {sg:+d} {n} lower"] = (1+min(es), min(es))
    return out

def rx8(d, c):
    """by transient; LOW at 6.765, HIGH at 29.7, at 13.56 the stated filter."""
    j = {6.765e6: "LOW", 29.7e6: "HIGH", 13.56e6: d.meta["filter_13p56"]}[c.fc]
    def amp(f):
        src = sup(c)+load(d, "RF_TX")+f"Rsrc src RF_RX 50\nVrf src 0 SIN(0 2 {f})\n"
        t, v = sim(d, "rx", c.fc, "low", src, ["FILT"], c.over, c.T, tran=(SETTLE+1e-3, c.h/(14*max(f, c.fc))), start=SETTLE, jumper=j)
        k = SETTLE+W[0]*5e-4+np.arange(0, 5e-4, c.h/(14*max(f, c.fc))); return abs(phasor(k, np.interp(k, t, v["FILT"]), f))
    fs = [0.53e6, 0.75e6, 1.0e6, 1.35e6, 1.705e6]
    a = dict(zip(fs, pmap(amp, fs))); extra = halfway(fs, max(fs, key=a.get))
    a.update(zip(extra, pmap(amp, extra))); ref = amp(c.fc)
    return {j: atleast(db(ref/max(a.values())), 30)}

def rx10(d, c):
    """one run holds every offset of one sign; the halfway points are single tones."""
    out = {}
    for g in RUN_GAINS:
        for sg in (1, -1):
            fs = offs(); amp = small(g)/(1 if len(fs) <= 3 else 4)
            r = {abs(o): p for o, p in rx_multi(d, c, g, [sg*f for f in fs], amp).items()}
            ref = {f: [abs(x)/amp for x in p] for f, p in r.items()}
            dev = lambda f: max(abs(db(ref[f][i]/max(ref[10e3][i], 1e-12))) for i in (0, 1))
            if not SCREEN[0]:
                for f in halfway(fs, max(fs, key=dev)): ref[f] = [abs(x)/small(g) for x in rx_tone(d, c, g, sg*f, small(g))]
            for f in ref:
                if f == 10e3: continue
                for i, n in enumerate("IQ"): both(out, f"{g} {sg*f:g} {n}", db(ref[f][i]/max(ref[10e3][i], 1e-12)), 3)
    return out

def txchain(d, c):
    """TX-1,2,3,5,6,7 from one set of runs; figure names start with the ID."""
    out = {}; only = ONLY[0]; H.ONLY_WIDE[0] = only == "TX-3"
    def one(off):
        corr = calibrate(d, c.fc, off, c.cal, c.h)
        X = tx(d, c, off, corr); lo = X.lo; sig = max(abs(X.at(lo+off)), 1e-12); f_ = abs(off)
        p = float(dbm(sig))
        if only in ("TX-1", "TX-6"):
            both(out, f"TX-1|{off:g}", p, 2)
        if only == "TX-6":
            R = tx(d, c, off); R10 = tx(d, c, np.sign(off)*10e3)
            both(out, f"TX-6|before {off:g}", db(abs(R.at(R.lo+off))/max(abs(R10.at(R10.lo+np.sign(off)*10e3)), 1e-12)), 3)
        if only == "TX-7":
            for g, Y in (("low", X), ("high", tx(d, c, off, corr, gain="high"))):
                out[f"TX-7|{g} {off:g}"] = atmost(db(abs(Y.at(Y.lo-off))/max(abs(Y.at(Y.lo+off)), 1e-12)), -40)
        if only == "TX-2": out[f"TX-2|{off:g}"] = atmost(db(abs(X.at(lo))/sig), -40)
        if only == "TX-5":
            img = [lo+s*(k*5e5+t*f_) for s in (1, -1) for k in (1, 2, 3, 4) for t in (1, -1) if k*5e5+t*f_ <= 2e6]
            out[f"TX-5|{off:g}"] = atmost(db(max(abs(X.at(x)) for x in img)/sig), -40)
        if only == "TX-3":
            f, m = X.search(); h = np.zeros(len(f), bool)
            for k in range(2, int(200e6//lo)+1): h |= (np.abs(f-k*lo) <= 2e6) & (f <= 200e6)
            out[f"TX-3|{off:g}"] = atmost(db(m[h].max()/sig), -40)
    if only in ("TX-1", "TX-6", "TX-7"):
        fs = offs((1e3, 2e3, 5e3) if only == "TX-6" else ())
    else: fs = [30e3] if only == "TX-2" else [10e3, 30e3, 100e3]
    if OFFS_TX: fs = list(OFFS_TX)
    for f in fs:
        for s in (1, -1): one(s*f)
    if only in ("TX-6", "TX-7") and not SCREEN[0] and not OFFS_TX:
        w = abs(float(min(out, key=lambda k: out[k][0]).split()[-1].split("|")[-1]))
        if w in fs:
            for f in halfway(fs, w):
                for s in (1, -1): one(s*f)
    return out

def tx4(d, c):
    out = {}
    for mode, g in (("rx", "low"), ("rx", "high"), ("tx", "low"), ("tx", "high")):
        for pin in ("DAC0", "DAC1"):
            other = "DAC1" if pin == "DAC0" else "DAC0"
            f, v = sim(d, mode, c.fc, g, sup(c)+"Rl_RF_TX RF_TX 0 50\n"+load(d, "RF_RX")+f"Vb b 0 1.65\nLb b {pin} 1k\nIz 0 {pin} AC 1\nVo {other} 0 1.65\n",
                       [pin], c.over, c.T, ac="dec 20 1k 250k")
            if abs(f[-1]-250e3) > 30e3: raise NotRun("the AC sweep is incomplete")
            Y = 1/v[pin] - 1/(2j*np.pi*f*1e3)
            if Y.real.min() < -1e-9: raise NotRun("negative DAC pin conductance: the limit does not define it")
            out[f"{mode} {g} {pin} kohm"] = atleast(float((1/np.maximum(Y.real, 1e-12)).min()/1e3), 5)
            out[f"{mode} {g} {pin} pF"] = atmost(float((Y.imag/(2*np.pi*f)).max()*1e12), 50)
    return out

def tx8(d, c):
    out = {}
    ports = ["RF_TX", "RF_RX"][:d.meta["antenna_ports"]]
    for mode, g in [(m, g) for m in MODES for g in (RUN_GAINS if m == "rx" else ["low"])]:
        st = sup(c) + "".join(f"Rl_{p} {p} 0 50\n" for p in ports) + dacs(d, c, mode)
        step = c.h*min(2e-9, 1/(16*c.fc))
        t, v = sim(d, mode, c.fc, g, st, ports, c.over, c.T, tran=(SETTLE+1e-3, step), start=SETTLE)
        for p in ports:
            X = spectrum(t, v[p], SETTLE+W[0]*5e-4, 5e-4, step); f = np.arange(len(X))/5e-4; m = (f >= 10e3) & (f <= 200e6)
            out[f"{mode} {g} {p}"] = atmost(float(10*np.log10(np.sum(np.abs(X[m])**2)/2/50/1e-3+1e-30)), -40)
    return out

def dacs(d, c, mode):
    if mode == "reset": return "Vq q 0 3.3\nRq0 q DAC0 100k\nRq1 q DAC1 100k\n"
    r = re.search(r"dac_idle DAC0=(\S+) DAC1=(\S+)", d.drive("idle", c.fc))
    return f"Vd0 DAC0 0 {r[1]}\nVd1 DAC1 0 {r[2]}\n"

def pr1(d, c):
    """four power states, ramps in both orders, the Due in reset, rx at each gain and tx."""
    pins = ["A1", "A0", "DAC0", "DAC1"]; A = d.meta["tx_amplitude_v"]
    def ramp(v, first):
        a = 0 if first else 1e-3
        return f"PWL(0 0 {a+1e-9:g} 0 {a+1e-3:g} {v} {2.2e-3-a:g} {v} {3.2e-3-a:g} 0 {3.3e-3:g} 0)"
    def drive(mode, g, first):
        """the Due's sources, every DC level ramped; clocks are gated by the same ramp order."""
        t = d.drive(mode, c.fc, g); lines = []
        for ln in t.splitlines():
            r = re.match(r"(?i)(v\S+)\s+(\S+)\s+0\s+(?:dc\s+)?([\d.]+)\s*$", ln)
            lines.append(f"{r[1]} {r[2]} 0 {ramp(float(r[3]), first)}" if r and float(r[3]) else ln)
        if mode == "reset":
            lines = [re.sub(r"(?i)^(v\S+\s+\S+\s+0\s+)3\.3\s*$", lambda r: r[1]+ramp(3.3, first), x) for x in lines]
        st = ""
        if mode == "tx":
            n = int(3.3e-3/TS); w = 2*np.pi*30e3
            env = lambda x: np.clip((x-(0 if first else 1e-3))/1e-3, 0, 1)*np.clip(((3.2e-3 if first else 2.2e-3)-x)/1e-3, 0, 1)
            st += stairs("DAC0", lambda x: env(x)*(1.65+A*np.cos(w*x)), 0, 3.3e-3)+stairs("DAC1", lambda x: env(x)*(1.65+A*np.sin(w*x)), 1e-6, 3.3e-3)
        elif mode == "reset": st += f"Vq q 0 {ramp(3.3, first)}\nRq0 q DAC0 100k\nRq1 q DAC1 100k\n"
        else: st += f"Vd0 DAC0 0 {ramp(1.65, first)}\nVd1 DAC1 0 {ramp(1.65, first)}\n"
        return "\n".join(lines), st
    jobs = []
    for port in ["RF_RX", "RF_TX"][:min(d.meta["antenna_ports"], PR_PORTS)]:
        for f in [c.fc+x for x in PR_STEPS]:
            base = f"Vrf src 0 SIN(0 2 {f})\nRsrc src {port} 50\n" + load(d, "RF_TX" if port == "RF_RX" else "RF_RX")
            for v5 in (True, False):
                for mode, g in (("reset", "low"), ("rx", "low"), ("rx", "high"), ("tx", "low")):
                    for first in ((True, False) if v5 else (False,)):   # first: V5 leads
                        drv, st = drive(mode, g, not first)
                        jobs.append((f"v5={int(v5)} due=1 {mode} {g} {port} {f:g} v5first={int(first)}", False, mode, g, f,
                                     base+f"Vv5 V5 0 {ramp(c.v5, first) if v5 else 0}\n"+st+"".join(f"Rm_{p} {p} 0 1meg\n" for p in pins), drv))
                params = "\n".join(x for x in d.drive("rx", c.fc, "low").splitlines() if x.startswith(".param"))
                nodes = pins+d.controls
                for diodes in (False, True):
                    st = base+f"Vv5 V5 0 {ramp(c.v5, True) if v5 else 0}\n"+"".join(f"Rm_{p} {p} 0 1meg\n" for p in nodes)
                    if diodes:
                        st += ".model D D(IS=1e-14)\n"+"".join(f"Vs_{p} {p} x_{p} 0\nDg_{p} 0 x_{p} D\nDp_{p} x_{p} 0 D\n" for p in nodes)
                        st += "Bcur cur 0 V = "+"+".join(f"abs(i(Vs_{p}))" for p in nodes)+"\n"
                    jobs.append((f"v5={int(v5)} due=0 {port} {f:g}", diodes, "rx", "low", f, st, params))
    def run(j):
        key, diodes, mode, g, f, st, drv = j
        end = 3.3e-3 if ("due=1" in key or "v5=1" in key) else 0.3e-3
        t, v = sim(d, mode, c.fc, g, st, ["cur"] if diodes else pins, c.over, c.T, tran=(end, c.h/(10*f)), drv=drv)
        if diodes:   # every 100 us average
            q = np.r_[0, np.cumsum((v["cur"][1:]+v["cur"][:-1])/2*np.diff(t))]
            a = np.arange(0, t[-1]-1e-4+1e-9, 2e-6); av = (np.interp(a+1e-4, t, q)-np.interp(a, t, q))/1e-4
            return "uA "+key, atmost(float(av.max()*1e6), 100)
        lo_, hi = min(v[p].min() for p in pins), max(v[p].max() for p in pins)
        return "volts "+key, (float(min(3.45-hi, lo_+0.2)), float(hi if 3.45-hi < lo_+0.2 else lo_))
    return dict(pmap(run, jobs))

def v5(d, c):
    out = {}
    for mode, g in (("reset","low"), ("idle","low"), ("rx","low"), ("rx","high"), ("tx","low")):
        st = sup(c) + "Bi icur 0 V = -i(Vv5)\nRl_RF_TX RF_TX 0 50\n" + load(d, "RF_RX")
        if mode == "tx":
            A = d.meta["tx_amplitude_v"]; w = 2*np.pi*30e3
            st += stairs("DAC0", lambda t: 1.65+A*np.cos(w*t), 0, 100e-6) + stairs("DAC1", lambda t: 1.65+A*np.sin(w*t), 1e-6, 100e-6)
        else: st += dacs(d, c, mode)
        t, v = sim(d, mode, c.fc, g, st, ["icur"], c.over, c.T, tran=(100e-6, c.h/(14*c.fc)))
        out[f"{mode} {g} mA"] = atmost(float(np.trapezoid(v["icur"], t)/(t[-1]-t[0])*1e3), 100)
    return out

def noise_port(d, c, g, given=None):
    """RX-4 as the interface fixes it: the four band figures in dBm, worst of them."""
    def deck(src):
        return "\n".join([d.text("noise.cir", c.over), d.drive("rx", c.fc, g).replace("* lo_hz", "*lo"),
            f".param carrier={c.fc}", "X1 RF_RX A1 A0 V5 0 " + " ".join(d.controls) + " sdr_noise" + d.formal("noise.cir", d.drive("rx", c.fc, g)), sup(c) + src, f".temp {c.T}"])
    def noise_drive(text):   # noise.cir has no clocks; keep only sources on its ports and .param
        return text
    src = "Vrf src 0 AC 2\nRsrc src RF_RX 50"
    a = spice(deck(src), ("ac lin 10 10k 100k",), "v(A1) v(A0)")
    circ = given or {s*f: [abs(x)/small(g) for x in rx_tone(d, c, g, s*f, small(g))] for f in (10e3, 30e3, 100e3) for s in (1, -1)}
    if not given:
        low = FOUND.setdefault((d, c.fc), {})
        for k, x in circ.items(): low[k] = [min(a_) for a_ in zip(x, low.get(k, x))]
    for f in (() if given else (10e3, 30e3, 100e3)):
        row = a[np.argmin(abs(a[:, 0]-f))]
        for n, gn in enumerate((np.hypot(row[1], row[2]), np.hypot(row[4], row[5]))):
            if any(abs(db(gn/max(circ[s*f][n], 1e-12))) > 1 for s in (1, -1)):
                raise NotRun(f"noise.cir gain differs from circuit.cir by over 1 dB at {f:g} Hz")
    psd = {n: spice(deck(src), (f"noise v({n}) Vrf lin 20000 500 10meg", "setplot noise1"), "onoise_spectrum") for n in ("A1", "A0")}
    bands = []
    for f1, f2 in ((10e3, 35e3), (35e3, 60e3), (60e3, 85e3), (75e3, 100e3)):
        iv = [(f1, f2)] + [(k*5e5+a_, k*5e5+b) for k in range(1, 21) for a_, b in ((-f2, -f1), (f1, f2)) if k*5e5+b <= 10e6]
        tot = 0
        for i, n in enumerate(("A1", "A0")):
            fx, y = psd[n][:, 0], psd[n][:, 1]
            p = sum(np.trapezoid(np.r_[np.interp(lo_, fx, y), y[(fx > lo_) & (fx < hi)], np.interp(hi, fx, y)]**2,
                                 np.r_[lo_, fx[(fx > lo_) & (fx < hi)], hi]) for lo_, hi in iv) + 0.38e-3**2
            ref = 30e3 if f1 < 60e3 else 100e3
            tot += p/max(min(circ[ref][i], circ[-ref][i]), 1e-9)**2
        bands.append(float(10*np.log10(tot/200)+30))
    if any(len(y) != 20000 or y[-1, 0] < 9.99e6 for y in psd.values()): raise NotRun("the noise sweep is incomplete")
    return bands
FOUND = {}   # smallest GI, GQ of steps 1 to 4, for the 200 combinations
def rx4(d, c, random=False): return {f"high gain band {i} dBm": atmost(x, -100) for i, x in enumerate(noise_port(d, c, "high", FOUND[d, c.fc] if random else None))}

def rrc(t, T=10e-6, b=0.35):
    x = t/T; x = np.where(np.abs(np.abs(4*b*x)-1) < 1e-6, x+1e-6, x); x = np.where(np.abs(x) < 1e-9, 1e-9, x)
    return (np.sin(np.pi*x*(1-b))+4*b*x*np.cos(np.pi*x*(1+b)))/(np.pi*x*(1-(4*b*x)**2))
def shape(sym, t):
    """RRC pulse train, 8 symbols long, evaluated at times t."""
    k0 = np.floor(t/10e-6).astype(int); out = np.zeros(len(t), complex)
    for j in range(-4, 5):
        k = k0+j; m = (k >= 0) & (k < len(sym)); tau = t[m]-k[m]*10e-6
        out[m] += sym[k[m]]*rrc(tau)*(np.abs(tau) <= 40e-6)
    return out

def link(sym_bits, image_tx, image_rx, dist, sigma, cfo, ppm, npre=1000):
    """bit errors of the common 16-QAM transmitter and receiver (sigma: noise relative to half full scale)."""
    lv = np.array([-3, -1, 3, 1])   # Gray: 00 01 10 11
    b = sym_bits.reshape(-1, 4); sym = (lv[2*b[:,0]+b[:,1]] + 1j*lv[2*b[:,2]+b[:,3]])/np.sqrt(10)
    pre = np.exp(2j*np.pi*np.random.default_rng(5).integers(4, size=npre)/4)*0.9
    s = np.r_[pre, sym]
    t = np.arange(int(len(s)*5+100))*TS - 100e-6
    tt = t*(1+ppm*1e-6)
    y = shape(s, tt); peak = np.abs(y).max(); y = y/peak
    y = y + image_tx*np.conj(y)
    y = y*np.exp(2j*np.pi*cfo*t); y = y + image_rx*np.conj(y); y = y/np.abs(y).max(); y = (y.real+4*dist*y.real**3) + 1j*(y.imag+4*dist*y.imag**3); y = y/np.abs(y).max()
    rng = np.random.default_rng(2); r = y + sigma*(rng.standard_normal(len(t))+1j*rng.standard_normal(len(t)))/np.sqrt(2)
    h = rrc(np.arange(-20, 21)*TS); r = np.convolve(r, h/h.sum(), "same")
    # preamble: timing and carrier by search, then a tracking widely linear equaliser
    best = (0, 0, 0)
    for tau in np.arange(0, 10e-6, 1e-6):
        x = np.interp(np.arange(npre)*10e-6+tau, t, r.real) + 1j*np.interp(np.arange(npre)*10e-6+tau, t, r.imag)
        S = np.fft.fft(x*np.conj(pre), 1 << 16); i = np.argmax(np.abs(S))
        if abs(S[i]) > best[0]: best = (abs(S[i]), tau, np.fft.fftfreq(1 << 16, 10e-6)[i])
    _, tau, fest = best
    r = r*np.exp(-2j*np.pi*fest*t)
    n = len(s); offs = np.arange(-12, 13)*TS
    at = tau + np.arange(n)[:, None]*10e-6 + offs
    X = np.interp(at, t, r.real) + 1j*np.interp(at, t, r.imag)
    U = np.c_[X, np.conj(X), np.ones(n)]
    w = np.linalg.lstsq(U[8:npre], pre[8:], rcond=1e-6)[0]
    ph = 0.0; fr = 0.0; dec = np.empty(n, complex); ideal = np.array([-3, -1, 1, 3])/np.sqrt(10)
    for k in range(npre, n):
        u = U[k]; z = (w@u)*np.exp(-1j*ph)
        a = ideal[np.argmin(abs(ideal-z.real))] + 1j*ideal[np.argmin(abs(ideal-z.imag))]; dec[k] = a
        e = np.angle(z*np.conj(a)); fr += 2e-4*e; ph += fr + 0.03*e
        w += 0.3*(a*np.exp(1j*ph) - w@u)*np.conj(u)/(np.vdot(u, u).real+1e-9)
    d_ = dec[npre:]*np.sqrt(10)
    inv = {-3: (0,0), -1: (0,1), 3: (1,0), 1: (1,1)}
    got = np.array([inv[int(round(v.real))] + inv[int(round(v.imag))] for v in d_]).ravel()
    return int((got != sym_bits).sum())

def lk1(d, c):
    """the errors of one case (margin = -size, so the procedure finds the largest of each)."""
    X = tx(d, c, 30e3, calibrate(d, c.fc, 30e3, c.cal, c.h)); sig = abs(X.at(X.lo+30e3))
    out = {"tx image": abs(X.at(X.lo-30e3))/sig,
           "tx dist": max(abs(X.at(X.lo+3*30e3)), abs(X.at(X.lo-3*30e3)))/sig,
           "tx gain err": abs(db(sig/abs(tx(d, Case(c.fc, dict(c.cal), 25, c.h), 30e3, calibrate(d, c.fc, 30e3, c.cal, c.h)).at(X.lo+30e3))))}
    for g in RUN_GAINS:
        gain = max(abs(x) for x in rx_tone(d, c, g, 30e3, small(g)))/small(g)
        apk = FS/2/max(gain, 1e-9); i, q = rx_tone(d, c, g, 30e3, apk)
        w, u = sorted([abs(i+1j*q), abs(i-1j*q)], reverse=True)
        t, v = sim(d, "rx", c.fc, g, sup(c)+load(d, "RF_TX")+rf(apk, d.lo("rx", c.fc, g)+30e3), ["A1", "A0"], c.over, c.T,
                   tran=(SETTLE+2*WIN, c.h/(14*c.fc)), start=SETTLE)
        k = np.linspace(t_win(), t_win()+WIN, 4000)
        out[f"{g} rx gain"] = -gain   # smallest gain: most noise
        out[f"{g} rx image"] = u/max(w, 1e-12)
        out[f"{g} rx dist"] = max(abs(phasor(k, np.interp(k, t, v[n]), 90e3))/max(abs(phasor(k, np.interp(k, t, v[n]), 30e3)), 1e-9) for n in v)
        out[f"{g} noise dBm"] = max(noise_port(d, c, g))
    return {k: (-float(x), float(x)) for k, x in out.items()}

def lk1_link(fc, nom, worst, nbits=100000):
    """the two links: nominal to nominal, and worst transmitter to worst receiver."""
    bits = np.random.default_rng(1).integers(2, size=nbits); out = {}
    for g in RUN_GAINS:
        for unit, x in (("nominal", nom), ("worst", worst)):
            apk = FS/2/max(-x[f"{g} rx gain"], 1e-9)
            pn = 10**((x[f"{g} noise dBm"]+13-30)/10)
            sigma = float(np.sqrt(pn*100)/apk)*10**((x["tx gain err"] if unit == "worst" else 0)/20)
            for ppm in LINK_CLOCKS:
                e = link(bits, x["tx image"], x[f"{g} rx image"], x["tx dist"]+x[f"{g} rx dist"], sigma, ppm*1e-6*fc, ppm)
                out[f"{g} {unit} {ppm:+d}ppm"] = (0.5-e, float(e))
    return out

def rx9(d, c):
    worst = 0.0; step = 0.0
    for j, lo_, hi in (("LOW", 6765000, 14350000), ("HIGH", 13553000, 29700000)):
        for f in [lo_, hi-2000]+[int(x) for x in np.random.default_rng(3).integers(lo_, hi-2000, 20)]:
            prev = None
            for a in (f+k*500 for k in range(5)):
                m = re.search(r"\* lo_hz (\S+)", d.drive("rx", float(a), "low", j))
                if not m or not np.isfinite(float(m[1])): raise NotRun("drive.py gives no finite lo_hz")
                got = float(m[1]); worst = max(worst, abs(got-a))
                if prev is not None: step = max(step, abs(got-prev))
                prev = got
    return {"LO error Hz": atmost(worst, 500), "LO step Hz": atmost(step, 1000)}

def ck1(d, c):
    rows = d.table("clocks.csv"); nets = {r["net"] for r in rows}
    out = {f"{r['net']} {r['ref']} Hz": (min(float(r["freq_hz"])-float(r["rated_min_hz"]), float(r["rated_max_hz"])-float(r["freq_hz"])), float(r["freq_hz"])) for r in rows}
    missing = [r["net"] for r in d.table("header.csv") if r["net"] not in nets and r["direction"].strip().lower() not in ("in", "input")]
    if missing: out["driven controls missing from clocks.csv: "+" ".join(missing)] = (-1.0, float(len(missing)))
    return out

def co1(d, c):
    table = d.table("cost.csv"); rows = {r["item"]: r for r in table}
    if len(table) != len(rows) or len(rows) != 6: raise NotRun("cost.csv must have each of the six items once")
    if any(not float(r[f"usd_board_{n}"]) >= 0 for r in table for n in (5, 20)): raise NotRun("cost.csv has a negative or missing charge")
    out = {"USD a board at 5": atmost(sum(float(r["usd_board_5"]) for r in table), 20)}
    for n in (5, 20):
        parts = sum(float(r[f"price{n}"] or 0) for r in d.parts)
        if abs(float(rows["parts"][f"usd_board_{n}"])-parts) > 0.01*parts+1e-9: raise NotRun(f"cost.csv parts at {n} does not match parts.csv")
    return out

def rx1(d, c):
    out = {}
    for g in RUN_GAINS:
        out[f"{g} LO error Hz"] = atmost(abs(d.lo("rx", c.fc, g)-c.fc), 500)
        for off in (10e3, -10e3):
            for n, x in zip("IQ", rx_tone(d, c, g, off, small(g), check_clip=False)): both(out, f"gain {g} {off:g} {n}", db(x/small(g))-GAINS[g], 3)
    return out
