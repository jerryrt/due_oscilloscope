"""Periodic linear solver (conversion matrix) on delivery/circuit.cir: the mixer switches are periodic
conductances timed as the netlist's logic times them; everything else is linear (op amps one pole, no
clipping, no slew, no diodes except junction capacitance, on-state FETs a resistor)."""
import re, csv, math, functools, numpy as np
TXT = open("delivery/circuit.cir").read()
SUB = TXT[TXT.index(".subckt sdr "):TXT.index(".ends sdr")].split("\n")[1:]
ROWS = [r for r in csv.DictReader(open("delivery/parts.csv")) if r["param"]]
NOM = {}
for l in TXT.split("\n"):
    m = re.match(r"\.param (\w+)=(\S+)$", l)
    if m: NOM[m[1]] = float(m[2].replace("n", "e-9") if m[1] == "esl" else m[2])
PARTS = {}
for r in ROWS: PARTS.setdefault(r["ref"], []).append(r)
FS = 500e3; BASEJ = {6.765e6: 2, 6.78e6: 2, 13.56e6: 0, 27.12e6: 1, 29.7e6: 1}
def lo_of(fc):
    n = min(int(870e6 // fc) // 2 * 2, 126); a = n * fc / 25e6; b = round((a - int(a)) * 1048575)
    return 25e6 * (int(a) + b / 1048575) / n

def ev(s, P):
    s = s.strip().strip("{}")
    m = re.match(r"(.+?)\?(.+?):(.+)$", s)
    if m: s = f"({m[2]}) if ({m[1]}) else ({m[3]})"
    u = re.fullmatch(r"([\d.]+(?:e-?\d+)?)(meg|k|m|u|n|p)?", s)
    if u: return float(u[1]) * {None: 1, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}[u[2]]
    return float(eval(s, {}, P))

LINES = []
for l in SUB:
    if not l or l[0] not in "RCLXB": continue
    if l.startswith(("Biv5", "Ben", "Braw", "Bgs", "Berx", "Betx", "Rrl", "Rgnd", "Rck")): continue
    LINES.append(l.split(None, 3) if l[0] in "RCL" else l.split())
FIXED = ("0", "vr", "V5", "DAC0", "DAC1", "clktone", "PWR_EN", "PWR_OFF", "RXEN", "TXEN", "GAINL", "SCLN", "SDAN", "swg")
MIXN = [(f"FILT", f"l%s{k}") for k in range(4)]

class Net:
    """linear part at one parameter set: per harmonic, the response of every node to sources and to the
    four switch currents of the active half"""
    def __init__(s, P, fc, mode, gain, nu, H, load=True, src=None, fsw=None):
        P = dict(P); P["jumper"] = BASEJ[fc]; P["lo_per"] = 1 / lo_of(fc)
        s.lo = lo_of(fc); s.H = H; s.nu = nu; s.mode = mode
        half = "r" if mode == "rx" else "t"
        ids = {}
        def n(x):
            x = "GND0" if x == "0" else x
            if x not in ids: ids[x] = len(ids)
            return ids[x]
        G, Cc, Lx, VC = [], [], [], []
        for f in LINES:
            k = f[0][0]
            if k == "R" and f[0].startswith(("Rj1", "Rj2")) and ev(f[3], P) > 1: continue
            if k == "R": G.append((n(f[1]), n(f[2]), 1 / ev(f[3], P)))
            elif k == "C": Cc.append((n(f[1]), n(f[2]), ev(f[3], P)))
            elif k == "L": Lx.append((n(f[1]), n(f[2]), ev(f[3], P)))
            elif k == "B":   # gain switch
                on = gain == "high"
                G.append((n(f[1]), n(f[2]), 1 / P["ron_g"] if on else 5e-9))
            elif f[-1] == "opa" or "opa" in f:
                inp, inn, out = f[1], f[2], f[3]
                kv = dict(a.split("=") for a in f[6:])
                gbw = P[kv["gbw"].strip("{}")]; vos = P[kv["vos"].strip("{}")]
                nm = f[0]; ib, x = nm + "_ib", nm + "_x"
                G.append((n(inp), n(ib), 1 / 6040)); s_vos = (n(inp), n(ib), vos / 6040); VC.append(("I", s_vos))
                Cc.append((n(ib), n("0"), .5e-12))
                VC.append(("G", (n(x), n(ib), n(inn), 2 * math.pi * gbw * 1e-9)))
                Cc.append((n(x), n("0"), 1e-9)); G.append((n(x), n("0"), 2 * math.pi * gbw * 1e-9 / 1e5))
                G.append((n(out), n("0"), .01)); VC.append(("G", (n(out), n(x), n("0"), .01)))
            elif f[-1] == "nsw":
                d, g, sr = f[1], f[2], f[3]
                G.append((n(d), n(sr), 0.5)); Cc.append((n(sr), n("0"), 60.4e-12)); Cc.append((n(d), n("0"), 10e-12))
        for a in ("ant", "FILT"): n(a)
        for a, b, c in (("ant", "0", 4e-12), ("dx", "dy", 2e-12)): Cc.append((n(a), n(b), c))
        if load: G.append((n("RF_RX"), n("0"), 1 / 50))
        for k in range(4): n(f"l{half}{k}")
        n("vr"); n("DAC0"); n("DAC1"); n("clktone"); n("GND0")
        N = len(ids); s.ids = ids
        fix = [ids[x] for x in ("GND0", "vr", "V5", "DAC0", "DAC1", "clktone", "swg") if x in ids]
        free = np.array([i for i in range(N) if i not in fix]); s.free = free
        Gm = np.zeros((N, N)); Cm = np.zeros((N, N))
        def st(M, a, b, v): M[a, a] += v; M[b, b] += v; M[a, b] -= v; M[b, a] -= v
        for a, b, v in G: st(Gm, a, b, v)
        for a, b, v in Cc: st(Cm, a, b, v)
        I0 = np.zeros(N)
        for t, d in VC:
            if t == "G":
                out, cp, cn, gm = d; Gm[out, cp] -= gm; Gm[out, cn] += gm
            else:
                a, b, i = d; I0[a] += i; I0[b] -= i       # offset source in series with the + input
        nf = len(free); B = np.zeros((N, 4))
        for k in range(4): B[ids["FILT"], k] = 1; B[ids[f"l{half}{k}"], k] = -1
        M = 2 * H + 1; s.M = M
        w = 2 * np.pi * (nu + np.arange(-H, H + 1) * s.lo)
        w = np.where(np.abs(w) < 1, 1.0, w)
        Y = (Gm + 1e-12 * np.eye(N))[None] + 1j * w[:, None, None] * Cm[None]
        for a, b, L in Lx:
            y = 1 / (1j * w * L)
            Y[:, a, a] += y; Y[:, b, b] += y; Y[:, a, b] -= y; Y[:, b, a] -= y
        # sources: columns RF (2 V behind 50 ohm), DAC0, DAC1, clktone (1 V), DC (vr, vos, DAC dc)
        S = np.zeros((M, N, 5), complex); V = np.zeros((M, N, 5), complex)
        S[:, ids["RF_RX"], 0] = 2 / 50
        V[:, ids["DAC0"], 1] = 1; V[:, ids["DAC1"], 2] = 1; V[:, ids["clktone"], 3] = 1
        dc = src or {}
        V[H, ids["vr"], 4] = dc.get("vr", 0); V[H, ids["DAC0"], 4] = dc.get("DAC0", 0); V[H, ids["DAC1"], 4] = dc.get("DAC1", 0)
        if src: S[H, :, 4] = I0
        rhs = S[:, free] - Y[:, free][:, :, fix] @ V[:, fix]
        R = np.concatenate([np.broadcast_to(B[free], (M, nf, 4)), rhs], axis=2)
        X = np.linalg.solve(Y[:, free][:, :, free], R)
        s.Wb = X[:, :, :4]; s.Ws = V.copy(); s.Ws[:, free] = X[:, :, 4:]
        bf = B[free]
        s.Z = np.einsum("nk,mnj->mkj", bf, s.Wb)          # port voltage per port current
        s.U = np.einsum("nk,mnc->mkc", B, s.Ws)           # port voltage from sources alone

def windows(P, T):
    a = 8.95e-9
    d0 = (P["duty0"] - .5) * T; d1 = (P["duty1"] - .5) * T; sk = P["skew"]
    r0, f0 = a, a + T / 2 + d0; r1, f1 = a + T / 4 + sk, a + 3 * T / 4 + sk + d1
    return [(r0, r1), (r1, f0), (f0, f1), (f1, r0 + T)]

def solve(net, P, srcs, out):
    """srcs: list of (column, harmonic); returns node phasors [len(out) x M] for each source"""
    H, M = net.H, net.M; T = 1 / net.lo; half = "r" if net.mode == "rx" else "t"
    m = np.arange(-2 * H, 2 * H + 1)
    idx = np.arange(M)[:, None] - np.arange(M)[None, :] + 2 * H
    G = np.zeros((4, M, M), complex)
    gon, goff = 1 / P["ron"], 1 / 20e6
    for k, (a, b) in enumerate(windows(P, T)):
        a += P[f"ten_{half}{k}"]; b += P[f"tdis_{half}{k}"]
        d = max(b - a, 0) / T; mid = (a + b) / 2
        c = d * np.sinc(m * d) * np.exp(-2j * np.pi * m * mid / T) * np.sinc(m * 0.3e-9 / T)
        c = (gon - goff) * c; c[2 * H] += goff
        G[k] = c[idx]
    # reorder: unknowns u[n, j]
    A2 = np.zeros((M * 4, M * 4), complex)
    for k in range(4):
        for j in range(4):
            A2[k::4, j::4] = net.Z[:, k, j][:, None] * G[j]
    A2[np.diag_indices(M * 4)] += 1
    rhs = np.zeros((M * 4, len(srcs)), complex)
    for c, (col, h) in enumerate(srcs):
        rhs[(H + h) * 4:(H + h) * 4 + 4, c] = net.U[H + h, :, col]
    u = np.linalg.solve(A2, rhs).reshape(M, 4, len(srcs))
    i = np.einsum("kmn,nkc->mkc", G, u)
    res = []
    oi = [net.ids[o] for o in out]
    free = list(net.free)
    fi = [free.index(o) for o in oi]
    W = net.Wb[:, fi, :]
    for c, (col, h) in enumerate(srcs):
        x = -np.einsum("mok,mk->mo", W, i[:, :, c])
        x[H + h] += net.Ws[H + h, oi, col]
        res.append(x.T)
    return res

def values(over=None, temp=25, signs=None):
    P = dict(NOM); P.update(over or {})
    if temp != 25 and signs:
        for p, sg in signs.items():
            tc = next(float(r["tc_ppm_c"] or 0) for r in ROWS if r["param"] == p)
            P[p] = P[p] * (1 + sg * tc * 1e-6 * (temp - 25))
    return P
