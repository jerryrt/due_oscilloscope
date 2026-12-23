"""Deck building, ngspice, and elementary measurements. Uses only the delivered files."""
import csv, functools, hashlib, json, os, re, subprocess, sys, tempfile, time
import numpy as np
CARRIERS = (6.765e6, 13.56e6, 29.7e6)
TEMPS = (15, 25, 35)
GAINS = {"low": 30.0, "high": 60.0}
FS = 1.1                      # V peak about 1.65 V (interface)
TS, SKEW = 2e-6, 0.95e-6
SIM_CAP = float(os.environ.get("SDR_SIM_CAP", 90))

class NotRun(Exception): pass
SERIAL = [False]          # set in the case workers: one ngspice run each
PPC_RX, PPC_TX = 10, 12   # points per RF cycle; the half-step check judges them
DEADLINE = [float("inf")]
def sup(c): return f"Vv5 V5 0 {c.v5}\n"

class Design:
    def __init__(self, path=None):
        self.dir = os.path.abspath(path or os.environ["SDR_DESIGN"])
        self.meta = json.load(open(self.p("design.json")))
        self.parts = self.table("parts.csv")
        self.controls = [r["net"] for r in self.table("header.csv")]
        self.over = json.loads(os.environ.get("SDR_OVERRIDE", "{}"))
        self.drive = functools.lru_cache(None)(self._drive)
    def p(self, n): return os.path.join(self.dir, n)
    def table(self, n): return list(csv.DictReader(open(self.p(n))))
    def _drive(self, mode, carrier, gain="low", jumper=None):
        hz = str(int(carrier)) if float(carrier).is_integer() else repr(float(carrier))
        if jumper is None and float(carrier) == 13.56e6: jumper = self.meta["filter_13p56"]
        c = [sys.executable, self.p("drive.py"), "--mode", mode, "--carrier", hz, "--gain", gain]
        if jumper: c += ["--jumper", jumper]
        return subprocess.run(c, check=True, capture_output=True, text=True, cwd=self.dir, timeout=30).stdout
    def lo(self, mode, carrier, gain="low"):
        m = re.search(r"(?m)^\* lo_hz (\S+)", self.drive(mode, carrier, gain))
        if not m or not np.isfinite(float(m[1])): raise NotRun("drive.py gives no finite lo_hz")
        return float(m[1])
    def formal(self, name, drv):
        """pass the drive's jumper to a subcircuit that declares its own."""
        t = re.sub(r"\n[ \t]*\+", " ", self.text(name, {}))
        m = re.search(r"(?m)^\.param\s+jumper\s*=\s*(\S+)", drv)
        return f" jumper={m[1]}" if m and re.search(r"(?im)^\.subckt\s+sdr\w*\s.*\bjumper\s*=", t) else ""
    def text(self, name, over):
        t = open(self.p(name)).read()
        for k, v in {**over, **self.over}.items():
            t = re.sub(rf"(?im)^(\.param\b.*?(?<![\w]){re.escape(k)}\s*=\s*)(\{{[^}}]*\}}|\S+)",
                       lambda m: m.group(1) + repr(float(v)), t)
        return re.sub(r'(?im)^(\.(?:include|inc|lib)\s+"?)(?!/)', lambda m: m.group(1) + self.dir + "/", t)

@functools.lru_cache(maxsize=96)   # one run serves every limit that builds the same deck
def spice(deck, control, cols):
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/c.cir", "w").write("\n".join(["* acceptance", deck, ".control", "set numdgt=16", *control,
                                                  f"wrdata {d}/o.txt {cols}", "quit", ".endc", ".end", ""]))
        left = min(SIM_CAP, DEADLINE[0]-time.time())
        if left <= 0: raise NotRun("over the time budget")
        try: r = subprocess.run(["ngspice", "-b", f"{d}/c.cir"], capture_output=True, text=True, cwd=d, timeout=left)
        except subprocess.TimeoutExpired: raise NotRun(f"a simulation ran over {SIM_CAP:g} s")
        if not os.path.exists(f"{d}/o.txt"): raise NotRun("ngspice failed: " + (r.stdout + r.stderr)[-300:])
        if re.search(r"(?im)^(error|fatal)|aborted", r.stdout + r.stderr): raise NotRun("ngspice reported an error: " + (r.stdout + r.stderr)[-200:])
        return np.loadtxt(f"{d}/o.txt", ndmin=2)

