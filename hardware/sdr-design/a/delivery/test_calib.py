# Host calibration (calib.py, beside this file) against a fake board with known truth, and each failure it must catch.
import json, subprocess, sys, tempfile, os, numpy as np
import calib

def board(skew_db, slope=0.6, stuck=False, amp=0.07, spur=0.0, clip=False, noise=1.2e-3, seed=1):
    """I/Q in dB = skew_db + slope * (code - 28); returns write, tone, capture, and the written codes"""
    rng = np.random.default_rng(seed); s = dict(code=28, on=False); log = []
    t = np.arange(calib.NSAMP) / calib.FS
    def write(c): log.append(c); s["code"] = 28 if stuck else c
    def tone(on): s["on"] = on
    def capture():
        g = 10 ** ((skew_db + slope * (s["code"] - 28)) / 20)
        a = amp * s["on"]
        w = 2 * np.pi * calib.F_BEAT * t
        v = [1.65 + a * g * np.cos(w) + spur * np.cos(w), 1.65 + a * np.sin(w) + spur * np.sin(w)]
        if clip: v[0] = v[0] + 1.6
        return [x + rng.normal(0, noise, len(t)) for x in v]
    return write, tone, capture, log

TRUE_PPM = 7.3
def meas(ppm=TRUE_PPM): return lambda: calib.clk2_hz() * (1 + ppm * 1e-6)    # CLK2 programmed for ppm = 0, on a crystal ppm off

def fails(**kw):
    try: calib.calibrate(*board(kw.pop("skew", 2.0), **kw)[:3], meas())
    except calib.CalError as e: return str(e)
    raise AssertionError(f"accepted: {kw}")

for skew in np.arange(-7, 7.01, 0.1):                       # the range of codes is +-5.4 dB
    w, tn, cap, log = board(skew)
    rec = calib.calibrate(w, tn, cap, meas())
    want = calib.hold(28 - round(skew / 0.6), 28)
    assert abs(rec["code"] - want) <= 1 and log[-1] == rec["code"], (skew, rec, want, log[-3:])
    assert calib.check(rec) == rec, rec                      # every genuine record meets the strict winner rule
    left = abs(skew + 0.6 * (rec["code"] - 28))
    assert left <= max(0.3 + calib.TIE_DB, abs(skew) - 5.4 + 0.05), (skew, left)
# tie rule: codes 25 and 26 read +-0.3 dB, equal within 0.1 -> 26, the one toward 28
tie = {k: 0.6 * (k - 25.5) + 0.02 for k in range(19, 38)}
assert calib.search(tie.__getitem__)[0] == 26, calib.search(tie.__getitem__)
tie2 = {k: 0.6 * (k - 25.5) - 0.2 for k in range(19, 38)}    # 26 reads +0.1, 25 reads -0.5: no tie, 26
assert calib.search(tie2.__getitem__)[0] == 26
assert not calib.search(lambda k: -0.6 * (k - 28) + 2)[3]    # reversed slope
print("reversed:", fails(slope=-0.6))
print("writes ignored:", fails(stuck=True))
print("weak:", fails(amp=0.012))
print("clipped:", fails(clip=True))
# SD-42: the window is 0.05 to 2.75 V. A capture whose top is 2.80 V (inside the SD-41 3.0 V window) is clipped; 2.70 V is not
import numpy as _np
_ok = _np.full(calib.NSAMP, 1.65); _hi = _ok.copy(); _hi[5] = 2.80; _lo = _ok.copy(); _lo[5] = 2.70
assert calib.valid([_ok, _ok]) is not None and calib.valid([_lo, _ok]) is not None, "a capture inside 0.05..2.75 V was refused"
assert calib.valid([_hi, _ok]) is None, "a sample at 2.80 V was accepted (the window is 0.05..2.75 V)"
print("spur with tone off:", fails(spur=0.008))
print("noisy:", fails(noise=0.2))
p = os.path.join(tempfile.mkdtemp(), "cal.json")
rec = calib.calibrate(*board(3.0)[:3], meas(-4.0)); assert abs(rec["ppm"] + 4.0) < 1e-6, rec; calib.store(p, "b1", rec)
assert calib.load(p, "b1") == rec and calib.tune_code(rec, 29.7e6, 28) == rec["code"]
assert calib.tune_code(rec, 6.765e6, 118) == calib.hold(118 + round(rec["t_s"] * 4 * 118 * 6.765e6), 118)
print("test_calib: pass", rec)
n = [0]                                                     # readings that never agree
def wander():
    n[0] += 1; t = np.arange(calib.NSAMP) / calib.FS; v = 1.65 + 0.07 * np.cos(2 * np.pi * calib.F_BEAT * t)
    return 1.65 + (v - 1.65) * 10 ** (0.2 * (n[0] % 2) / 20), v
