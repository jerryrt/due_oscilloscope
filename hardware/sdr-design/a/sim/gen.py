#!/usr/bin/env python3
"""Writes delivery/circuit.cir, noise.cir, parts.csv, header.csv, clocks.csv, design.json from one table."""
import itertools, json, math, os, sys
D = "delivery"
params = []          # (name, value)
rows = []            # parts.csv rows
body = []            # circuit lines: (section, text)
seen_price = set()

# ref -> (distributor_no, price5, price20, stock)
PART = {
 "Rsmall": ("unpicked-R0603-1pc", 0.0016, 0.0012, 100000),
 "Rprec":  ("unpicked-R0603-0p1pc", 0.02, 0.016, 100000),
 "Csmall": ("unpicked-C0G0603", 0.0060, 0.0052, 100000),
 "Cbig":   ("unpicked-X7R0603", 0.0050, 0.0040, 100000),
 "L":      ("C139264", 0.0540, 0.0540, 17320),
}
def part(ref, kind, key, nom, lo, hi, tc, first=True):
    no, p5, p20, st = PART[kind]
    name = f"{key}_{ref}".lower()
    params.append((name, nom))
    if first: rows.append([ref, no, name, nom, lo, hi, tc, p5, p20, st])
    else:     rows.append([ref, no, name, nom, lo, hi, tc, "", "", ""])
    return "{" + name + "}"

# values the board factory only has as extended parts, made from basic ones (no per-type fee)
RSPLIT = {13300: (10000, 3300), 16500: (15000, 1500), 43: (33, 10), 5230: (5100, 120)}          # in series
CSPLIT = {160: (100, 30, 30), 240: (220, 20), 270: (100, 100, 68), 39: (27, 12), 91: (47, 22, 22),
          680: (330, 330, 20), 470: (220, 220, 30), 910: (330, 330, 220, 30)}                  # pF, in parallel
def R(sec, ref, a, b, val, tol=0.01, tc=100):
    vals = RSPLIT.get(val, (val,)); node = a
    for i, v in enumerate(vals):
        r = ref + ("" if i == 0 else "bcd"[i - 1]); nxt = b if i == len(vals) - 1 else f"{ref}_m{i}"
        body.append((sec, f"{r} {node} {nxt} {part(r,'Rprec' if tol<0.005 else 'Rsmall','r',v,v*(1-tol),v*(1+tol),tc)}"))
        node = nxt
def C(sec, ref, a, b, val, tol=0.05, tc=30, kind="Csmall"):
    if val > 12e-9: tol, tc, kind = 0.10, 1500, "Cbig"
    vals = CSPLIT.get(round(val * 1e12, 3), (None,))
    for i, v in enumerate(vals):
        x = val if v is None else v * 1e-12
        r = ref + ("" if i == 0 else "pqr"[i - 1])
        body.append((sec, f"{r} {a} {b} {part(r,kind,'c',x,x*(1-tol),x*(1+tol),tc)}"))
def X(sec, text): body.append((sec, text))

def ic(ref, no, p5, p20, stock, plist):
    """one IC with several varying figures; plist = (param, nominal, min, max, tc)"""
    first = True
    if not plist:
        rows.append([ref, no, "", "", "", "", "", p5, p20, stock]); return
    for name, nom, lo, hi, tc in plist:
        params.append((name, nom))
        rows.append([ref, no, name, nom, lo, hi, tc, p5 if first else "", p20 if first else "", stock if first else ""])
        first = False

# ---------------- ICs -----------------------------------------------------
quads = {f"U_OP{i}": [] for i in range(1, 6)}
opcount = [0]
def op(sec, name, inp, inn, out):
    q = opcount[0] // 4 + 1; opcount[0] += 1
    quads[f"U_OP{q}"].append((f"vos_{name}", 0, -1.6e-3, 1.6e-3, 0))
    X(sec, f"X{name} {inp} {inn} {out} vr opa vos={{vos_{name}}} gbw={{gbw{q}}} sr={{sr{q}}}")