def sim(d, mode, carrier, gain, stim, nodes, over, temp, tran=None, ac=None, start=0, jumper=None, drv=None):
    drv = drv if drv is not None else d.drive(mode, carrier, gain, jumper)
    deck = "\n".join([d.text("circuit.cir", over), drv,
        "X1 RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 0 " + " ".join(d.controls) + " sdr" + d.formal("circuit.cir", drv), stim, f".temp {temp}"])
    vec = " ".join(f"v({n})" for n in nodes)
    if ac:
        a = spice(deck, (f"ac {ac}",), vec)
        return a[:, 0], {n: a[:, 3*i+1] + 1j*a[:, 3*i+2] for i, n in enumerate(nodes)}
    a = spice(deck + "\n.save " + vec, (f"tran {tran[1]:.5g} {tran[0]:.8g} {start:.8g} {tran[1]:.5g}",), vec)
    if a[-1, 0] < 0.999*tran[0]: raise NotRun("the simulation stopped early")
    return a[:, 0], {n: a[:, 2*i+1] for i, n in enumerate(nodes)}

def pmap(f, xs):
    if SERIAL[0]: return list(map(f, xs))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(5) as e: return list(e.map(f, xs))
def phasor(t, v, f):
    M = np.c_[np.ones_like(t), np.cos(2*np.pi*f*t), np.sin(2*np.pi*f*t)]
    c = np.linalg.lstsq(M, v, rcond=None)[0]
    return c[1] - 1j*c[2]
def load(d, port): return f"Rl_{port} {port} 0 50\n" if d.meta["antenna_ports"] == 2 else ""
SUP = "Vv5 V5 0 5\n"
def rf(amp, f): return f"Vrf src 0 SIN(0 {2*amp:.9g} {f:.9g})\nRsrc src RF_RX 50\n"
def db(x): return float(20*np.log10(max(abs(x), 1e-12)))
def dbm(vpk): return 10*np.log10(max(abs(vpk), 1e-12)**2/100/1e-3)

SETTLE, WIN = 1e-3, 200e-6     # interface, Settling: two successive windows
W = [0]                        # which of the two is being judged
def t_win(): return SETTLE + W[0]*WIN
def polarity(d, kind):
    """I/Q sense, found once per design from a nominal run."""
    if (d, kind) not in POL:
        c = Case(CARRIERS[0], {}, 25)
        if kind == "rx":
            i, q = rx_tone(d, c, "low", 30e3, FS/10/10**1.5); POL[d, kind] = 1 if abs(i+1j*q) > abs(i-1j*q) else -1
        else:
            X = _tx(d, c.fc, (), 25, 1.0, 5.0, 30e3, (1+0j, 0.0, 0.0), "low", 1, W[0])
            POL[d, kind] = 1 if abs(X.at(X.lo+30e3)) >= abs(X.at(X.lo-30e3)) else -1
    return POL[d, kind]
POL = {}
ONLY_WIDE = [False]      # TX-3 needs 2 ns steps to see 200 MHz
def unclipped(t, v, t0, t1):
    """A0 and A1, continuous, in the measuring window."""
    for n in ("A1", "A0"):
        x = v[n][(t >= t0) & (t <= t1)]
        if x.min() < .05 or x.max() > 2.75: raise NotRun("A0 or A1 clips")
def rx_tone(d, c, gain, off, amp, check_clip=True):
    """sampled phasors at A1 and A0 (Q referred to I's instant). c = case."""
    f = d.lo("rx", c.fc, gain) + off
    t, v = sim(d, "rx", c.fc, gain, sup(c) + load(d, "RF_TX") + rf(amp, f), ["A1", "A0"], c.over, c.T,
               tran=(SETTLE+2*WIN+2e-6, c.h/(PPC_RX*f)), start=SETTLE)
    t0 = t_win(); k = t0 + TS*np.arange(int(round(WIN/TS)))
    i, q = np.interp(k, t, v["A1"]), np.interp(k+SKEW, t, v["A0"])
    if check_clip: unclipped(t, v, t0, t0+WIN)
    return phasor(k, i, abs(off)), phasor(k, q, abs(off))*np.exp(-2j*np.pi*abs(off)*SKEW)
