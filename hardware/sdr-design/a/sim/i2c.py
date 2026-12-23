# I2C bus at the Si5351A's pins (SCL, SDA): the standard open-drain bus of step 21. D6 and D7 drive the gates of Q7 and Q8 (DMG1012T, the
# circuit's own nfet model), each line has 1.2 k to the switched rail (Si5351 Table 20: external pull-ups, 1 k or more), the bus capacitance is
# swept to 250 pF, and the device pulls SDA low for the ACK through 133 ohm (VOL 0.4 V at 3 mA, Table 9). Three bytes between a START and a STOP, then
# the bus-free gap and the next START: 0xC0 (last bit 0, first bit after START 1), 0x25 (first bit 0 straight after an ACK) and 0xA5 (first bit 1
# after an ACK), so both values follow an ACK. Against the standard-mode limits of UM10204.
# Every time is measured at the levels the standard names: 30 percent of the rail (VIL) and 70 percent (VIH), the strictest edge of each.
# Firmware timing (half periods of 10 us, 50 kbit/s): SCL falls, data changes 2 us later (also after an ACK clock), SCL rises 8 us after that;
# the master releases SDA 2 us after the eighth clock's fall for the ACK; STOP: SDA low 5 us after the ninth clock's fall, SCL rises 5 us later,
# SDA rises 10 us after that.   usage: i2c.py   (exit 1 = a limit missed)
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
text = open(os.path.abspath("delivery/circuit.cir")).read()
NF = re.search(r"\.subckt nfet.*?\.ends nfet", text, re.S)[0]
CG = float(os.environ.get("I2C_CG", 55))      # gate capacitance of Q7 and Q8 in pF (sheet: Ciss typical 60.67 pF, no maximum): a sweep control, the delivered value is 55
if CG != 55: NF = NF.replace("Cg g s 55p", f"Cg g s {CG:g}p").replace("Cgd g d 5.4p", f"Cgd g d {5.4 * CG / 55:g}p")
MODELS = "\n".join(l for l in text.splitlines() if l.startswith((".model mfet", ".model dbody")))
TMP = tempfile.mkdtemp(prefix="i2c")
def pwl(p): return "PWL(" + " ".join(f"{t:.7g} {v:.4g}" for t, v in p) + ")"
def prog(ev, slew, start=0.0):
    p = [(0, start)]
    for t, v in sorted(ev): p += [(t, p[-1][1]), (t + slew, v)]
    return p
# the master's intended events, in us (SCL = D6, SDA = D7; both inverted: a high on the Due pin pulls the line low)
def schedule():
    d6, d7, sc = [], [], {}
    t = 50.0
    d7.append((t, 1)); sc["start0"] = t                       # START: SDA falls while SCL is high
    t += 10.0
    clk = 0
    for byte in (0xC0, 0x25, 0xA5):
        for k in range(9):
            sc[f"fall{clk}"] = t; d6.append((t, 1))            # SCL falls
            if k < 8:
                bit = (byte >> (7 - k)) & 1
                dt = float(os.environ.get("I2C_DT", 2.0))       # 2 us after the fall, also straight after an ACK clock
                d7.append((t + dt, 0 if bit else 1)); sc[f"data{clk}"] = t + dt; sc[f"bit{clk}"] = bit
            else:
                d7.append((t + 2.0, 0)); sc[f"data{clk}"] = t + 2.0; sc[f"bit{clk}"] = None   # release for the ACK
            sc[f"rise{clk}"] = t + 10.0; d6.append((t + 10.0, 0))
            t += 20.0; clk += 1
    sc["fallN"] = t; d6.append((t, 1))                         # SCL falls after the last ACK clock
    d7.append((t + 5.0, 1)); sc["stop_low"] = t + 5.0          # SDA low for the STOP
    d6.append((t + 10.0, 0)); sc["stop_scl"] = t + 10.0        # SCL rises
    d7.append((t + 20.0, 0)); sc["stop_sda"] = t + 20.0        # SDA rises: STOP
    d7.append((t + 35.0, 1)); sc["start1"] = t + 35.0          # next START after 15 us
    sc["tstop"] = t + 55.0
    return d6, d7, sc