# ---------------- receive chain ------------------------------------------
for ch, a, b, pin in (("i", "na0", "na2", "A1"), ("q", "na1", "na3", "A0")):
    for tag, node in (("a", a), ("b", b)):
        t = ch + tag
        C("rx", f"Cn{t}", node, "0", 1.8e-9)
        R("rx", f"Rf{t}", node, f"t{t}", 1200)
        C("rx", f"Cf{t}", node, f"t{t}", 680e-12)
        op("rx", f"tia{t}", "vb", node, f"t{t}")
    R("rx", f"Rd1{ch}", f"t{ch}a", f"dn{ch}", 3300)
    R("rx", f"Rd2{ch}", f"dn{ch}", f"do{ch}", 13300)
    C("rx", f"Cd2{ch}", f"dn{ch}", f"do{ch}", 27e-12)
    R("rx", f"Rd3{ch}", f"t{ch}b", f"dp{ch}", 3300)
    R("rx", f"Rd4{ch}", f"dp{ch}", "vm", 13300)
    C("rx", f"Cd4{ch}", f"dp{ch}", "vm", 27e-12)
    op("rx", f"dif{ch}", f"dp{ch}", f"dn{ch}", f"do{ch}")
    C("rx", f"Cac{ch}", f"do{ch}", f"ac{ch}", 22e-9)
    R("rx", f"Rac{ch}", f"ac{ch}", "vm", 10000)
    R("rx", f"Rpf{ch}", f"po{ch}", f"pn{ch}", 182000, tol=0.001, tc=25)
    R("rx", f"Rpg{ch}", f"pn{ch}", f"pg{ch}", 5760, tol=0.001, tc=25)
    op("rx", f"pga{ch}", f"ac{ch}", f"pn{ch}", f"po{ch}")
    X("rx", f"Bsg{ch} pg{ch} vm I = V(pg{ch},vm)*(V(gsel)>0.5 ? 1/{{ron_g}} : 5e-9)")
    R("rx", f"R1a{ch}", f"po{ch}", f"s1{ch}", 4700); R("rx", f"R2a{ch}", f"s1{ch}", f"s2{ch}", 4700)
    C("rx", f"C1a{ch}", f"s1{ch}", f"f1{ch}", 330e-12); C("rx", f"C2a{ch}", f"s2{ch}", "0", 270e-12)
    op("rx", f"ska{ch}", f"s2{ch}", f"f1{ch}", f"f1{ch}")
    R("rx", f"R1b{ch}", f"f1{ch}", f"s3{ch}", 4700); R("rx", f"R2b{ch}", f"s3{ch}", f"s4{ch}", 4700)
    C("rx", f"C1b{ch}", f"s3{ch}", f"f2{ch}", 910e-12); C("rx", f"C2b{ch}", f"s4{ch}", "0", 91e-12)
    op("rx", f"skb{ch}", f"s4{ch}", f"f2{ch}", f"f2{ch}")
    # output through a series FET (source at the Due pin): powered-off protection
    R("rx", f"Ro{ch}", f"f2{ch}", f"o{ch}", 1000)
    X("rx", f"Xqs{ch} o{ch} swg {pin} nsw")
    C("rx", f"Cpin{ch}", pin, "0", 470e-12)

# ---------------- transmit chain -----------------------------------------
for ch, dac, vp, vn in (("i", "DAC0", "v0", "v2"), ("q", "DAC1", "v1", "v3")):
    # DAC side resistances bound the current into an unpowered Due with any op-amp node at the rail
    R("tx", f"Ra{ch}", dac, f"p{ch}", 47000); R("tx", f"Rb{ch}", f"p{ch}", "0", 150000)
    R("tx", f"R2t{ch}", f"p{ch}", f"q{ch}", 33000)
    C("tx", f"C1t{ch}", f"p{ch}", f"u{ch}", 39e-12); C("tx", f"C2t{ch}", f"q{ch}", "0", 27e-12)
    X("tx", f"Cin{ch} q{ch} 0 4p")     # TLV9064 input capacitance, assumed (check)
    op("tx", f"txa{ch}", f"q{ch}", f"u{ch}", f"u{ch}")
    R("tx", f"R3t{ch}", f"u{ch}", f"m{ch}", 5600); R("tx", f"R4t{ch}", f"m{ch}", f"w{ch}", 5600)
    C("tx", f"C3t{ch}", f"m{ch}", f"y{ch}", 240e-12); C("tx", f"C4t{ch}", f"w{ch}", "0", 160e-12)
    op("tx", f"txb{ch}", f"w{ch}", f"fb{ch}", f"y{ch}")
    R("tx", f"Rk1{ch}", vp, f"fb{ch}", 5230); R("tx", f"Rk2{ch}", f"fb{ch}", "vb", 10000)
    C("tx", f"Ck{ch}", f"y{ch}", f"fb{ch}", 100e-12)
    R("tx", f"Ris{ch}p", f"y{ch}", vp, 47); C("tx", f"Ct{ch}p", vp, "0", 2.2e-9)
    R("tx", f"Ri{ch}", vp, f"iv{ch}", 4700); R("tx", f"Rfi{ch}", vn, f"iv{ch}", 4700)
    C("tx", f"Cfi{ch}", f"io{ch}", f"iv{ch}", 100e-12)
    op("tx", f"inv{ch}", "vb", f"iv{ch}", f"io{ch}")
    R("tx", f"Ris{ch}n", f"io{ch}", vn, 47); C("tx", f"Ct{ch}n", vn, "0", 2.2e-9)

