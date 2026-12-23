# ADC drive impedance at A1 over the whole swing, the gate network TAKEN FROM delivery/circuit.cir (A0 is the same network).
# Impedance is |V(A1)| for 1 A of AC injected at A1 at 1 Hz (the 470 pF at the pin is 340 Mohm there): the resistance the converter looks back into
# (Roi + the channel). The interface asks at most 5 kohm up to 2.75 V (SD-42).
# JUDGED, every combination together (step 29, review 16): D2 node 3.10, 3.17 and 3.366 V (3.10 V is the lowest loaded D2 the review found); the A1 switch, the Q-block
# driver and the AO3401A each with an INDEPENDENT threshold at its sheet ends (switch and driver 0.48 and 1.02 V = 0.5 to 1.0 V at 25 C +-0.02 V over 15 to 35 C, and 0.75 V
# for the switch; AO3401A 0.5 and 1.3 V); the BAT54C and PNP saturation currents each at 0.1x, 1x and 10x the model (is_bat 4.5e-8, is_pnp 2e-14: the review's x10 and /10,
# alone and together); temperature 15, 25 and 35 C (the junction currents follow it); V5 4.5 and 5.25 V; signal DC level 0.05, 1.65 and 2.75 V.
# REPORTED, not judged: D2 3.0 V, and signals 3.0, 3.15 and 3.25 V (above the SD-42 top). Nothing is loosened to pass. The exit status is nonzero on FAIL, on a
# point that gives no number, and on a job count other than the one this file builds.
# usage: adcz.py            the circuit as delivered
#        adcz.py REPLICA    a CONTROL, not the design: the withdrawn step-26 replica clamp (replica threshold equal to the switch's, one shared threshold), which the check must pass
#        adcz.py MUTANT     a CONTROL: the clamp's Qk base tied to ground (gate far too low), which the check must FAIL and exit nonzero
import os, re, subprocess, sys, tempfile, itertools
from concurrent.futures import ThreadPoolExecutor
src = open("delivery/circuit.cir").read().splitlines()
hdr = [l for l in src[:next(i for i, l in enumerate(src) if l.startswith(".subckt sdr"))] if l.startswith(".param")]
lib = src[next(i for i, l in enumerate(src) if l.startswith(".subckt nfet")):]
models = [l for l in src if re.match(r"\.model (qpnp|dbat)\b", l)]
REPL = "REPLICA" in sys.argv[1:]
MUT = "MUTANT" in sys.argv[1:]
NAMES = ("Rpg", "Xqp", "Xqdrv", "Rgf", "Rgg", "Rswg", "Csw", "Cswp", "Cswq", "Roi", "Xqsi", "Dk1", "Qk")
LIMIT = 5000
def line(n):
    m = [l for l in src if re.match(re.escape(n) + r"\s", l)]
    if len(m) != 1: raise SystemExit(f"adcz: {len(m)} lines for {n} in circuit.cir")
    return m[0]
def setparam(lines, name, val):
    out = [re.sub(name + r"=\S+", f"{name}={val}", l) if l.startswith(".param") and re.search(name + r"=", l) else l for l in lines]
    if not any(l.startswith('.param') and re.search(name + r'=', l) for l in lines): raise SystemExit(f"adcz: .param {name} not found in circuit.cir")
    return out
def net(job):
    d2, vsi, vdr, vp, kb, kp, temp, v5, vsig = job
    h = hdr
    for k, v in (("vth_sw", vsi), ("vth_p", vp)): h = setparam(h, k, v)
    h = setparam(h, "is_bat", 4.5e-8 * kb); h = setparam(h, "is_pnp", 2e-14 * kp)
    # the shared nsw (replica, and the Q-block is not in this network) plus one private copy each for the A1 switch (vth_sw) and the driver (vth_dr)
    drv = ".param vth_dr=%s\n" % vdr
    base = "\n".join(lib)
    a = base.index(".subckt nsw"); b = base.index(".ends nsw") + len(".ends nsw")
    sub = base[a:b]
    base += "\n" + sub.replace(".subckt nsw", ".subckt nswd").replace(".ends nsw", ".ends nswd").replace("mnsw", "mnswd")
    base += "\n.model mnswd NMOS(LEVEL=1 VTO={vth_dr} KP=1 RD=0.3)\n"
    n = "* adcz\n" + "\n".join(h) + "\n" + drv + "\n".join(models) + "\n" + base + "\n"
    n += f"V5 v5 0 {v5}\nVd2 d2 0 {d2}\n.temp {temp}\n"
    for nm in NAMES:
        if (REPL or MUT) and nm in ("Dk1", "Qk") and REPL: continue
        if MUT and nm == "Qk": n += "Qk 0 0 ke qpnp\n"; continue      # the clamp's base held at ground: gate = 1.4 V, the check must fail
        l = line(nm).replace("PWR_EN", "d2").replace(" V5 ", " v5 ").replace("V5 pg", "v5 pg")
        if nm == "Xqdrv" and not REPL: l = l.replace(" nsw", " nswd")
        n += l + "\n"
    if REPL: n += "Xqrep cl cl ke nsw\n.model qnpn NPN(IS=2e-14 BF=100 CJE=20p CJC=10p)\nQn v5 d2 un qnpn\nRen un 0 4700\nQk 0 un ke qpnp\n"
    n += f"Vf f2i 0 DC {vsig}\nCpin A1 0 470p\nIac 0 A1 DC 0 AC 1\n"
    n += ".options reltol=1e-4 abstol=1e-12 vntol=1e-7 method=gear\n.ac lin 1 1 1\n.control\nrun\nprint mag(v(a1))\nop\nprint v(swg)\n.endc\n.end\n"
    return n
