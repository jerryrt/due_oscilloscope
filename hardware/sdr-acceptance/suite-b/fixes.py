#!/usr/bin/env python3
"""Cases from the review that the first version got wrong. Each must hold now. fixes.py [dir_of_old_code]"""
import os, sys, numpy as np
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import engine as E, measures as m, harness as h

def check(name, ok): print(("ok   " if ok else "FAIL ") + name)
class Chain:        # ten parts, two-sided limit: the low side is the violating one
    parts = [dict(ref=str(i), param=str(i), min="-.33", max=".25", nominal="0", tc_ppm_c="0", price5="", price20="") for i in range(10)]
def gain(d, c):
    e = .2 + sum(c.over.values())
    if hasattr(m, "both"):
        out = {}; m.both(out, "gain", e, 3); return out
    return {"gain": m.atmost(abs(e), 3)}
E.REQ["probe"] = ("short", gain, "sim", "gain")
check("two-sided limit: the hidden side is found", E.evaluate(Chain(), "probe")["status"] == "fail")

class Tables:
    parts = [dict(ref="R1", distributor_no="x", price5="5", price20="4", param="")]
    controls = ["CLK"]
    def __init__(s, extra=()): s.extra = list(extra)
    def table(s, n):
        if n == "clocks.csv":
            return [dict(net="CLK", ref=r, freq_hz="29700000", rated_min_hz="0", rated_max_hz=x) for r, x in (("U1", "20000000"), ("U2", "40000000"))]
        if n == "header.csv": return [dict(net="CLK", direction="out")]
        items = ("parts", "part_type_fees", "assembly", "setup", "bare_board", "connectors")
        return [dict(item=k, usd_board_5=v, usd_board_20=v) for k, v in zip(items, ("5", "1", "4", "4", "3", "2"))] + s.extra
check("two clock loads on one net: the slower one fails", E.evaluate(Tables(), "CK-1")["status"] == "fail")
check("cost: a second setup row is not a pass", E.evaluate(Tables([dict(item="setup", usd_board_5="4", usd_board_20="4")]), "CO-1")["status"] != "pass")
check("cost: parts at 20 that disagree are not a pass", E.evaluate(Tables(), "CO-1")["status"] != "pass")

def interrupted(d, c):
    if c.fc != 6765000: raise h.NotRun("clipped")
    return {"level": m.atmost(4, 3)}
E.REQ["partial"] = ("short", interrupted, "sim", "partial")
r = E.evaluate(Chain(), "partial")
check("unfinished sweep: not run, the failure kept beside it", r["status"] == "not run" and "observed_failure" in r)
check("a limit met exactly passes", m.atmost(50.0000002264, 50)[0] >= 0)

# circuit cases, on copies of the reference and the stand-in
ONLY = os.environ.get("ONLY", "")
import shutil, tempfile
H = os.path.dirname(os.path.abspath(__file__))
def variant(src, old, new):
    d = tempfile.mkdtemp() + "/d"; shutil.copytree(src, d)
    s = open(d+"/circuit.cir").read(); assert old in s, old
    open(d+"/circuit.cir", "w").write(s.replace(old, new)); return h.Design(d)
def nominal(d, fn, fc=6.765e6):
    c = E.make(d, fc, (None,)*len(E.rows(d)), 25)
    return fn(d, c)
STAND, REF = os.path.join(H, "../hardware/sdr-acceptance/stand-in"), os.path.join(H, "fixtures/ref")
def case(name, f):
    if ONLY and ONLY not in name: return
    try: check(name, f())
    except Exception as e: check(f"{name} ({type(e).__name__}: {str(e)[:80]})", False)
d = variant(STAND, "Rsup   V5    GND 1k\n.ends", "Rsup   V5    GND 45\n.ends")
case("V5: 51 ohm is over 100 mA", lambda: min(x[0] for x in nominal(d, m.v5).values()) < 0)
d = variant(STAND, "Rd1    DAC1", "Bl DAC0 GND I = V(GAIN,GND) > 1.65 ? V(DAC0,GND)/2500 : 0\nRd1    DAC1")
case("TX-4: a load present only at high gain is found", lambda: min(x[0] for x in nominal(d, m.tx4).values()) < 0)
d = variant(REF, "Roa0 oA0 A0 1k", "Roa0 oA1 A0 1k") if "Roa0 oA0 A0 1k" in open(REF+"/circuit.cir").read() else variant(REF, "RoA0 oA0 A0 1k", "RoA0 oA1 A0 1k")
m.OFFS = [10e3]
case("RX-3: two copies of I fail", lambda: min(x[0] for x in nominal(d, m.rx3).values()) < 0)