# ---------------- references ---------------------------------------------
R("ref", "Rm1", "vr", "vmd", 10000); R("ref", "Rm2", "vmd", "0", 10000); C("ref", "Cm", "vmd", "0", 100e-9)
op("ref", "bufm", "vmd", "vm", "vm")
R("ref", "Rv1", "vr", "vbd", 16500); R("ref", "Rv2", "vbd", "0", 10000); C("ref", "Cv", "vbd", "0", 100e-9)
op("ref", "bufb", "vbd", "vb", "vb")
assert opcount[0] == 20, opcount

# ---------------- mixer legs ---------------------------------------------
YCH = {0: 1, 1: 3, 2: 2, 3: 0}      # LO quarter -> switch channel
for k in range(4):
    R("mix", f"Rlr{k}", f"lr{k}", f"na{k}", 43)
    R("mix", f"Rlt{k}", f"lt{k}", f"v{k}", 43)
    X("mix", f"Srx{k} FILT lr{k} gr{k} 0 swx")
    X("mix", f"Stx{k} FILT lt{k} gt{k} 0 swx")
    X("mix", f"Clr{k} lr{k} 0 {{cio_b}}")
    X("mix", f"Clt{k} lt{k} 0 {{cio_b}}")
X("mix", "Cio1 FILT 0 {cio_a}")
X("mix", "Cio2 FILT 0 {cio_a}")
R("mix", "Rfb", "FILT", "vb", 100000)

# ---------------- filters -------------------------------------------------
F = json.load(open("sim/filt2.json"))
BASIC = [10, 22, 47, 100, 220, 330]   # 220 pF is the one extended value here
COMBO = {}
for n in (1, 2, 3):
    for c in itertools.combinations_with_replacement(BASIC, n):
        COMBO.setdefault(sum(c), c)
JN = {"LOW": 0, "HIGH": 1, "BASE": 2}
def cg(sec, ref, a, b, val):
    for j, pf in enumerate(COMBO[int(round(val * 1e12))]):
        C(sec, f"{ref}{'abc'[j]}", a, f"{ref}{'abc'[j]}x", pf * 1e-12)
        X(sec, f"Ls{ref}{'abc'[j]} {ref}{'abc'[j]}x {b} {{esl}}")
def lg(sec, ref, a, b, val):
    n = val / 560e-9
    if abs(n - .5) < 1e-6: chain = [(a, b), (a, b)]
    else:
        nodes = [a] + [f"{ref}s{i}" for i in range(1, int(round(n)))] + [b]
        chain = list(zip(nodes, nodes[1:]))
    for i, (x, y) in enumerate(chain):
        r = f"L{ref}{i}"
        l = part(r, "L", "l", 560e-9, 532e-9, 588e-9, 200)
        for pn, nom, lo, hi in (("rdc_" + r.lower(), 1.9, 0.9, 1.9), ("q_" + r.lower(), 23, 23, 60)):
            params.append((pn, nom)); rows.append([r, PART["L"][0], pn, nom, lo, hi, 3900 if pn[0] == "r" else 0, "", "", ""])
        X(sec, f"{r} {x} {r}m {l}")
        X(sec, f"Rl{r} {r}m {y} {{rdc_{r.lower()}+6.283185307*l_{r.lower()}/(q_{r.lower()}*lo_per)}}")
        X(sec, f"Cp{r} {x} {y} 0.3p")
for n, p in F.items():
    t = n[0].lower() + ("s" if n == "BASE" else "")
    X("flt", f"Rj1{t} FILT {t}0 {{jumper=={JN[n]} ? 0.02 : 1e9}}")
    X("flt", f"Rj2{t} {t}4 ant {{jumper=={JN[n]} ? 0.02 : 1e9}}")
    cg("flt", f"Ca{t}", f"{t}0", f"{t}1", p[0]); lg("flt", f"1{t}", f"{t}1", "0", p[1])
    cg("flt", f"Cb{t}", f"{t}1", f"{t}2", p[2]); cg("flt", f"Cc{t}", f"{t}2", "0", p[3])
    lg("flt", f"2{t}", f"{t}2", f"{t}3", p[4]); cg("flt", f"Cd{t}", f"{t}2", f"{t}3", p[5])
    cg("flt", f"Ce{t}", f"{t}3", "0", p[6])
    lg("flt", f"3{t}", f"{t}3", f"{t}4", p[7]); cg("flt", f"Cg{t}", f"{t}3", f"{t}4", p[8])
    cg("flt", f"Ch{t}", f"{t}4", "0", p[9])
    for i in range(5): X("flt", f"Rdc{t}{i} {t}{i} 0 10meg")

