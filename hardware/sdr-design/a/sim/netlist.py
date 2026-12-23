# delivery/netlist.csv: every placed part and connector, pin by pin, from delivery/circuit.cir and parts.csv.
# Model-only elements (parasitics, strays) are folded away. Fails if a placed part has no pins.
import csv, re, collections
cir = open("delivery/circuit.cir").read()
body = cir[cir.index(".subckt sdr"):cir.index(".ends sdr")].splitlines()[1:]
el = {l.split()[0]: l.split()[1:] for l in body if l and l[0] not in "*."}
parts = {}
for r in csv.DictReader(open("delivery/parts.csv")): parts.setdefault(r["ref"], (r["distributor_no"], []))[1].append(r["param"])
model = {o["part"]: o["model"] for o in csv.DictReader(open("delivery/bom_jlc.csv"))}
def net(n): return "GND" if n == "0" else n
def far(prefix, name, node):
    """the node past a part's series parasitic"""
    a = el.get(prefix + name)
    if not a: return node
    return a[1] if a[0] == node else node
rows = []
def add(ref, part, package, pins):   # pins = [(number, name, net)]
    for no, nm, n in pins: rows.append([ref, part, model.get(part, ""), package, no, nm, net(n) if n else f"NC_{ref}_{no}"])
def sot(ref, part, pkg, names, nets): add(ref, part, pkg, [(i + 1, nm, n) for i, (nm, n) in enumerate(zip(names, nets))])
nfets = {"Qset": "Xq1", "Q2": "Xq2", "Q3": "Xq3", "Q7": "XqSCLN", "Q8": "XqSDAN"}
dmg = {"Qsw1": "Xqsi", "Qsw2": "Xqsq", "Qsw3": "Xqdet", "Qsw4": "Xqdrv"}
done = set()
for ref, (part, plist) in parts.items():
    if ref[0] in "RCL" and ref in el and not ref.startswith("Cdc"):
        a, b = el[ref][:2]
        if ref[0] == "C": b = far("Ls", ref, b)
        if ref[0] == "L": b = far("Rl", ref, b)
        add(ref, part, "0805" if ref[0] == "L" else "0603", [(1, "", a), (2, "", b)])
    elif ref in dmg:
        d, g, s = el[dmg[ref]][:3]; sot(ref, part, "SOT-523", ("G", "S", "D"), (g, s, d))
    elif ref in nfets:
        d, g, s = el[nfets[ref]][:3]; sot(ref, part, "SOT-523", ("G", "S", "D"), (g, s, d))
    elif ref == "Qp":
        d, g, s = el["Xqp"][:3]; sot(ref, part, "SOT-23", ("G", "S", "D"), (g, s, d))
    elif ref == "Qk":
        c, b, e = el[ref][:3]; sot(ref, part, "SOT-23", ("B", "E", "C"), (b, e, c))
    elif ref == "Dk1":
        a1, k = el["Dk1"][:2]; sot(ref, part, "SOT-23", ("A1", "A2", "K"), (a1, None, k))
    elif ref in ("Drx", "Dtx"):
        a1, k = el[ref + "a"][:2]; a2 = el[ref + "b"][0]; sot(ref, part, "SOT-23", ("A1", "A2", "K"), (a1, a2, k))
    elif ref in ("Dcl1", "Dcl2", "Ddet", "Dk2"):
        a, k = el[ref][:2]; add(ref, part, "SOD-123", [(1, "K", k), (2, "A", a)])
    elif ref == "Y1":
        add(ref, part, "3225-4", [(1, "X1", "XA"), (2, "GND", "0"), (3, "X2", "XB"), (4, "GND", "0")])
    elif ref == "U_CLK":
        sot(ref, part, "MSOP-10", "VDD XA XB SCL SDA CLK2 VDDO GND CLK1 CLK0".split(), ("vr", "XA", "XB", "scl_s", "sda_s", "clktone", "vr", "0", "clk1", "clk0"))
    elif ref == "U_LDO":
        sot(ref, part, "SOT-23-5", "VIN GND CE NC VOUT".split(), ("V5", "0", "ce", None, "vr"))
    elif ref == "U_MIX":   # state (S1,S0) of legs 0..3 = 01, 11, 10, 00, as the Agr/Agt gates of the model
        rx = [el[f"Srx{i}"][1] for i in range(4)]; tx = [el[f"Stx{i}"][1] for i in range(4)]
        sot(ref, part, "SOIC-16", "1OE S1 1B4 1B3 1B2 1B1 1A GND 2A 2B1 2B2 2B3 2B4 S0 2OE VCC".split(),
            ("rxen_n_s", "clk1", rx[1], rx[2], rx[0], rx[3], "FILT", "0", "FILT", tx[3], tx[0], tx[2], tx[1], "clk0", "txen_n_s", "vr"))
    elif ref == "U_LOG":   # 74HC14: inverter 6 unused, its input tied down
        sot(ref, part, "SO-14", "1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC".split(),
            ("inrxen", "rxb", "rxb", "rbuf", "intxen", "txb", "0", "tbuf", "txb", "gdrv", "ingainl", None, "0", "vr"))
    elif ref == "U_SW2":   # 74HC4053: Y1 selected when its S is high; section 3 unused
        sot(ref, part, "SO-16", "2Y1 2Y0 3Y1 3Z 3Y0 E VEE GND S3 S2 S1 1Y0 1Y1 1Z 2Z VCC".split(),
            ("vm", None, None, None, None, "0", "0", "0", "0", "gain_s", "gain_s", None, "vm", "pgi", "pgq", "vr"))
        # pins 1/13 = Y1 to vm, 2/12 = Y0 open
    elif ref.startswith("U_OP"):
        amps = [p[4:] for p in plist if p.startswith("vos_")]
        pin = {}
        for i, a in enumerate(amps):
            x = el["X" + a]; inp, inn, out = x[:3]
            for no, nm, n in zip(((1, 2, 3), (7, 6, 5), (8, 9, 10), (14, 13, 12))[i], ("OUT", "IN-", "IN+"), (out, inn, inp)): pin[no] = (f"{nm[:-1] if nm != 'OUT' else 'OUT'}{i + 1}{nm[-1] if nm != 'OUT' else ''}", n)
        pin[4] = ("V+", "vr"); pin[11] = ("V-", "0")
        add(ref, part, "SOIC-14", [(k, *pin[k]) for k in range(1, 15)])
    elif not ref.startswith("Cdc"):
        raise SystemExit("no pins for " + ref)
    done.add(ref)