def rx_multi(d, c, gain, offs, amp):
    """several offsets of one sign in one transient: {off: (I, Q)}. Each tone has peak open-circuit 2*amp;
    Newman phases keep the sum's peak low. Both settling windows are kept, so the run is made once."""
    lo = d.lo("rx", c.fc, gain); n = len(offs); src, prev = [], "0"
    for k, off in enumerate(offs):
        node = "src" if k == n-1 else f"mt{k}"
        src.append(f"Vrf{k} {node} {prev} SIN(0 {2*amp:.9g} {lo+off:.9g} 0 0 {180*k*k/n % 360:.6g})"); prev = node
    stim = sup(c) + load(d, "RF_TX") + "\n".join(src) + "\nRsrc src RF_RX 50\n"
    step = c.h/(PPC_RX*(lo+max(offs)))
    key = hashlib.sha256((d.text("circuit.cir", c.over)+d.drive("rx", c.fc, gain)+stim+repr((c.T, step, SETTLE, WIN))).encode()).hexdigest()
    cache = os.environ.get("SDR_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache"))
    name = cache and os.path.join(cache, "m"+key+".npy")
    if name and os.path.exists(name): both = np.load(name)
    else:
        t, v = sim(d, "rx", c.fc, gain, stim, ["A1", "A0"], c.over, c.T, tran=(SETTLE+2*WIN+2e-6, step), start=SETTLE)
        both = []
        for w in (0, 1):
            t0 = SETTLE+w*WIN; k = t0+TS*np.arange(int(round(WIN/TS)))
            clip = any(v[x][(t >= t0) & (t <= t0+WIN)].min() < .05 or v[x][(t >= t0) & (t <= t0+WIN)].max() > 2.75 for x in ("A1", "A0"))
            M = np.c_[np.ones_like(k), *[fn(2*np.pi*abs(o)*k) for o in offs for fn in (np.cos, np.sin)]]
            row = []
            for x, dt in (("A1", 0), ("A0", SKEW)):
                cf = np.linalg.lstsq(M, np.interp(k+dt, t, v[x]), rcond=None)[0]
                row.append([(cf[1+2*i]-1j*cf[2+2*i])*np.exp(-2j*np.pi*abs(o)*dt) for i, o in enumerate(offs)])
            both.append(row + [[float(clip)]*n])
        both = np.array(both)
        if name: os.makedirs(cache, exist_ok=True); np.save(name, both)
    i, q, clip = both[W[0]]
    if clip[0].real: raise NotRun("A0 or A1 clips")
    return {o: (i[k], q[k]) for k, o in enumerate(offs)}

# ---- transmit ----
def stairs(node, val, t0, end):
    n = np.arange(int((end-t0)/TS)+1); v = val(t0+TS*n)
    pts, prev = [(0.0, v[0])], v[0]
    for t, x in zip((t0+TS*n)[1:], v[1:]):
        pts += [(t, prev), (t+max(abs(x-prev)/6e6, 1e-9), x)]; prev = x
    return f"V{node} {node} 0 PWL(\n" + "".join(f"+ {t:.10g} {x:.7g}\n" for t, x in pts) + "+ )\n"
class Trace:
    """RF_TX over the window. Known lines are fitted at their true frequencies (off the FFT grid too);
    unknown ones are searched with a Blackman-Harris window, zero padded."""
    def __init__(s, t, v, lo, off):
        s.t, s.v, s.lo = t, v, lo
        f = {lo, lo+off, lo-off, lo+3*off, lo-3*off} | {lo+a+b for k in (1,2,3,4) for a in (k*5e5, -k*5e5) for b in (off, -off)}
        s.f = sorted(x for x in f if x > 0)
        M = np.empty((len(t), 2*len(s.f)))
        for i, x in enumerate(s.f):
            w = 2*np.pi*x*t; M[:, 2*i] = np.cos(w); M[:, 2*i+1] = np.sin(w)
        k = np.linalg.lstsq(M.T@M, M.T@v, rcond=None)[0]
        s.amp = {x: k[2*i]-1j*k[2*i+1] for i, x in enumerate(s.f)}
    def at(s, x): return s.amp[min(s.f, key=lambda y: abs(y-x))]
    def search(s):
        n = len(s.v); a = 2*np.pi*np.arange(n)/n
        w = .35875-.48829*np.cos(a)+.14128*np.cos(2*a)-.01168*np.cos(3*a)
        N = 1 << int(np.ceil(np.log2(4*n))); step = s.t[1]-s.t[0]
        return np.fft.rfftfreq(N, step), np.abs(np.fft.rfft(s.v*w, N))*2/w.sum()