# ---------------- port, detector, tone -------------------------------------
X("port", "Rtie RF_RX RF_TX 1m")
X("port", "Rtie2 RF_TX ant 1m")
X("port", "Dcl1 ant 0 d4148")
X("port", "Dcl2 0 ant d4148")
R("port", "Rant", "ant", "0", 100000)
C("det", "Cdet", "ant", "dx", 100e-12)
R("det", "Rdx", "dx", "detb", 100000)
R("det", "Rdb1", "vr", "detb", 12000); R("det", "Rdb2", "detb", "0", 1000); C("det", "Cdb", "detb", "0", 100e-9)
X("det", "Ddet dx dy d4148")
C("det", "Cdy", "dy", "0", 47e-12); R("det", "Rdy", "dy", "0", 47000)
R("det", "Rdo", "dy", "od", 1000)
X("det", "Xqdet od swg DET nsw")
C("det", "Cad", "DET", "0", 2.2e-9)
R("tone", "Rtt", "clktone", "tt", 47000); C("tone", "Ctt", "tt", "ant", 100e-12)

# ---------------- controls, supply, protection ----------------------------
# rail enable: CE high only with PWR_EN high AND PWR_OFF low; both are FET gates
R("sup", "Rpe", "PWR_EN", "0", 4700); R("sup", "Rpo", "PWR_OFF", "0", 1000000)
R("sup", "Rce", "V5", "ce", 10000); R("sup", "Rnx", "V5", "nx", 100000)
X("sup", "Xq1 nx PWR_EN 0 nfet"); X("sup", "Xq2 ce nx 0 nfet"); X("sup", "Xq3 ce PWR_OFF 0 nfet")
# digital controls: the Due drives a FET gate only (nothing on the shield can source current into a
# control pin); the FET pulls the shield node low, so each of these controls is inverted
for n_, node in (("RXEN", "rxen_n_s"), ("TXEN", "txen_n_s"), ("GAINL", "gain_s"), ("SCLN", "scl_s"), ("SDAN", "sda_s")):
    X("sup", f"Xq{n_} {node} {'sdag' if n_ == 'SDAN' else n_} 0 nfet")
    R("sup", "Rpu" + n_, "vr", node, 10000)
# D7 is the one control whose FET drain another chip drives (Si5351A ACK): series resistor against the
# Cgd spike into the pin
R("sup", "Rsda", "SDAN", "sdag", 4700)
# pull-downs at the Due pins: a released (floating) pin must not be driven below -0.3 V by the FETs' Cgd
# while the drains fall at shutdown
for n_ in ("RXEN", "TXEN", "GAINL", "SCLN", "SDAN"): R("sup", "Rpd" + n_, n_, "0", 47000)
# Due-pin switch gate node swg: high side from V5, on only while PWR_EN is high. With PWR_EN at 0 V
# (Due off) or below Vth(min) (reset) both FETs are off whatever V5 does, and Rswg holds the gates at 0 V.
# SDA is not read back: the Si5351A is written only (no Due input is driven by a switching node).
X("sup", "Xqdrv pg PWR_EN 0 nsw")
R("sup", "Rpg", "V5", "pg", 1500)
X("sup", "Xqp swd pg V5 psw")
# gate clamp: node cl follows the Due's D2 level plus about 0.8 V (one PNP Veb and one Schottky drop), so
# as the Due's 3.3 V falls no switch can hold a Due pin more than a diode drop above it. Rgg keeps the
# clamp's fast pull from coupling through the switches into the pins
R("sup", "Rgf", "swd", "cl", 680)
X("sup", "Dk1 cl ke dbat"); X("sup", "Qk 0 PWR_EN ke qpnp")
R("sup", "Rgg", "cl", "swg", 680)
R("sup", "Rswg", "cl", "0", 100000)
C("sup", "Csw", "swg", "0", 470e-12)     # holds the gates down against V5 edges
C("sup", "Crl", "vr", "0", 4.7e-6)
X("sup", "Ben enx 0 V = 0.5*(1+tanh((V(ce)-{en_th})/0.03))")
X("sup", "Braw raw 0 V = V(enx)*min(max(V(V5)-0.15,0),{vldo})")
# the regulator sources only: it never pulls the rail down (i_fixed, the load, does)
X("sup", "Bldo 0 vr I = max(V(raw)-V(vr),0)/2")
X("sup", "Biv5 V5 0 I = max(V(raw)-V(vr),0)/2 + {i_fixed}*min(max(V(vr)/3.0,0),1) + 1e-6*V(V5)")
X("sup", "Bgs gsel 0 V = (V(vr)>2 && V(gain_s)>0.5*V(vr)) ? 1 : 0")
X("sup", "Dfm 0 FILT desd")
# supply decoupling, one 100 nF per supply pin (parts Cdc1..10): Cdc1 at the regulator input
X("sup", "Cdc1 V5 0 {c_cdc}")
for i_ in range(2, 11): X("sup", f"Cdc{i_} vr 0 {{c_cdc}}")

