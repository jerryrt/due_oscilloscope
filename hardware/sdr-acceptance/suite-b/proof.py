#!/usr/bin/env python3
"""Each measurement at nominal parts, 25 C, one carrier: margins >= 0 on the reference, < 0 on a broken copy.
   proof.py [ID ...]   appends to proof.log.  CAP = seconds per case, JOBS = parallel cases."""
import json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); REF = H + "/fixtures/ref"
# id: (parameter overrides or (file, old, new), note)
BREAK = {
 "CO-1": ("cost.csv", "setup,2,", "setup,40,"), "CK-1": ("clocks.csv", "0,0,1000000", "2000000,0,1000000"),
 "RX-1": ("drive.py", "/1000)*1000", "/5000)*5000+2000"),
 "RX-9": ("drive.py", "/1000)*1000", "/5000)*5000"),
 "RX-4": {"gh": 5}, "RX-8": {"hpc": 8e-9}, "TX-4": {"rdac": 1000}, "V5": ("circuit.cir", "Rsup V5 GND 1k", "Rsup V5 GND 20"),
 "RX-10": {"lpc": 3e-9}, "RX-5": {"gh": 2000}, "PR-1": {"kp": 5}, "RX-3": {"gtc": 0.005}, "RX-6": {"lpc": 2e-10},
 "RX-7": {"blk": 0.5}, "TX-1": {"ktx": 0.3}, "TX-2": {"lok": 0.005}, "TX-3": {"h2": 0.1}, "TX-5": {"lpc": 1e-10},
 "TX-6": {"lpc": 3e-9}, "TX-7": {"gtc": 0.01}, "TX-8": {"lk": 0.1}, "LK-1": {"gh": 5},
}
TEMP = {"RX-3": 35, "TX-2": 35, "TX-7": 35}
CHILD = """
import sys, engine as E
from harness import *
d = Design(); rid = sys.argv[1]; T = int(sys.argv[2])
import measures
# a proof runs a subset of the signal offsets, to stay short; the code is the suite's
if rid == 'TX-8': measures.MODES = ('rx',)
if rid == 'PR-1': measures.PR_PORTS, measures.PR_STEPS = 1, (0,)
if rid == 'RX-6': measures.RUN_GAINS, measures.FAR = ['low'], (400e3,)
if rid == 'RX-7': measures.RUN_GAINS = ['low']
if rid == 'LK-1': measures.RUN_GAINS, measures.LINK_CLOCKS = ['high'], (60,)
if rid.startswith('TX-') and rid != 'TX-8' or rid == 'RX-3': measures.OFFS = [100e3] if rid in ('TX-5', 'TX-6') else [30e3]
if rid.startswith('TX-') and rid != 'TX-8': measures.OFFS_TX[:] = list(measures.OFFS)
if rid == 'RX-10': measures.SCREEN[0] = True
nom = (None,)*len(E.rows(d))
c = E.make(d, 29.7e6 if rid == 'CK-1' else 6.765e6, nom, T)
measures.ONLY[0] = rid
out = E.REQ[rid][1](d, c)
if rid == 'LK-1':
    x = {k: v[1] for k, v in out.items()}; out = measures.lk1_link(c.fc, x, x)
out = {k: v for k, v in out.items() if not k.startswith('TX-') or k.startswith(rid + '|')}
k = min(out, key=lambda k: out[k][0])
print('margin %.4g value %.4g at %s' % (out[k][0], out[k][1], k))
"""
def one(item):
    rid, kind = item
    env = dict(os.environ, SDR_DESIGN=REF, PYTHONPATH=H)
    b = BREAK[rid]
    if kind == "broken":
        if isinstance(b, dict): env["SDR_OVERRIDE"] = json.dumps(b)
        else:
            d = tempfile.mkdtemp() + "/b"; shutil.copytree(REF, d)
            s = open(f"{d}/{b[0]}").read(); assert b[1] in s, (rid, b); open(f"{d}/{b[0]}", "w").write(s.replace(b[1], b[2]))
            env["SDR_DESIGN"] = d
    t = time.time()
    try:
        r = subprocess.run([sys.executable, "-c", CHILD, rid, str(TEMP.get(rid, 25))], env=env, capture_output=True, text=True,
                           timeout=float(os.environ.get("CAP", 90)))
        res = (r.stdout.strip() or r.stderr.strip().splitlines()[-1])[:200]
    except subprocess.TimeoutExpired: res = "did not finish (cap)"
    ok = res.startswith("margin") and (float(res.split()[1]) >= 0) == (kind == "ref")
    line = f"{rid:6s} {kind:6s} {'proved' if ok else 'NOT PROVED'} {time.time()-t:4.0f}s {res}"
    print(line, flush=True); open(H + "/proof.log", "a").write(line + "\n")
with ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as e:
    list(e.map(one, [(i, k) for i in (sys.argv[1:] or BREAK) for k in ("ref", "broken")]))