def spectrum(t, v, t0, win, step):
    g = t0 + step*np.arange(int(round(win/step)))
    X = np.fft.rfft(np.interp(g, t, v))*2/len(g); X[0] /= 2
    return X
def line(X, f, win=WIN): return X[int(round(f*win))]
def tx(d, c, off, corr=(1+0j, 0.0, 0.0), gain="low"):
    """RF_TX with the wanted line at lo+off."""
    return _tx(d, c.fc, tuple(sorted(c.over.items())), c.T, c.h, c.v5, float(off),
               (complex(corr[0]), float(corr[1]), float(corr[2])), gain, polarity(d, "tx"), W[0], ONLY_WIDE[0])
@functools.lru_cache(maxsize=256)
def _tx(d, fc, over, T, h, v5, off, corr, gain, pol, win, wide=False):
    c = Case(fc, dict(over), T, h, v5=v5)
    g, di, dq = corr; A = d.meta["tx_amplitude_v"]; w = 2*np.pi*abs(off); s = np.sign(off)*pol
    end = SETTLE+2*WIN; t0 = SETTLE+win*WIN
    st = (stairs("DAC0", lambda t: 1.65+di+A*np.cos(w*t), 0, end) +
          stairs("DAC1", lambda t: 1.65+dq+s*A*np.real(g*-1j*np.exp(1j*w*t)), 1e-6, end))
    step = c.h*(2e-9 if wide else 1/(PPC_TX*c.fc))
    t, v = sim(d, "tx", c.fc, gain, sup(c) + st + "Rl_RF_TX RF_TX 0 50\n" + load(d, "RF_RX"), ["RF_TX"],
               c.over, c.T, tran=(end, step), start=SETTLE)
    k = t0 + step*np.arange(int(round(WIN/step)))
    return Trace(k, np.interp(k, t, v["RF_TX"]), d.lo("tx", c.fc, gain), abs(off))

@functools.lru_cache(maxsize=512)
def cal_dc(d, fc, cal, h, win):
    """one DC offset for each DAC: smallest LO line (measured at +30 kHz)."""
    c = Case(fc, dict(cal), 25, h, cal); A = d.meta["tx_amplitude_v"]
    ks = [(1+0j, 0, 0), (1+0j, .05, 0), (1+0j, 0, .05)]
    y = [X.at(X.lo) for X in pmap(lambda k: tx(d, c, 30e3, k), ks)]
    J = np.array([(y[1]-y[0])/.05, (y[2]-y[0])/.05])
    o = np.linalg.lstsq(np.array([J.real, J.imag]), -np.array([y[0].real, y[0].imag]), rcond=1e-9)[0]
    lim = max(0.0, 0.9-A)
    return float(np.clip(o[0], -lim, lim)), float(np.clip(o[1], -.45, .45))
@functools.lru_cache(maxsize=1024)
def cal_q(d, fc, f, cal, h, win):
    """gain and phase on Q for offset size f, chosen on +f; -f goes through the same real filter."""
    c = Case(fc, dict(cal), 25, h, cal); di, dq = cal_dc(d, fc, cal, h, win); A = d.meta["tx_amplitude_v"]
    def image(g): X = tx(d, c, f, (g, di, dq)); return X.at(X.lo-f)
    y0, y1, y2 = pmap(image, [1+0j, 1.1+0j, 1+.1j])
    J = np.array([(y1-y0)/.1, (y2-y0)/.1])
    k = np.linalg.lstsq(np.array([J.real, J.imag]), -np.array([y0.real, y0.imag]), rcond=1e-9)[0]
    g = 1+k[0]+1j*k[1]; m = (0.9-abs(dq))/A
    return complex(g*min(1, m/max(abs(g), 1e-12)))
def calibrate(d, fc, f, cal, h):
    di, dq = cal_dc(d, fc, cal, h, W[0]); return (cal_q(d, fc, abs(float(f)), cal, h, W[0]), di, dq)

class Case:
    def __init__(self, fc, over, T, h=1.0, cal=None, label="", v5=5.0):
        self.fc, self.over, self.T, self.h, self.label, self.v5 = fc, over, T, h, label, v5
        self.cal = cal if cal is not None else tuple(sorted(over.items()))