# ---------------- IC figures ----------------------------------------------
for q, lst in quads.items():
    i = q[-1]
    ic(q, "C779410", 0.40, 0.40, 28185, [(f"gbw{i}", 10e6, 8e6, 12e6, 1000), (f"sr{i}", 6.5e6, 5e6, 8e6, 1000)] + lst)
timing = []
for h in ("r", "t"):
    for k in range(4):
        timing += [(f"ten_{h}{k}", 2.5e-9, 1e-9, 4e-9, 0), (f"tdis_{h}{k}", 3e-9, 1e-9, 5.5e-9, 0)]
ic("U_MIX", "C543079", 0.5591, 0.4699, 1986,
   [("ron", 7, 5, 15, 3000), ("cio_a", 20.5e-12, 15e-12, 22e-12, 0), ("cio_b", 5.5e-12, 4e-12, 6e-12, 0)] + timing)
ic("U_CLK", "C504891", 1.27, 1.27, 4000,
   [("duty0", 0.5, 0.45, 0.55, 0), ("duty1", 0.5, 0.45, 0.55, 0), ("skew", 0.0, -0.5e-9, 0.5e-9, 0)])
ic("Qsw1", "C20512", 0.0792, 0.0635, 59760, [("vth_sw", 0.75, 0.5, 1.0, 0)])
for i in range(2, 5):
    ic(f"Qsw{i}", "C20512", 0.0792, 0.0635, 59760, [])
ic("Qp", "C15127", 0.0795, 0.0795, 1211105, [("vth_p", 0.9, 0.5, 1.3, 0)])
ic("U_SW2", "C5647", 0.21, 0.21, 8000, [("ron_g", 200, 100, 350, 3000)])
ic("U_LDO", "C82942", 0.05, 0.05, 100000, [("vldo", 3.3, 3.234, 3.366, 100), ("en_th", 0.7, 0.3, 1.0, 0),
                                           ("i_fixed", 0.055, 0.04, 0.072, 0)])
ic("Qset", "C8545", 0.013, 0.012, 100000, [("vth_q", 1.6, 1.0, 2.5, 0)])
for i in range(2, 9):
    ic(f"Q{i}", "C8545", 0.013, 0.012, 100000, [])
ic("Dk1", "C37704", 0.0133, 0.0133, 275729, []); rows.append(["Qk", "C8542", "", "", "", "", "", 0.0144, 0.0144, 802783])
for d in ("Dcl1", "Dcl2", "Ddet"):
    ic(d, "C81598", 0.01, 0.01, 100000, [])
ic("Y1", "C20612972", 0.0662, 0.0662, 38578, [])   # 10 pF load: the Si5351A internal setting (register 183)
# crystal load: the Si5351A's internal 10 pF (register 183); no external capacitors fitted
for i in range(1, 11):       # supply decoupling, one per supply pin (not in the circuit model)
    ic(f"Cdc{i}", "unpicked-X7R0603", 0.005, 0.004, 100000, [])
X_cnt = None