try: calib.settled(lambda c: None, wander, 28); raise AssertionError("unsettled readings accepted")
except calib.CalError as e: print("wandering:", e)

# the inputs the reviewer used, and their kin: each must be refused
N = calib.NSAMP; ts = np.arange(N) / calib.FS
sine = 1.65 + 0.07 * np.cos(2 * np.pi * calib.F_BEAT * ts); flat = np.full(N, 1.65)
nan = flat.copy(); nan[5] = np.nan
loud = 1.65 + 0.1 * np.cos(2 * np.pi * calib.F_BEAT * ts)
NONE = object()                                 # the capture returns None
def run(off=None, on=None):
    """board(2.0), but captures with the tone off (or on) are replaced by what the function returns"""
    w, tn, cap, log = board(2.0); state = [False]; k = [0]
    def tone(v): state[0] = v; tn(v)
    def capture():
        f = on if state[0] else off
        k[0] += 1
        got = f(k[0], cap) if f else None
        return cap() if got is None else (None if got is NONE else got)
    try: calib.calibrate(w, tone, capture, meas())
    except calib.CalError as e: return str(e)
    return None
assert run() is None
for name, bad in (("tone off all zeros", (np.zeros(N), np.zeros(N))), ("two 10-sample DC arrays", (flat[:10], flat[:10])),
                  ("NaN A1 with 100 mV on A0", (nan, loud)), ("unequal lengths", (flat, flat[:-1])),
                  ("one vector", (flat,)), ("inf", (flat, flat * np.inf))):
    msg = run(off=lambda k, cap: bad); assert msg, name; print("off,", name, "->", msg)
    msg = run(on=lambda k, cap: bad); assert msg, name; print("on, ", name, "->", msg)
assert calib.reading(nan, loud) is None and calib.reading(sine, sine[:-1]) is None
weak = lambda k, cap: (flat, flat)
assert run(on=lambda k, cap: weak(k, cap) if k in (2, 3) else None) is None          # two rejections: passes
msg = run(on=lambda k, cap: weak(k, cap) if k % 3 == 2 else None)                   # one now and then
assert msg and "3 captures rejected" in msg; print("one weak per write ->", msg)
# types the last review used: masked, complex, None, huge integers, lists
masked = np.ma.masked_all(N); mixed = np.ma.array(sine, mask=True); cplx = sine + 1j
for name, got in (("masked", (mixed, mixed)), ("all masked", (masked, masked)), ("complex", (cplx, cplx)),
                  ("None", None), ("pair of None", (None, None)), ("huge ints", ([10**400] * 3, [1] * 3)),
                  ("object array", (np.array([10**400] * N), flat)), ("lists", (list(sine), list(sine))),
                  ("number", 5), ("strings", ("a", "b"))):
    for off in (True, False):
        msg = run(**{"off" if off else "on": lambda k, cap, g=got: g if g is not None else NONE})
        assert msg and "captures rejected" in msg, (name, off, msg); print("off," if off else "on, ", name, "->", msg)
    assert calib.valid(got) is None