# supply decoupling, one per supply pin
for i, (at, rail) in enumerate([("U_LDO.1", "V5"), ("U_MIX.16", "vr"), ("U_OP1.4", "vr"), ("U_OP2.4", "vr"), ("U_OP3.4", "vr"),
                                ("U_OP4.4", "vr"), ("U_OP5.4", "vr"), ("U_CLK.1", "vr"), ("U_CLK.7", "vr"), ("U_SW2.16", "vr"), ("U_LOG.14", "vr")], 1):
    add(f"Cdc{i}", parts[f"Cdc{i}"][0], f"0603 at {at}", [(1, "", rail), (2, "", "0")])
# connectors, hand soldered. J1: mixer side of the filters, J2: antenna side; a shunt on 1-2 BASE, 3-4 LOW, 5-6 HIGH
for j, common, sel in (("J1", "FILT", ("bs0", "l0", "h0")), ("J2", "ant", ("bs4", "l4", "h4"))):
    add(j, "C42431837", "2x3 2.54 mm", [(k, "", common if k % 2 else sel[(k - 1) // 2]) for k in range(1, 7)])
add("J3", "C496551", "SMA right angle", [(1, "signal", "ant"), (2, "shell: four posts, all pad 2", "0")])
# stacking headers: every Due pin passes through (MC-9). Kit ADA85 = Adafruit 85 (10, 8, 8, 2x3; its two 6-ways unused),
# three more 8-ways SparkFun PRT-09279, 2x18 Tavir "2x18 pin, 11 mm" (stacking). Due signal names per header pin.
pinmap = []
def header(ref, name, part, size, signals, used={}):
    pins = []
    for k, sig in enumerate(signals, 1):
        n = used.get(k)
        pins.append((k, sig, n if n else "PASS_" + ref + "." + str(k)))
        pinmap.append([ref, name, k, sig, n or "", "used" if n else "pass-through"])
    add(ref, part, f"stacking {size}, {name}", pins)
header("H1", "POWER", "ADA85", "8-way", "NC IOREF RESET 3V3 5V GND GND VIN".split(), {5: "V5", 6: "0", 7: "0"})
header("H2", "ADCL", "ADA85", "8-way", "A0 A1 A2 A3 A4 A5 A6 A7".split(), {1: "A0", 2: "A1", 3: "DET"})
header("H3", "ADCH", "PRT-09279", "8-way", "A8 A9 A10 A11 DAC0 DAC1 CANRX CANTX".split(), {5: "DAC0", 6: "DAC1"})
header("H4", "PWML", "PRT-09279", "8-way", "D0 D1 D2 D3 D4 D5 D6 D7".split(), {3: "PWR_EN", 4: "RXEN", 5: "TXEN", 6: "GAINL", 7: "SCLN", 8: "SDAN"})
header("H5", "PWMH", "ADA85", "10-way", "D8 D9 D10 D11 D12 D13 GND AREF SDA1 SCL1".split(), {1: "PWR_OFF", 7: "0"})
header("H6", "COMM", "PRT-09279", "8-way", "D14 D15 D16 D17 D18 D19 D20 D21".split())
header("H7", "XIO", "TAVIR-2x18-11mm", "2x18", ["5V", "5V"] + [f"D{i}" for i in range(22, 54)] + ["GND", "GND"], {35: "0", 36: "0"})
for k, sig in enumerate("MISO 5V SCK MOSI RESET GND".split(), 1):     # H8: nothing fitted (owner, 2026-12-21)
    pinmap.append(["H8", "SPI", k, sig, "", "not connected"])
with open("delivery/pin_map.csv", "w") as f:
    w = csv.writer(f); w.writerow("ref header pin due_signal net use".split()); w.writerows([r[:4] + [{"0": "GND"}.get(r[4], r[4]), r[5]] for r in pinmap])
with open("delivery/netlist.csv", "w") as f:
    w = csv.writer(f); w.writerow("ref part model package pin pin_name net".split()); w.writerows(rows)
assert done == set(parts)
use = collections.Counter(r[6] for r in rows if not r[6].startswith("NC_") and not r[6].startswith("PASS_"))
single = sorted(n for n, k in use.items() if k < 2)
seen = set()
for r in rows: assert (r[0], r[4]) not in seen, r; seen.add((r[0], r[4]))
print("parts", len({r[0] for r in rows}), "pins", len(rows), "nets", len(use), "nets with one pin:", single)