params.append(("c_cdc", 1e-7))
# ---------------- write circuit.cir ---------------------------------------
models = """.model swx SW(VT=0.5 VH=0 RON={ron} ROFF=20meg)
.model dbat D(IS={is_bat} N=1.05 RS=2 CJO=10p)
.model qpnp PNP(IS={is_pnp} BF=100 CJE=20p CJC=10p)
.model d4148 D(IS=4n N=1.9 RS=0.6 CJO=2p TT=4n BV=100)
.model desd D(IS=1e-14 RS=10)"""
NFET = """.subckt nfet d g s
M1 d g s s mfet L=1u W=1u
Db s d dbody
Cg g s 30p
Cgd g d 5p
.ends nfet
.model mfet NMOS(LEVEL=1 VTO={vth_q} KP=0.3 RD=0.5)
.model dbody D(IS=1n N=1.5 RS=0.5 CJO=10p)
* DMG1012T (Diodes DS31783): Vth 0.5..1.0 V, Ciss 61 pF, Coss 9.7 pF, Crss 5.4 pF, IDSS 100 nA max
.subckt nsw d g s
M1 d g s s mnsw L=1u W=1u
Db s d dsw
Cg g s 55p
Cgd g d 5.4p
Blk d s I = 100n*tanh(V(d,s)/0.1)
.ends nsw
.model mnsw NMOS(LEVEL=1 VTO={vth_sw} KP=1 RD=0.3)
.model dsw D(IS=1n N=1.5 RS=0.5 CJO=4p)
* AO3401A (AOS): Vth -0.5..-1.3 V, Ciss 645 pF, Coss 80 pF, Crss 55 pF, IDSS 1 uA max at 25 C
.subckt psw d g s
M1 d g s s mpsw L=1u W=1u
Db d s dsw
Cg g s 590p
Cgd g d 55p
Cds d s 25p
Blk s d I = 1u*tanh(V(s,d)/0.1)
.ends psw
.model mpsw PMOS(LEVEL=1 VTO={-vth_p} KP=5 RD=0.05)"""
opa = """.subckt opa inp inn out vcc vos=0 gbw=10meg sr=6.5meg
* TLV9064 behaviour: offset, 10 nV/rtHz input noise (Rn), GBW, slew, rail clamp, 100 ohm Zo
Vos inp ia {vos}
Rn ia ib 6.04k
Ci ib 0 0.5p
B1 0 x I = {sr*1n}*tanh({6.283185307*gbw*1n/(sr*1n)}*(V(ib)-V(inn)))
Cc x 0 1n
Rdc x 0 {1e5/(6.283185307*gbw*1n)}
B2 x 0 I = 1*(max(V(x)-V(vcc),0) - max(-V(x),0))
E1 y 0 x 0 1
Ro y out 100
.ends opa"""
CTRL = ["PWR_EN", "RXEN", "TXEN", "GAINL", "SCLN", "SDAN", "PWR_OFF", "DET"]
def mixer_logic():
    L = ["* clock arrival: common 8 ns, plus duty-cycle error and CLK1-CLK0 skew",
         "Aclk [clk0 clk1] [d0 d1] adcclk",
         ".model adcclk adc_bridge(in_low=1.65 in_high=1.65 rise_delay=0.1n fall_delay=0.1n)",
         "Ab0 d0 s0 buf0", "Ab1 d1 s1 buf1",
         ".model buf0 d_buffer(rise_delay={8n} fall_delay={8n+(duty0-0.5)*lo_per} inertial_delay=false)",
         ".model buf1 d_buffer(rise_delay={8n+skew} fall_delay={8n+skew+(duty1-0.5)*lo_per} inertial_delay=false)",
         "Ai0 s0 s0n inv", "Ai1 s1 s1n inv", ".model inv d_inverter(rise_delay=1p fall_delay=1p)",
         "Berx erx 0 V = (V(vr)>2 && V(rxen_n_s)<1.4) ? 3.3 : 0",
         "Betx etx 0 V = (V(vr)>2 && V(txen_n_s)<1.4) ? 3.3 : 0",
         "Aen [erx etx] [er et] adcen", ".model adcen adc_bridge(in_low=1.4 in_high=1.4)"]
    code = {0: ("s0", "s1n"), 1: ("s0", "s1"), 2: ("s0n", "s1"), 3: ("s0n", "s1n")}
    for h, en in (("r", "er"), ("t", "et")):
        for k in range(4):
            a, b = code[k]
            L.append(f"Ag{h}{k} [{a} {b} {en}] c{h}{k} and{h}{k}")
            L.append(f".model and{h}{k} d_and(rise_delay={{ten_{h}{k}}} fall_delay={{tdis_{h}{k}}})")
        L.append(f"Adac{h} [c{h}0 c{h}1 c{h}2 c{h}3] [g{h}0 g{h}1 g{h}2 g{h}3] dacg")
    L.append(".model dacg dac_bridge(out_low=0 out_high=1 t_rise=0.3n t_fall=0.3n)")
    L += ["Rck0 clk0 0 100k", "Rck1 clk1 0 100k", "Rckt clktone 0 100k"]
    return L

def plist():
    return [f".param {n}={v:.10g}" for n, v in params] + [".param esl=0.8n", ".param is_bat=4.5e-8 is_pnp=2e-14"]
os.makedirs(D + "/models", exist_ok=True)
with open(D + "/circuit.cir", "w") as f:
    f.write("* SDR shield, design A. Generated by sim/gen.py. drive.py supplies jumper, lo_per, sources.\n")
    f.write(".global clk0 clk1 clktone\n" + "\n".join(plist()) + "\n")
    f.write(".subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND " + " ".join(CTRL) + "\n")
    f.write("Rgnd GND 0 1m\n")
    f.write("\n".join(t for _, t in body) + "\n")
    f.write("\n".join(mixer_logic()) + "\n")
    f.write(models + "\n.ends sdr\n" + opa + "\n" + NFET + "\n")