# the record: calibration plus the crystal's error
rec = calib.calibrate(*board(3.0)[:3], meas())
assert abs(rec["ppm"] - 7.3) < 1e-6, rec                    # the ppm is in the record calibrate() returns, before any store
assert 29.709e6 < calib.clk2_hz() < 29.711e6 and calib.clk2_hz() != 29.71e6
for bad in ((29.71e6, 29.72e6), (29.71e6, float("nan")), (0.0, 29.71e6), (29.71e6, None), (29.71e6, True)):
    try: calib.crystal_ppm(*bad); raise AssertionError(bad)
    except calib.CalError: pass
p = os.path.join(tempfile.mkdtemp(), "c.json"); calib.store(p, "b", rec); assert calib.load(p, "b") == rec
for bad in ({}, [], None, dict(rec, n=30), dict(rec, code=99), dict(rec, code=23.0), dict(rec, t_s=float("nan")),
            dict(rec, t_s=0.0), dict(rec, t_s=False), dict(rec, iq_db=None), dict(rec, iq_db=999.0),
            dict(rec, iq_db_at_n=float("nan")), dict(rec, iq_db_at_n=rec["iq_db"]), dict(rec, ppm=99.0),
            {k: v for k, v in rec.items() if k != "ppm"},
            dict(rec, n=28, code=28, t_s=False, iq_db=0.0, iq_db_at_n=0.0),
            dict(rec, n=28, code=28, t_s=0.0, iq_db=999.0, iq_db_at_n=float("nan")),
            dict(rec, n=28, code=28, t_s=0.0, iq_db=999.0, iq_db_at_n=999.0)):
    p = os.path.join(tempfile.mkdtemp(), "c.json"); json.dump({"b": bad}, open(p, "w"))
    for use in (lambda: calib.load(p, "b"), lambda: calib.tune_code(bad, 29.7e6, 28)):
        try: use(); raise AssertionError(f"record accepted: {bad}")
        except calib.CalError: pass
assert calib.tx_allowed(6.78e6) and calib.tx_allowed(13.56e6) and calib.tx_allowed(27.12e6)
assert not any(map(calib.tx_allowed, (6.765e6, 6.7952e6, 13.5531e6, 27.2826e6, 29.7e6, 10e6)))
# a record whose code reads worse than N, a huge int, storing an unchecked record
bad = {"n": 28, "code": 29, "t_s": calib.T_STEP, "iq_db": 1.6, "iq_db_at_n": 1.0, "ppm": 0.0}
equal = {"n": 28, "code": 29, "t_s": calib.T_STEP, "iq_db": 0.2, "iq_db_at_n": -0.2, "ppm": 0.0}   # the review's record: N is in the tie
p = os.path.join(tempfile.mkdtemp(), "c.json")
for use in (lambda: calib.check(bad), lambda: calib.check(equal), lambda: calib.store(p, "b", equal), lambda: calib.store(p, "b", bad), lambda: calib.store(p, "b", {k: v for k, v in rec.items() if k != "ppm"}),
            lambda: calib.crystal_ppm(10**500, 25000000), lambda: calib.crystal_ppm(25000000, 10**500),
            lambda: calib.crystal_ppm(10**5000, 25000000), lambda: calib.crystal_ppm(25000000, 10**5000),
            lambda: calib.check(dict(rec, ppm=10**5000)), lambda: calib.check(dict(rec, code=10**5000)),
            lambda: calib.tune(p, "b", 13.56e6, "rx", 64)):
    try: use(); raise AssertionError("accepted")
    except calib.CalError: pass