D6, D7, SC = schedule()
NCLK = 27
ACKS = (8, 17, 26)
def netlist(rail, rpu, cb, vth, slew, ack, out):
    n = f"* i2c\n.param vth_q={vth}\n{NF}\n{MODELS}\n.model swa SW(VT=0.5 VH=0 RON=133 ROFF=1G)\n"
    n += f"Vr vr 0 {rail}\n"
    for nm, ev in (("SCLN", D6), ("SDAN", D7)):
        n += f"V{nm} d{nm} 0 {pwl(prog([(a * 1e-6, 3.3 * v) for a, v in ev], slew))}\nRo{nm} d{nm} {nm} 50\nRpd{nm} {nm} 0 4700\n"
    n += f"XqSCL scl_s SCLN 0 nfet\nXqSDA sda_s SDAN 0 nfet\nRpu1 vr scl_s {rpu}\nRpu2 vr sda_s {rpu}\nCb1 scl_s 0 {cb + 4}p\nCb2 sda_s 0 {cb + 4}p\n"
    on_a, off_a = ack
    ev = []
    for c in ACKS:
        ev += [(SC[f"fall{c}"] + on_a - 0.01, 0), (SC[f"fall{c}"] + on_a, 1)]
        nxt = SC[f"fall{c + 1}"] if c < ACKS[-1] else SC["fallN"]
        ev += [(nxt + off_a, 1), (nxt + off_a + 0.01, 0)]
    ev.sort()
    n += f"Sack sda_s 0 cack 0 swa\nVack cack 0 {pwl([(0, 0)] + [(a * 1e-6, v) for a, v in ev])}\n"
    n += f".tran 5n {SC['tstop'] * 1e-6} 0 5n\n.control\nrun\nwrdata {out} v(scl_s) v(sda_s)\n.endc\n.end\n"
    return n
def cross(t, v, level, rising, after, before):
    for i in range(len(t) - 1):
        if t[i] < after or t[i] > before: continue
        a, b = v[i], v[i + 1]
        if (rising and a < level <= b) or (not rising and a > level >= b):
            return t[i] + (level - a) / (b - a) * (t[i + 1] - t[i]) if b != a else t[i]
    return None
def run(job):
    rail, rpu, cb, vth, slew, ack = job
    f = os.path.join(TMP, f"r{abs(hash(job))}.cir"); out = f[:-4] + ".dat"
    open(f, "w").write(netlist(rail, rpu, cb, vth, slew * 1e-9, ack, out))
    subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=1800)
    d = [list(map(float, l.split())) for l in open(out)]; os.remove(f); os.remove(out)
    t = [r[0] * 1e6 for r in d]; scl = [r[1] for r in d]; sda = [r[3] for r in d]
    HI, LO = 0.7 * rail, 0.3 * rail
    m = {k: [] for k in ("tr_scl", "tf_scl", "tr_sda", "tf_sda", "tlow", "thigh", "tsu_dat", "thd_dat", "tvd_dat", "thd_sta", "tsu_sto", "tbuf", "ack_v", "tvd_ack", "tsu_ack", "miss")}
    def X(v, lvl, rising, near, w=6.0): return cross(t, v, lvl, rising, near - 0.3, near + w)
    def need(name, *vals):
        if any(x is None for x in vals): m["miss"].append(name); return False
        return True
    s30 = X(sda, LO, False, SC["start0"]); c70 = X(scl, HI, False, SC["fall0"])         # START: SDA falls through 30 percent (the later, stricter point), then SCL through 70
    if need("start", s30, c70): m["thd_sta"].append(c70 - s30)
    for c in range(NCLK):
        F, R = SC[f"fall{c}"], SC[f"rise{c}"]
        f70, f30 = X(scl, HI, False, F), X(scl, LO, False, F)
        r30, r70 = X(scl, LO, True, R), X(scl, HI, True, R)
        nF = SC[f"fall{c + 1}"] if c < NCLK - 1 else SC["fallN"]
        nf70 = X(scl, HI, False, nF)
        if need(f"scl{c}", f70, f30, r30, r70, nf70):
            m["tf_scl"].append(f30 - f70); m["tr_scl"].append(r70 - r30)
            m["tlow"].append(r30 - f30); m["thigh"].append(nf70 - r70)
        bit = SC[f"bit{c}"]
        if bit is None: continue                                  # the ACK clock: the master only releases
        prev = 0 if c == 0 else (0 if SC[f"bit{c - 1}"] is None else SC[f"bit{c - 1}"])      # after the ACK clock SDA is held low by the device
        if bit == prev:                                           # no edge on SDA: it must stay low, whoever releases first
            if bit == 0 and c > 0 and SC[f"bit{c - 1}"] is None and f30 and r30:      # first bit low after an ACK: the device lets go (1 or 3 us after the fall), the master drives low at 2 us
                hi = [t[i] for i in range(len(t)) if f30 <= t[i] <= r30 and sda[i] > LO]       # the last time SDA is above 30 percent while SCL is low: it must be low (valid) 0.25 us before SCL rises
                m["tsu_dat"].append(r30 - (max(hi) if hi else f30))
                m["tvd_dat"].append((max(hi) if hi else f30) - f30)          # and it must be valid within 3.45 us of SCL falling (step 29: the post-ACK zero is a data bit too; late release read 3.1 us)
            continue
        D = SC[f"data{c}"]
        Dn = D - 1.6 if (c > 0 and SC[f"bit{c - 1}"] is None) else D      # after an ACK the device may release (and SDA start to rise) before the master drives
        if bit:   # rises: leaves the low level through 30 percent, valid at 70 percent
            leave, valid = X(sda, LO, True, Dn), X(sda, HI, True, Dn)
            if need(f"sda_r{c}", leave, valid): m["tr_sda"].append(valid - leave)
        else:
            leave, valid = X(sda, HI, False, Dn), X(sda, LO, False, Dn)
            if need(f"sda_f{c}", leave, valid): m["tf_sda"].append(valid - leave)
        if need(f"sda{c}", leave, valid, f30, r30):
            m["thd_dat"].append(leave - f30); m["tsu_dat"].append(r30 - valid); m["tvd_dat"].append(valid - f30)
    for c in ACKS:                                                # ACK: valid (SDA through 30 percent) within 3.45 us of the clock's fall, and low when SCL rises
        j = max(i for i in range(len(t)) if t[i] <= SC[f"rise{c}"] - 0.1)
        m["ack_v"].append(sda[j])
        f30c = X(scl, LO, False, SC[f"fall{c}"]); r30c = X(scl, LO, True, SC[f"rise{c}"]); a30 = X(sda, LO, False, SC[f"fall{c}"] + 0.5, 6.0)
        if a30 is None and f30c and r30c and max(sda[i] for i in range(len(t)) if f30c <= t[i] <= r30c) <= LO: a30 = f30c      # already low (the last data bit was 0) and never released: valid at once
        if need(f"ack{c}", f30c, r30c, a30): m["tvd_ack"].append(a30 - f30c); m["tsu_ack"].append(r30c - a30)
    r70 = X(scl, HI, True, SC["stop_scl"]); s30 = X(sda, LO, True, SC["stop_sda"]); s70r = X(sda, HI, True, SC["stop_sda"], 8.0)
    n70 = X(sda, HI, False, SC["start1"], 8.0)
    if need("stop", r70, s30, s70r, n70):
        m["tsu_sto"].append(s30 - r70); m["tbuf"].append(n70 - s70r)
    return job, m