# transmit-only copy for faster transient runs: receive chain (disabled in transmit) left out
tx_txt=open(D + "/circuit.cir").read()
drop={t for s_,t in body if s_=="rx"}
open("sim/circuit_tx.cir","w").write("\n".join(l for l in tx_txt.split("\n") if l not in drop))
# ---------------- noise.cir ------------------------------------------------
# filter and mixer input evaluated at the carrier: complex ladder walked from the mixer to the port
def noise_filter():
    L, state = [], {"n": 0}
    def new(re, im):
        state["n"] += 1; n = state["n"]
        L.append(f".param zr{n}={{{re}}}"); L.append(f".param zi{n}={{{im}}}")
        return (f"zr{n}", f"zi{n}")
    mul = lambda a, b: new(f"{a[0]}*{b[0]}-{a[1]}*{b[1]}", f"{a[0]}*{b[1]}+{a[1]}*{b[0]}")
    add = lambda a, b: new(f"{a[0]}+{b[0]}", f"{a[1]}+{b[1]}")
    inv = lambda a: new(f"{a[0]}/({a[0]}*{a[0]}+{a[1]}*{a[1]})", f"-({a[1]})/({a[0]}*{a[0]}+{a[1]}*{a[1]})")
    L.append(".param w={6.283185307*carrier}")
    res = {}
    for n, p in F.items():
        t = n[0].lower() + ("s" if n == "BASE" else "")
        def capz(ref, val):
            ys = None
            for j, _ in enumerate(COMBO[int(round(val * 1e12))]):
                c = f"c_{ref}{'abc'[j]}".lower()
                z = new("0", f"w*esl-1/(w*{c})"); y = inv(z)
                ys = y if ys is None else add(ys, y)
            return ys
        def indz(ref, val):
            k = val / 560e-9
            names = [f"L{ref}{i}".lower() for i in range(2 if abs(k - .5) < 1e-6 else int(round(k)))]
            zs = []
            for r in names:
                z = new(f"rdc_{r}+w*l_{r}/q_{r}", f"w*l_{r}")
                zs.append(z)
            if abs(k - .5) < 1e-6:
                return inv(add(inv(zs[0]), inv(zs[1])))
            out = zs[0]
            for z in zs[1:]: out = add(out, z)
            return out
        # start at mixer: V=1, I = load admittance (leg+ron, two switch capacitances)
        V = new("1", "0"); I = new("1/(r_rlr0+r_rlr0b+ron)", "w*(2*cio_a)")
        def ser(z):
            nonlocal V, I
            V = add(V, mul(I, z))
        def sh(y):
            nonlocal V, I
            I = add(I, mul(V, y))
        ser(inv(capz(f"Ca{t}", p[0]))); sh(inv(indz(f"1{t}", p[1]))); ser(inv(capz(f"Cb{t}", p[2])))
        sh(capz(f"Cc{t}", p[3])); ser(inv(add(inv(indz(f"2{t}", p[4])), capz(f"Cd{t}", p[5]))))
        sh(capz(f"Ce{t}", p[6])); ser(inv(add(inv(indz(f"3{t}", p[7])), capz(f"Cg{t}", p[8]))))
        sh(capz(f"Ch{t}", p[9]))
        half = new("0.5", "0")
        Vs = add(mul(V, half), mul(I, new("25", "0")))   # Vm = Vsource/2 per volt at the mixer
        L.append(f".param tv_{n.lower()}={{1/sqrt({Vs[0]}*{Vs[0]}+{Vs[1]}*{Vs[1]})}}")
    L.append(".param tmix={jumper==0 ? tv_low : (jumper==1 ? tv_high : tv_base)}")
    return L
with open(D + "/noise.cir", "w") as f:
    f.write("* Receive path, linear. Filter and mixer input are evaluated at .param carrier.\n")
    f.write(".param jumper=0 carrier=13.56e6\n" + "\n".join(plist()) + "\n")
    f.write("\n".join(noise_filter()) + "\n")
    f.write("""* mixer: baseband current 0.45*v(FILT)/(leg+ron), split +-0.225 to opposite nodes
* folding of noise from odd LO harmonics: extra current noise in_mix at each node (see models/README.md)
.param rnode={4*(r_rlr0+r_rlr0b+ron+50)} mixfold=1.5
.param in_mix={sqrt(1.6568e-20*(mixfold-1)/rnode)}
""")
    f.write(".subckt sdr_noise RF_RX A1 A0 V5 GND " + " ".join(CTRL) + "\n")
    f.write("Rgnd GND 0 1m\nRin RF_RX 0 50\n")
    for k, s in enumerate((1, 1, -1, -1)):
        f.write(f"Gm{k} 0 na{k} RF_RX 0 {{{s}*0.225*tmix/(r_rlr{k}+r_rlr{k}b+ron)}}\n")
        f.write(f"Rnd{k} na{k} vb {{rnode}} noisy=1\n")
        f.write(f"Rnz{k} nz{k} 0 1\nGnz{k} 0 na{k} nz{k} 0 {{in_mix/1.2872e-10}}\n")
    f.write("\n".join(t for s, t in body if s in ("rx", "ref", "sup")) + "\n")
    f.write("\n".join(l for l in models.split("\n") if "swx" not in l) + "\n.ends sdr_noise\n" + opa + "\n" + NFET + "\n")