assert not os.path.exists(p)
# the operating path: record required, transmit guarded; drive.py --record uses it
calib.store(p, "b", rec)
assert calib.tune(p, "b", 13.56e6, "tx", 64) == (rec["ppm"], 64)
assert calib.tune(p, "b", 29.7e6, "rx", 28) == (rec["ppm"], rec["code"])
for args in (("b", 14.0e6, "tx"), ("b", 29.7e6, "tx"), ("other", 13.56e6, "rx")):
    try: calib.tune(p, args[0], args[1], args[2], 64); raise AssertionError(args)
    except calib.CalError: pass
drv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drive.py")
def drive(*a):
    return subprocess.run([sys.executable, "-B", drv, "--gain", "low", "--record", p, *a], capture_output=True, text=True)
o = drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6"); assert o.returncode == 0 and "lo_hz 29699" in o.stdout, o
assert drive("--board", "b", "--mode", "tx", "--carrier", "14e6").returncode != 0
assert drive("--board", "none", "--mode", "rx", "--carrier", "29.7e6").returncode != 0
# the new tune() checks: mode, carrier, divider, board name, the file's own shape
calib.store(p, "b", rec)
for args in (("b", 29.7e6, "TX", 28), ("b", 29.7e6, "rx", 129), ("b", 29.7e6, "rx", 28.0), ("b", 29.7e6, None, 28), ("b", float("nan"), "rx", 28),
             ("b", 10**5000, "rx", 28), ("b", 1e3, "rx", 118), ("b", True, "rx", 1), ("b", 29.7e6, "tx", 28), ("b", "29.7e6", "rx", 28),
             (10**5000, 29.7e6, "rx", 28), (["b"], 29.7e6, "rx", 28)):
    try: calib.tune(p, *args); raise AssertionError(args)
    except calib.CalError: pass
assert calib.tune(p, "b", 13.56e6, "idle", 64) == (rec["ppm"], 64) and calib.divider(29.7e6) == 28 and calib.divider(6.765e6) == 118
# files: a list, an empty file, a table of non-tables, an unserialisable extra; the stored file is replaced whole
for body in ("[]", "", "5", "null", '{"x": 1}'):
    q = os.path.join(tempfile.mkdtemp(), "c.json"); open(q, "w").write(body)
    try: calib.store(q, "b", rec); stored = True
    except calib.CalError: stored = False
    assert not stored, body                          # step 23: a malformed entry of another board is refused, not carried into the new file
    if not stored: assert open(q).read() == body
    if stored: assert calib.tune(q, "b", 13.56e6, "rx", 64)[0] == rec["ppm"]
    else:
        try: calib.tune(q, "b", 13.56e6, "rx", 64); raise AssertionError(body)
        except calib.CalError: pass
before = open(p).read()
for extra in (dict(rec, extra={1, 2}), dict(rec, extra=1), dict(rec, ppm=float("nan"))):
    try: calib.store(p, "b2", extra); raise AssertionError(extra)
    except calib.CalError: pass
    assert open(p).read() == before
real_replace = os.replace
def broken(*a): raise OSError("disk")
os.replace = broken
try: calib.store(p, "b2", rec); raise AssertionError("replace failed silently")
except OSError: pass
finally: os.replace = real_replace
assert open(p).read() == before and [f for f in os.listdir(os.path.dirname(p)) if f.endswith(".tmp")] == []
try: calib.store(p, "", rec); raise AssertionError("empty board name")
except calib.CalError: pass
# the yearly step keeps the code and only moves ppm
again = calib.retrim(rec, calib.clk2_hz() * (1 - 9e-6))
assert again["code"] == rec["code"] and again["t_s"] == rec["t_s"] and abs(again["ppm"] + 9.0) < 1e-6 and rec["ppm"] != again["ppm"]
for bad_hz in (29.72e6, float("nan"), None):
    try: calib.retrim(rec, bad_hz); raise AssertionError(bad_hz)
    except calib.CalError: pass
# drive.py: --record with --cal keeps the corrected CLK2 and takes no code from the record; --startup is the 30 kHz tone
import re
def period(out):
    m = re.search(r"Vclkt clktone 0 PULSE\(0 3.3 0 \S+ \S+ \S+ (\S+)\)", out); return float(m.group(1))