CORN = [(3.234, 1212), (3.366, 1188)]
if os.environ.get("I2C_RPU"): CORN = [(r, float(os.environ["I2C_RPU"])) for r, _ in CORN]      # controls: 4700 ohm (the step-19 pull-up) must miss the rise limit at 250 pF
jobs = [(rail, rpu, cb, vth, slew, ack) for rail, rpu in CORN for cb in (50, 100, 150, 250) for vth in (0.5, 1.0) for slew in (10, 200) for ack in ((1.0, 3.0), (3.0, 1.0))]
if os.environ.get("I2C_QUICK"): jobs = jobs[:2]
with ThreadPoolExecutor(8) as ex: allres = list(ex.map(run, jobs))
LIM = {"tr_scl": (None, 1.0), "tr_sda": (None, 1.0), "tf_scl": (None, 0.3), "tf_sda": (None, 0.3), "tlow": (4.7, None), "thigh": (4.0, None),
       "tsu_dat": (0.25, None), "tsu_ack": (0.25, None), "tvd_ack": (None, 3.45), "thd_dat": (0.3, None), "tvd_dat": (None, 3.45), "thd_sta": (4.0, None), "tsu_sto": (4.0, None), "tbuf": (4.7, None)}
def report(res, label):
    print(f"{label}: {len(res)} corner runs; times in us at the pins; limits are UM10204 standard mode")
    b = []
    for r in res:
        if r[1]["miss"]: b.append(f"missing {r[1]['miss'][:3]} in {r[0]}")
    for key, (lo, hi) in LIM.items():
        v = [x for _, m in res for x in m[key]]
        if not v: b.append(f"{key}: no measurement"); continue
        ok = (lo is None or min(v) >= lo) and (hi is None or max(v) <= hi)
        print(f"  {key:8s} {min(v):7.3f} .. {max(v):7.3f}   limit {'>= %g' % lo if lo is not None else '<= %g' % hi}   {'ok' if ok else 'MISS'}")
        if not ok: b.append(key)
    ack = [x for _, m in res for x in m["ack_v"]]
    print(f"  ack level {min(ack):.3f} .. {max(ack):.3f} V (VOL 0.4 V at 3 mA)")
    if max(ack) > 0.4: b.append("ack level")
    return b
bad = report(allres, "all corners")
for cb in (50, 100, 150, 250):
    sub = [r for r in allres if r[0][2] == cb]
    v = [x for _, m in sub for x in m["tr_sda"]]; w = [x for _, m in sub for x in m["tf_sda"]]
    if v and w: print(f"  bus {cb:3d} pF: SDA rise {max(v):.3f} us, fall {max(w):.3f} us")
print("i2c:", "FAIL " + "; ".join(bad) if bad else "pass")
sys.exit(1 if bad else 0)