# ---------------- tables -----------------------------------------------------
if os.path.exists(D + "/bom_jlc.csv"):      # part numbers, unit prices and stock from sim/price.py
    import csv as _csv
    bom = {ref: o for o in _csv.DictReader(open(D + "/bom_jlc.csv")) for ref in o["refs"].split()}
    for r in rows:
        if r[7] != "" and r[0] in bom:
            o = bom[r[0]]; r[1], r[7], r[8], r[9] = o["part"], float(o["unit5"]), float(o["unit20"]), int(o["stock"])
        elif r[0] in bom: r[1] = bom[r[0]]["part"]
with open(D + "/parts.csv", "w") as f:
    f.write("ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock\n")
    for r in rows:
        f.write(",".join("" if v == "" else (f"{v:.10g}" if isinstance(v, float) else str(v)) for v in r) + "\n")
PINS = {"PWR_EN": ("D2","PWML0.3","out"), "RXEN": ("D3","PWML0.4","out"), "TXEN": ("D4","PWML0.5","out"),
        "GAINL": ("D5","PWML0.6","out"), "SCLN": ("D6","PWML0.7","out"), "SDAN": ("D7","PWML0.8","out"),
        "PWR_OFF": ("D8","PWMH0.1","out"), "DET": ("A2","ADCL0.3","in")}
open(D + "/header.csv", "w").write("net,due_pin,header_pad,direction\n" + "".join(
    ",".join((n,) + PINS[n]) + "\n" for n in CTRL))     # same order as the netlist ports
json.dump({"tx_amplitude_v": 0.9, "antenna_ports": 1, "filter_13p56": "LOW", "filter_6p765": "BASE"},
          open(D + "/design.json", "w"))
q = "SN74CBTLV3253 SCDS039K p.6 ten/tdis (S) 4/5.5 ns: 1/(2 x 5.5 ns)"
open(D + "/clocks.csv", "w").write("net,ref,freq_hz,rated_min_hz,rated_max_hz,source\n" + "".join(f"{a},{b},{c},{d},{e},{g}\n" for a,b,c,d,e,g in (
 ("CLK0","U_MIX.S0",29700000,0,90900000,q), ("CLK1","U_MIX.S1",29700000,0,90900000,q),
 ("XTAL","U_CLK.XA",25000000,25000000,27000000,"Si5351A/B/C-B rev 1.3 Table 6"),
 ("RXEN","Q_RXEN.gate (U_MIX.1OE)",0,0,1000000,"2N7002 (check)"),
 ("TXEN","Q_TXEN.gate (U_MIX.2OE)",0,0,1000000,"2N7002 (check)"),
 ("GAINL","Q_GAIN.gate (U_SW2.S)",0,0,1000000,"2N7002 (check)"),
 ("PWR_EN","Qsw4.gate (switch driver)",0,0,1000,"DMG1012T DS31783 (check: no frequency rating)"),
 ("SWG","Qsw1-3.gate",0,0,1000,"DMG1012T DS31783 (check: no frequency rating)"),
 ("PWR_EN","Qk.base (gate clamp)",0,0,1000000,"SS8550: static level (check: no rating read)"),
 ("PWR_EN","Qset.gate",0,0,1000000,"2N7002 (check)"),
 ("PWR_OFF","Q3.gate",0,0,1000000,"2N7002 (check)"),
 ("CE","U_LDO.CE",0,0,1000,"ME6211 datasheet (check)"),
 ("SCLN","Q_SCL.gate (U_CLK.SCL)",100000,0,400000,"Si5351A/B/C-B rev 1.3 I2C timing; FET (check)"),
 ("SDAN","Q_SDA.gate (U_CLK.SDA)",100000,0,400000,"Si5351A/B/C-B rev 1.3 I2C timing; FET (check)"))))
total = sum(float(r[7]) for r in rows if r[7] != "")
total20 = sum(float(r[8]) for r in rows if r[8] != "")
n = sum(1 for r in rows if r[7] != "")
print("parts", n, "rows", len(rows), "sum5 %.3f sum20 %.3f" % (total, total20),
      "L count", sum(1 for r in rows if r[1] == "C139264" and r[7] != ""))
json.dump({"p5": total, "p20": total20, "n": n}, open("sim/total.json", "w"))