o1 = drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6", "--cal")
assert o1.returncode == 0 and abs(1 / period(o1.stdout) - calib.clk2_hz(rec["ppm"])) < 1e-3, o1
o2 = drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6", "--startup")
assert o2.returncode == 0 and abs(1 / period(o2.stdout) - calib.clk2_hz(rec["ppm"], offset_hz=30e3)) < 1e-3, o2
o0 = drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6"); assert "Vclkt clktone 0 0" in o0.stdout
assert 1 / period(subprocess.run([sys.executable, "-B", drv, "--gain", "low", "--mode", "rx", "--carrier", "29.7e6", "--cal"], capture_output=True, text=True).stdout) == calib.clk2_hz() \
    or abs(1 / period(subprocess.run([sys.executable, "-B", drv, "--gain", "low", "--mode", "rx", "--carrier", "29.7e6", "--cal"], capture_output=True, text=True).stdout) - calib.clk2_hz()) < 1e-3
assert drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6", "--ppm", "3").returncode != 0
assert drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6", "--trim", "30").returncode != 0
assert drive("--board", "b", "--mode", "rx", "--carrier", "29.7e6", "--cal", "--startup").returncode != 0
# step 21: the review's impossible record, a table that is not one, names and carriers outside what this board tunes
imp = {"n": 28, "code": 28, "t_s": 0.0, "iq_db": 5.0, "iq_db_at_n": 5.0, "ppm": 0.0}      # N cannot win at +5.0 dB: a neighbour reads 0.3 to 0.9 dB better
for r_ in (imp, dict(imp, iq_db=0.9, iq_db_at_n=0.9), dict(imp, iq_db=-0.7, iq_db_at_n=-0.7)):
    try: calib.check(r_); raise AssertionError(("accepted", r_))
    except calib.CalError: pass
assert calib.check(dict(imp, iq_db=0.4, iq_db_at_n=0.4)) and calib.check(dict(imp, iq_db=-0.5, iq_db_at_n=-0.5)) and calib.check(dict(imp, iq_db=0.0, iq_db_at_n=0.0))
d_ = tempfile.mkdtemp()
calib.store(os.path.join(d_, "good.json"), "b", rec)
for body, board in (("[%s]" % json.dumps(rec), 0), ('{"": %s}' % json.dumps(rec), ""), ('{"b": %s}' % json.dumps(rec), ""), ('{"b": %s}' % json.dumps(rec), 0),
                    ('{"b": %s}' % json.dumps(rec), None), ('"b"', "b"), ('{"b": %s, "": 1}' % json.dumps(rec), "b")):
    q_ = os.path.join(d_, "x.json"); open(q_, "w").write(body)
    for call in (lambda: calib.tune(q_, board, 13.56e6, "rx", 64), lambda: calib.load(q_, board)):
        try: call(); raise AssertionError(("accepted", body, board))
        except (calib.CalError, OSError): pass
for fc, n_ in ((6e6, 128), (6.7e6, 128), (30e6, 28), (29.8e6, 28), (float("inf"), 28)):
    try: calib.tune(os.path.join(d_, "good.json"), "b", fc, "rx", n_); raise AssertionError(("accepted", fc))
    except calib.CalError: pass
