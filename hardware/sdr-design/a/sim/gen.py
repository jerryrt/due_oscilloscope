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
CSPLIT = {200: (100, 100), 160: (100, 30, 30), 240: (220, 20), 270: (100, 100, 68), 39: (27, 12), 91: (47, 22, 22),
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
F = {"BASE": [3.2e-10, 1.12e-06, 2.52e-10, 4.7e-11, 1.12e-06, 1.16e-10, 5.72e-10, 1.12e-06, 4.3999999999999997e-11, 3.14e-10], "LOW": [2e-10, 1.12e-06, 3.4e-10, 1.6899999999999999e-10, 5.6e-07, 2.1999999999999998e-11, 3.2e-10, 2.8e-07, 1.41e-10, 2.47e-10], "HIGH": [3.4e-10, 5.6e-07, 3.3e-10, 6.7e-11, 2.8e-07, 3.2e-11, 1.6899999999999999e-10, 2.8e-07, 2.1999999999999998e-11, 1.1e-10]}   # from sim/filt2.py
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
# RX / TX / gain: U_LOG (74HC14, Schmitt inputs) reads each Due line once; everything after it is rail-valid. A mixer
# enable (active low) is the diode-OR of two inverter outputs with a pull-down:
#   rxen_n_s = not RX or TX      txen_n_s = not TX or RX
# so for any voltage on D3 / D4 and any threshold at most one enable is low. 4.7 k in series bounds the current into
# U_LOG's input clamp if a line is high while the rail is off
for n_ in ("RXEN", "TXEN", "GAINL"): R("sup", "Rs" + n_, n_, "in" + n_.lower(), 4700)
for n_, inp, out, vt in (("r1", "inrxen", "rxb", "{vt_r}"), ("r2", "rxb", "rbuf", "1.5"), ("t1", "intxen", "txb", "{vt_t}"),
                         ("t2", "txb", "tbuf", "1.5"), ("g1", "ingainl", "gdrv", "{vt_g}")):
    X("sup", f"Xlog{n_} {inp} {out} vr inv vt={vt}")
for ref, a_, k_ in (("Drxa", "rxb", "rxen_n_s"), ("Drxb", "tbuf", "rxen_n_s"), ("Dtxa", "txb", "txen_n_s"),
                    ("Dtxb", "rbuf", "txen_n_s")):     # each pair is one BAT54C
    X("sup", f"{ref} {a_} {k_} dbat")
R("sup", "Rrxn", "rxen_n_s", "0", 4700); R("sup", "Rtxn", "txen_n_s", "0", 4700)
R("sup", "Rgs", "gdrv", "gain_s", 1000)
# I2C, the standard open-drain bus (step 21): D6 and D7 drive the gates of two DMG1012T (Q7 SCL, Q8 SDA), whose drains are the clock
# chip's SCL and SDA; each line has a 1.2 k pull-up to the switched rail vr (Si5351 Table 20: external pull-ups, 1 k or more). A high on the
# Due pin pulls the line low, so D6 and D7 are inverted (low = line released). The Due never reads SDA; the device's ACK pulls it low
# against 1.2 k (2.5 mA at most, inside the 3 mA of Table 9). The gates carry no current, so an unpowered shield costs the Due pins nothing.
X("sup", "XqSCLN scl_s SCLN 0 nfet")
X("sup", "XqSDAN sda_s SDAN 0 nfet")
R("sup", "RpuSCLN", "vr", "scl_s", 1200)
R("sup", "RpuSDAN", "vr", "sda_s", 1200)
# bus capacitance at the clock chip's pins: 4 pF each (Si5351 Table 9) plus track and pad; 100 pF is the design figure
X("sup", "Cbus1 scl_s 0 100p")
X("sup", "Cbus2 sda_s 0 100p")
# pull-downs at the Due pins: a released (floating) pin must not be driven below -0.3 V by the FETs' Cgd
# while the drains fall at shutdown
for n_ in ("RXEN", "TXEN", "GAINL", "SCLN", "SDAN"): R("sup", "Rpd" + n_, n_, "0", 4700)
# Due-pin switch gate node swg: high side from V5, on only while PWR_EN is high. With PWR_EN at 0 V
# (Due off) or below Vth(min) (reset) both FETs are off whatever V5 does, and Rswg holds the gates at 0 V.
# SDA is not read back: the Si5351A is written only (no Due input is driven by a switching node).
X("sup", "Xqdrv pg PWR_EN 0 nsw")
R("sup", "Rpg", "V5", "pg", 1500)
X("sup", "Xqp swd pg V5 psw")
# gate clamp: node cl follows the Due's D2 level plus about 0.8 V (one PNP Veb and one Schottky drop; a 1N4148W more was tried in step 21 and
# withdrawn: the switches then conduct with D2 low and PR-1 fails), so
# as the Due's 3.3 V falls no switch can hold a Due pin more than a diode drop above it. Rgg keeps the
# clamp's fast pull from coupling through the switches into the pins
R("sup", "Rgf", "swd", "cl", 680)
X("sup", "Dk1 cl ke dbat"); X("sup", "Qk 0 PWR_EN ke qpnp")
R("sup", "Rgg", "cl", "swg", 680)
R("sup", "Rswg", "cl", "0", 100000)
# PWR_OFF: the falling drain of Q3 (CE) couples through its gate-drain capacitance into the released pin; 200 pF keeps
# that to about -0.1 V (the capacitive divider 5.4 : 55 + 200 pF) instead of -0.47 V
C("sup", "Cpo", "PWR_OFF", "0", 200e-12)
C("sup", "Csw", "swg", "0", 470e-12)     # holds the gates down against V5 edges
C("sup", "Crl", "vr", "0", 4.7e-6)
# LR-9: each static switch line has its RC at the switch pin (the 10 k pull-up and this capacitor)
C("sup", "Crxs", "rxen_n_s", "0", 220e-12)
C("sup", "Ctxs", "txen_n_s", "0", 220e-12)
C("sup", "Cgns", "gain_s", "0", 22e-12)
X("sup", "Ben enx 0 V = 0.5*(1+tanh((V(ce)-{en_th})/0.03))")
X("sup", "Braw raw 0 V = V(enx)*min(max(V(V5)-0.15,0),{vldo})")
# the regulator sources only: it never pulls the rail down (i_fixed, the load, does)
X("sup", "Bldo 0 vr I = max(V(raw)-V(vr),0)/2")
X("sup", "Biv5 V5 0 I = max(V(raw)-V(vr),0)/2 + {i_fixed}*min(max(V(vr)/3.0,0),1) + 1e-6*V(V5)")
X("sup", "Bgs gsel 0 V = (V(vr)>2 && V(gain_s)>0.5*V(vr)) ? 1 : 0")
X("sup", "Dfm 0 FILT desd")
# supply decoupling, one 100 nF per supply pin (parts Cdc1..12): Cdc1 at the regulator input
X("sup", "Cdc1 V5 0 {c_cdc}")
for i_ in range(2, 12): X("sup", f"Cdc{i_} vr 0 {{c_cdc}}")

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
ic("Qset", "C20512", 0.0785, 0.0785, 59760, [("vth_q", 0.75, 0.5, 1.0, 0)])
for i in (2, 3, 7, 8):
    ic(f"Q{i}", "C20512", 0.0785, 0.0785, 59760, [])
# 74HC14 input thresholds at 3.3 V, interpolated between the sheet's 2.0 and 4.5 V rows: VT- min 0.61, VT+ max 2.36
ic("U_LOG", "C5605", 0.074, 0.074, 300000, [("vt_r", 1.5, 0.61, 2.36, 0), ("vt_t", 1.5, 0.61, 2.36, 0), ("vt_g", 1.5, 0.61, 2.36, 0)])
ic("Dk1", "C37704", 0.0133, 0.0133, 275669, []); rows.append(["Qk", "C8542", "", "", "", "", "", 0.0144, 0.0144, 802783])
for d in ("Drx", "Dtx"):
    ic(d, "C37704", 0.0133, 0.0133, 275729, [])
for d in ("Dcl1", "Dcl2", "Ddet"):
    ic(d, "C81598", 0.01, 0.01, 100000, [])
ic("Y1", "C5241163", 0.1323, 0.1323, 7063, [])   # Hosonic 25 MHz, 10 pF, +-10 ppm, +-10 ppm -20..70 C
for i in range(1, 12):       # supply decoupling, one per supply pin (not in the circuit model)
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
Cg g s 55p
Cgd g d 5.4p
Blk d s I = 100n*tanh(V(d,s)/0.1)
.ends nfet
.model mfet NMOS(LEVEL=1 VTO={vth_q} KP=1 RD=0.3)
.model dbody D(IS=1n N=1.5 RS=0.5 CJO=10p)
* one 74HC14 inverter: Schmitt input (one threshold here, the sheet's band is the parameter), 100 ohm output,
* input clamps to both rails
.subckt inv a y vcc vt=1.5
Ci a 0 3.5p
Dh a vcc dhc
Dl 0 a dhc
Bo o 0 V = V(vcc)*0.5*(1-tanh((V(a)-{vt})/0.02))
Ro o y 100
.ends inv
.model dhc D(IS=1e-12 RS=10)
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
CLOCK_ROWS = [
    ('clk0', 'U_MIX.S0', 29700000.1703, 0, 81800000, 'SN74CBTLV3253 SCDS039K sec 5.7 p6: select enable/disable ten/tdis (S) maxima 4/5.5 ns, so a 45-55 % duty needs 0.45 x period at least 5.5 ns = 81.8 MHz per pin; DC is allowed (the pin is DC in idle and in reset, 0 Hz, whatever lo_hz says); 29,700,000.1703 Hz is the active frequency at the 29.7 MHz carrier (receive and transmit); the sheet gives the output edge only at 5 pF (1.5 ns 20-80 %, Si5351 Table 7 p10) and the simulation uses 1.7 ns 0-100 %; CK-1 rests on the sheet maxima (select time 5.5 ns against a 15.15 ns shortest phase; Si5351 2.5 kHz to 200 MHz, 15 pF load maximum) and not on the load or the edge; the layout budget (10 pF per CLK0 or CLK1 net, 6 pF of it an assumed select-pin Ci, twice the TI typical 3 pF; Ci over 11 pF would exceed the 15 pF) is an engineering margin outside CK-1'),
    ('clk1', 'U_MIX.S1', 29700000.1703, 0, 81800000, 'SN74CBTLV3253 SCDS039K sec 5.7 p6: select enable/disable ten/tdis (S) maxima 4/5.5 ns, so a 45-55 % duty needs 0.45 x period at least 5.5 ns = 81.8 MHz per pin; DC is allowed (the pin is DC in idle and in reset, 0 Hz, whatever lo_hz says); 29,700,000.1703 Hz is the active frequency at the 29.7 MHz carrier (receive and transmit); the sheet gives the output edge only at 5 pF (1.5 ns 20-80 %, Si5351 Table 7 p10) and the simulation uses 1.7 ns 0-100 %; CK-1 rests on the sheet maxima (select time 5.5 ns against a 15.15 ns shortest phase; Si5351 2.5 kHz to 200 MHz, 15 pF load maximum) and not on the load or the edge; the layout budget (10 pF per CLK0 or CLK1 net, 6 pF of it an assumed select-pin Ci, twice the TI typical 3 pF; Ci over 11 pF would exceed the 15 pF) is an engineering margin outside CK-1'),
    ('XA/XB', 'U_CLK.XA/XB', 25000000, 25000000, 27000000, 'crystal Y1; Si5351 rev 1.3 Table 8 p11: 25 or 27 MHz (two choices, not a range); crystal load and ESR also Table 8; the crystal is 25 MHz nominal while the chip is powered (0 Hz unpowered), a discrete 25 or 27 MHz part, and its error is the trim of RX-9'),
    ('scl_s', 'U_CLK.SCL', 50000, 0, 100000, 'Si5351 rev 1.3 Table 9 p11 standard mode 100 kbps: 0-100 kHz; used 50 kHz at most, only while configuring; open-drain Q7 with a 1.2 k pull-up (Table 20 asks 1 k or more); bus 100 pF design, 250 pF at most (see results.md)'),
    ('sda_s', 'U_CLK.SDA', 25000, 0, 50000, 'Si5351 rev 1.3 Table 9 p11 standard mode 100 kbps = 50 kHz alternating data at most; used 25 kHz (50 kbit/s) at most, only while configuring; open-drain Q8 with a 1.2 k pull-up; the device pulls it low for the ACK'),
    ('clktone', 'Rtt.1 (U_CLK.CLK2 through 47 k, passive load)', 29710000.136, 0, 200000000, 'Si5351 rev 1.3 Tables 6-9 and 20: CLK2 active 2.5 kHz to 200 MHz; the output is DC (off) in normal operation and drives only passives (47 k Rtt); it is on at 29,710,000.136 Hz in calibration (LO + 10 kHz at 29.7 MHz, ppm 0), 29,730,000.068 Hz in the start-up check (LO + 30 kHz) and at LO + 31 to 37 kHz in the tune check (29,731,000 to 29,737,000 Hz at 29.7 MHz; at 6.765 and 13.56 MHz the same offsets with the divider of calib.tone_div, and the frequency at the carrier own LO); load 15 pF maximum, Table 7 p10; layout budget at most 5 pF on the chip side of Rtt (an engineering margin, CK-1 does not depend on it) with the 47 k path continuing through Ctt to the antenna node; page numbers for Table 20 were not recorded (check)'),
    ('SCLN', 'Q7.G', 50000, 0, 100000, 'Rated by the bus, not by the FET: Si5351 Table 9 standard mode SCL 100 kHz maximum (the line Q7 pulls low); DMG1012T (DS31783 p2) gives VGS +-6 V and a typical Ciss (60.67 pF) and typical switching delays only, no maximum, so no FET rating is derived from the sheet; the FET is shown not to limit the bus: sim/i2c.py meets every UM10204 standard-mode limit with the gate capacitance at 10 times the model 55 pF (I2C_CG=550) and fails only at 100 times, so the rating holds if Ciss is under 550 pF, an own assumption (no sheet maximum); used 50 kHz at most; derived timing limits in results.md'),
    ('SDAN', 'Q8.G', 25000, 0, 100000, 'As SCLN: rated by the bus, Si5351 Table 9 standard mode 100 kHz (a 100 kbit/s stream alternates at 50 kHz at most; 100 kHz is the conservative figure), no FET rating from the sheet, the same Ciss sweep; 25 kHz alternating data at most used'),
    ('rxen_n_s', 'U_MIX.1OE', 0, 0, 0, 'SCDS039K p4 logic input; static: changes only at a mode change; BAT54C-driven high through the inverter in tens of ns, 4.7 k low: falls under 0.8 V in 2.02 us by the discharge alone (4.7 k +1 %, 300 pF at most, from 3.3 V) and 2.4 us with the two logic stages; the firmware leaves both commands low for 10 us'),
    ('txen_n_s', 'U_MIX.2OE', 0, 0, 0, 'SCDS039K p4 logic input; static: changes only at a mode change; BAT54C-driven high through the inverter in tens of ns, 4.7 k low: falls under 0.8 V in 2.02 us by the discharge alone (4.7 k +1 %, 300 pF at most, from 3.3 V) and 2.4 us with the two logic stages; the firmware leaves both commands low for 10 us'),
    ('gain_s', 'U_SW2.S1', 0, 0, 0, '74HC4053 sheet p6; static: changes only at a mode change; gate-drive edge at 3.234 V: (1.01 k + 0.66 k, the 74HC14 output at 3.3 V) x 100 pF x 2.197 / (0.8 x 3.234 V) = 0.142 us/V, which is above the sheet figure of 0.139 us/V at 4.5 V (the tightest row); the sheet has no row at 3.3 V (check: its limit at a lower supply is looser, but that is not established here), so the 100 pF is a layout ceiling and the extracted gain_s (pins included) must be lower where it can be made so, and both edges are read at the pin in bench 8; the signal path is then given 10 ms'),
    ('gain_s', 'U_SW2.S2', 0, 0, 0, '74HC4053 sheet p6; static: changes only at a mode change; as S1'),
    ('GND', 'U_SW2.S3', 0, 0, 0, 'tied to GND'),
    ('GND', 'U_SW2.E', 0, 0, 0, 'tied to GND'),
    ('RXEN', 'U_LOG.1A', 0, 0, 0, '74HC14 sheet (C5605); the Due control RXEN (header net) reaches U_LOG.1A through RsRXEN 4.7 k as net inrxen, with RpdRXEN 4.7 k to ground; Schmitt input, no edge limit; static: changes only at a mode change'),
    ('TXEN', 'U_LOG.3A', 0, 0, 0, '74HC14 sheet (C5605); the Due control TXEN (header net) reaches U_LOG.3A through RsTXEN 4.7 k as net intxen, with RpdTXEN 4.7 k to ground; Schmitt input, no edge limit; static: changes only at a mode change'),
    ('GAINL', 'U_LOG.5A', 0, 0, 0, '74HC14 sheet (C5605); the Due control GAINL (header net) reaches U_LOG.5A through RsGAINL 4.7 k as net ingainl, with RpdGAINL 4.7 k to ground; Schmitt input, no edge limit; static: changes only at a mode change'),
    ('inrxen', 'U_LOG.1A', 0, 0, 0, '74HC14 sheet (C5605); Schmitt input, no edge limit; static: changes only at a mode change'),
    ('rxb', 'U_LOG.2A', 0, 0, 0, '74HC14; static: changes only at a mode change'),
    ('intxen', 'U_LOG.3A', 0, 0, 0, '74HC14; static: changes only at a mode change'),
    ('txb', 'U_LOG.4A', 0, 0, 0, '74HC14; static: changes only at a mode change'),
    ('ingainl', 'U_LOG.5A', 0, 0, 0, '74HC14; static: changes only at a mode change'),
    ('GND', 'U_LOG.6A', 0, 0, 0, 'tied to GND'),
    ('PWR_OFF', 'Q3.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V; on-resistance stated at 1.8 and 2.5 V); static: changes only at a mode change; driven 1 us; released (Due pin high-Z): 1 M x (200 pF Cpo + about 60 pF) falls from 3.3 V to 0.5 V in 0.49 ms, the rail staying off that much longer; no pull-down on the other side of the release'),
    ('PWR_EN', 'Qset.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V; on-resistance stated at 1.8 and 2.5 V); static: changes only at a mode change; Due output: at level in 1 us'),
    ('PWR_EN', 'Qsw4.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V); static: changes only at a mode change; Due output: at level in 1 us'),
    ('PWR_EN', 'Qk.B', 0, 0, 0, 'SS8550 (C8542 sheet p1: VEBO -5 V); static: changes only at a mode change; Due output: at level in 1 us'),
    ('nx', 'Q2.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V; on-resistance stated at 1.8 and 2.5 V); static: changes only at a mode change; 100 k x 80 pF: below 0.5 V in 20 us'),
    ('swg', 'Qsw1.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V); static: changes only at a mode change; off below 0.5 V in 0.4 ms (100 k x 0.66 nF); on in 5 us'),
    ('swg', 'Qsw2.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V); static: changes only at a mode change; off below 0.5 V in 0.4 ms (100 k x 0.66 nF); on in 5 us'),
    ('swg', 'Qsw3.G', 0, 0, 0, 'DMG1012T (DS31783 p2: VGS +-6 V); static: changes only at a mode change; off below 0.5 V in 0.4 ms (100 k x 0.66 nF); on in 5 us'),
    ('pg', 'Qp.G', 0, 0, 0, 'AO3401A (C15127 sheet p1: VGS +-12 V); static: changes only at a mode change; 1.5 k x 0.66 nF: at level in 5 us'),
    ('ce', 'U_LDO.CE', 0, 0, 0, 'ME6211 (C82942 sheet p5: -0.3 V to VIN+0.3; high 1.0 V; low 0.5 V); static: changes only at a mode change; 10 k x 55 pF: past its threshold in 2 us'),
    ]
import csv as _csv
with open(D + "/clocks.csv", "w", newline="") as _f:      # the sources contain commas: every field is quoted as csv needs (a plain join gave 7 to 14 fields on 12 rows)
    _w = _csv.writer(_f, lineterminator="\n"); _w.writerow(("net", "ref", "freq_hz", "rated_min_hz", "rated_max_hz", "source")); _w.writerows(CLOCK_ROWS)
total = sum(float(r[7]) for r in rows if r[7] != "")
total20 = sum(float(r[8]) for r in rows if r[8] != "")
n = sum(1 for r in rows if r[7] != "")
print("parts", n, "rows", len(rows), "sum5 %.3f sum20 %.3f" % (total, total20),
      "L count", sum(1 for r in rows if r[1] == "C139264" and r[7] != ""))
json.dump({"p5": total, "p20": total20, "n": n}, open("sim/total.json", "w"))