def run(job):
    f = tempfile.mktemp(suffix=".cir", dir=".")
    open(f, "w").write(net(job))
    try: o = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=300).stdout
    finally: os.remove(f)
    m = re.search(r"mag\(v\(a1\)\)\s*=\s*(\S+)", o); s = re.search(r"v\(swg\)\s*=\s*(\S+)", o)
    return job, float(m.group(1)) if m else None, float(s.group(1)) if s else None
def jobs_list():
    # job = (d2, vth_si, vth_dr, vth_p, is_bat factor, is_pnp factor, temp C, V5, signal)
    if REPL:   # one shared threshold (the replica's design premise), the junction models nominal
        J = [(d2, v, v, 0.9, 1, 1, 25, v5, s) for d2 in (3.10, 3.17, 3.366) for v in (0.48, 0.5, 0.75, 1.0, 1.02) for v5 in (4.5, 5.25) for s in (0.05, 1.65, 2.75)]
        R = []
    else:
        J = [(d2, vs, vd, vp, kb, kp, t, v5, s)
             for d2 in (3.10, 3.17, 3.366) for vs in (0.48, 0.75, 1.02) for vd in (0.48, 1.02) for vp in (0.5, 1.3)
             for kb in (0.1, 1, 10) for kp in (0.1, 1, 10) for t in (15, 25, 35) for v5 in (4.5, 5.25) for s in (0.05, 1.65, 2.75)]
        R = [(d2, vs, vd, vp, 1, 1, 25, v5, s) for d2 in (3.0, 3.10, 3.17) for vs in (0.48, 1.02) for vd in (0.48, 1.02) for vp in (0.5, 1.3) for v5 in (4.5, 5.25) for s in (3.0, 3.15, 3.25)]
        R += [(3.0, vs, vd, vp, 1, 1, 25, v5, s) for vs in (0.48, 1.02) for vd in (0.48, 1.02) for vp in (0.5, 1.3) for v5 in (4.5, 5.25) for s in (0.05, 1.65, 2.75)]
    return J, R
if __name__ == "__main__":
    J, R = jobs_list()
    with ThreadPoolExecutor(int(os.environ.get("ADCZ_THREADS", 8))) as ex: res = list(ex.map(run, J + R))
    print("adcz", "REPLICA control (withdrawn step-26 clamp)" if REPL else "MUTANT control (Qk base grounded)" if MUT else "circuit as delivered",
          f"{len(J)} judged + {len(R)} reported points; limit {LIMIT} ohm; judged: D2 3.10 to 3.366 V, signal to 2.75 V, independent thresholds, is_bat and is_pnp x0.1 x1 x10, 15 to 35 C")
    bad = rep = n_j = 0; worst = 0.0; worst_job = None
    for k, (job, z, sw) in enumerate(res):
        judged = k < len(J)
        ok = z is not None and z == z and z <= LIMIT
        if judged:
            n_j += 1; bad += not ok
            zz = z if (z is not None and z == z) else 1e12
            if zz >= worst: worst, worst_job = zz, job
            if not ok and bad <= 20: print(f"  OVER {LIMIT} ohm: job {job}: {z} ohm, swg {sw}")
        elif not ok: rep += 1
    print(f"adcz: {n_j} judged points, worst {worst:.4g} ohm, {bad} over 5 kohm; {rep} reported points over (D2 3.0 V, the 3.0, 3.15 and 3.25 V signals); worst at {worst_job}")
    good = bad == 0 and n_j == len(J) and n_j > 0 and worst < LIMIT
    print("adcz:", "pass" if good else "FAIL")
    sys.exit(0 if good else 1)