assert calib.tune(os.path.join(d_, "good.json"), "b", 6.765e6, "rx", 118)[0] == rec["ppm"] and calib.tune(os.path.join(d_, "good.json"), "b", 29.7e6, "rx", 28)
# step 23: interior winners and sibling records
T = calib.T_STEP
def rec_(code, db, at_n, **kw): return dict({"n": 28, "code": code, "t_s": (code - 28) * T, "iq_db": db, "iq_db_at_n": at_n, "ppm": 0.0}, **kw)
for bad in (rec_(27, 4.0, 4.5), dict(rec_(27, 4.0, 4.5), t_s=-1 / (4 * 831.6e6)), imp | {"iq_db": 0.59, "iq_db_at_n": 0.59}, imp | {"iq_db": -0.59, "iq_db_at_n": -0.59},
            imp | {"iq_db": 0.5, "iq_db_at_n": 0.59}, rec_(30, -1.8, -3.6), rec_(26, 1.8, 3.6),
            rec_(19, -1.0, 3.5), rec_(27, 0.63, 1.2), rec_(26, 0.6, 1.4), rec_(27, 0.53, 1.52)):       # step 29: 27 at +0.53 / +1.52 needs code 26 to read 0.3 better       # step 26: code 20 would have read 0.3 dB better; 27 at +0.63 with 26 reading +0.06 better; 25 reading 0.3 better
    try: calib.check(bad); raise AssertionError(("accepted", bad))
    except calib.CalError: pass
assert calib.check(rec_(27, 0.4, 0.9)) and calib.check(rec_(30, -0.1, -1.9)) and calib.check(imp | {"iq_db": 0.5, "iq_db_at_n": 0.45}) and calib.check(rec_(26, 0.25, 1.05))
# at the end of the range the walk cannot continue, so a large reading is allowed there
assert calib.check(rec_(19, 3.0, 5.5)) if calib.hold(18, 28) != 18 else True
sib = os.path.join(d_, "sib.json"); open(sib, "w").write(json.dumps({"bad": rec_(27, 4.0, 4.5), "b": rec}))
before = open(sib).read()
try: calib.store(sib, "c", rec); raise AssertionError("kept a malformed sibling")
except calib.CalError: pass
assert open(sib).read() == before
calib.store(sib, "bad", rec)                     # replacing the malformed record itself is the repair
assert calib.tune(sib, "bad", 13.56e6, "rx", 64)
# step 26: an empty board name among the siblings is refused by store() as load() refuses it
emp = os.path.join(d_, "empty.json"); open(emp, "w").write(json.dumps({"": rec}))
try: calib.store(emp, "z", rec); raise AssertionError("kept an empty sibling name")
except calib.CalError: pass

# step 29 (review 16): the tune check's CLK2 line has to be makeable at every carrier it is run at: PLLB inside 600-900 MHz at every counter value; none is the start-up check's 30 kHz and no two consecutive tunes share one
for car in (6.765e6, 6.78e6, 13.56e6, 27.12e6, 29.7e6):
    for k in range(8):
        off = calib.tune_offset(k); assert off == 31e3 + 1e3 * (k % 7) and off != 30e3 and off != calib.tune_offset(k + 1)
        pll = (car + off) * calib.tone_div(car, off); assert 600e6 <= pll <= 900e6, (car, k, pll)
        f = calib.clk2_hz(0.0, car, off); assert abs(f - (car + off)) < 25, (car, k, f)      # within one synthesiser step
assert calib.tune_offset(7) == calib.tune_offset(0) and calib.tune_offset(6) == 37e3
for car in (6.765e6, 13.56e6, 29.7e6):                                  # drive.py offers the tune tone at every receive carrier, with the carrier's divider
    for k in (0, 5):
        o = subprocess.run([sys.executable, "-B", drv, "--gain", "high", "--mode", "rx", "--carrier", repr(car), "--tune", str(k)], capture_output=True, text=True)
        assert o.returncode == 0 and abs(1 / period(o.stdout) - calib.clk2_hz(0.0, car, calib.tune_offset(k))) < 1e-3, (car, k, o.stderr[-200:])
assert subprocess.run([sys.executable, "-B", drv, "--gain", "high", "--mode", "tx", "--carrier", "13.56e6", "--tune", "1"], capture_output=True, text=True).returncode != 0
try: calib.tone_div(10e6); raise AssertionError("a carrier with no divider was accepted")
except ValueError: pass
print("test_calib: all pass")
