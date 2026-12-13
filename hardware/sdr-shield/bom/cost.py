#!/usr/bin/env python3
"""What the HF shield costs, by the AFE's rules (docs/afe.md MC-12, D13, D25, D27).

The parts come from the simulations' own values, the money from the AFE's cost
engine (hardware/afe-proto/v2/bom/bom.py) and the prices from prices.csv, read
from JLC's public parts list. There is no schematic: a line marked `allowance` is a
guess at a block nobody has designed yet, so that the total does not leave it out.

    .venv/bin/python hardware/sdr-shield/bom/cost.py            print
    .venv/bin/python hardware/sdr-shield/bom/cost.py --write    write cost.json and cost.md
    .venv/bin/python hardware/sdr-shield/bom/cost.py --read     read every price again
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
AFE = HERE.parents[1] / "afe-proto"
sys.path[:0] = [str(HERE.parent / "sim"), str(AFE / "v2" / "bom")]
import bom as engine  # noqa: E402
import read_intl  # noqa: E402
import rf_module  # noqa: E402
import rx_amp  # noqa: E402
import tx_drive  # noqa: E402

PRICES = HERE / "prices.csv"
VOLUMES = (5, 20, 100)
EXTRA = AFE / "bom" / "v1" / "data" / "extra.csv"
# JLC's international service, USD (hardware/afe-proto/docs/jlcpcb.md, section 2)
INTL = dict(setup=8.18, stencil=1.53, load=3.07, joint=0.0016)

# name: LCSC number, package, joints
CHIPS = {
    "SN74CBTLV3253": ("C105246", "TSSOP-16", 16), "SN74LVC74A": ("C350561", "TSSOP-14", 14),
    "Si5351A": ("C504891", "MSOP-10", 10), "MS5351M": ("C1509083", "MSOP-10", 10),
    "TLV9062": ("C398355", "SOIC-8", 8), "XC6206 3.3 V": ("C5446", "SOT-23-3", 3),
    "AP2112K 3.3 V": ("C51118", "SOT-25-5", 5), "SN74LVC1G3157": ("C10426", "SOT-23-6", 6),
    "25 MHz crystal": ("C9006", "SMD3225-4P", 4), "BAV99": ("C2500", "SOT-23", 3),
    "ferrite bead": ("C1002", "0603", 2), "220nH": ("C76740", "0805", 2), "560nH": ("C275383", "0805", 2),
    "SMA": ("C496551", "through-hole", 0), "1x3 pins": ("C49257", "through-hole", 0), "shunt": ("C100114", "", 0),
}
# What the parts list would need without the AFE's rules: one type per value.
PLAIN = {"82nH": "C285940", "120nH": "C280495", "270nH": "C87519", "330nH": "C87521", "470nH": "C6808054",
         "820nH": "C76741", "1uH": "C165812", "56pF": "C107053", "82pF": "C1683", "110pF": "C327208",
         "150pF": "C107038", "180pF": "C107041", "220pF": "C106210", "240pF": "C519400", "270pF": "C107046",
         "510pF": "C107052", "680pF": "C107055", "1nF C0G": "C106246"}
# The filters' values when every value was a part of its own.
PLAIN_FILTERS = ("560nH 820nH 560nH 120nH 330nH 1uH 240pF 180pF 330pF 510pF 22pF "
                 "470nH 560nH 470nH 82nH 270nH 1uH 82pF 56pF 150pF 270pF 22pF").split()

# A value in the simulations and the Basic parts that make it: capacitors in
# parallel, resistors in series.
SUMS = {1e-9: ("330pF",) * 3, 680e-12: ("330pF",) * 2, 220e-12: ("100pF", "100pF", "20pF"),
        110e-12: ("100pF", "10pF"), 31.6e3: ("30k", "1.5k"), 1.02e3: ("1k", "20R")}


def basics():
    """(value, dielectric or "") -> row, for the 0603 parts of JLC's Basic list, 0805 where it has no 0603."""
    out = {}
    for pkg in ("0805", "0603"):
        for r in engine.rd(AFE / "v2" / "jlc-basic.csv"):
            if r["package"] == pkg and r["basic"] == "yes" and r["kind"] in ("resistor", "capacitor"):
                c = r["kind"] == "capacitor"
                if c and r["value"] == "10uF" and r["lcsc"] != "C15850":
                    continue                            # the AFE's choice, D28
                out[r["value"], r["tempco_or_dielectric"] if c else ""] = r
    return out


def name_of(kind, v):
    """The Basic list's way of writing a value."""
    if kind == "r":
        return f"{v / 1e3:g}k" if v >= 1e3 else f"{v:g}R"
    for unit, size in (("uF", 1e-6), ("nF", 1e-9), ("pF", 1e-12)):
        if v >= size * 0.999:
            return f"{round(v / size, 3):g}{unit}"
    raise ValueError(v)


def circuit(plain=False, filters=("LOW", "HIGH"), gain="switch", port="switch", synth="Si5351A"):
    """[(block, what, part name, quantity, allowance)]"""
    out = []

    def add(block, what, part, n=1, guess=False):
        out.append((block, what, part, n, guess))

    def value(block, what, key, v, n=1):
        whole = "1nF C0G" if v == 1e-9 else name_of(key[0], v)   # the Basic 1 nF is X7R, not for a hold capacitor
        pieces = (whole,) if v not in SUMS or (plain and key[0] == "c") else SUMS[v]
        for p in pieces:
            add(block, what, p, n)

    a, two = rx_amp.PARTS, {"rf", "cf", "r1", "r2", "r3", "c2"}
    for k in ("rg", "rf", "cf", "r1", "r2", "r3", "c1", "c2", "cc", "r4", "r5", "c5", "r6", "c6", "ro", "co"):
        value("receive", f"amplifier {k}", k, a[k], 2 * (2 if k in two else 1))
    sw = rx_amp.SW
    value("receive", "switch r_ser", "r", sw.r_ser, 4)
    value("receive", "switch c_hold", "c", sw.c_hold, 4)
    add("receive", "amplifiers", "TLV9062", 4)
    add("receive", "mixer", "SN74CBTLV3253")
    add("receive", "clock divider", "SN74LVC74A")
    t, mix = tx_drive.PARTS, tx_drive.MIX
    for k, n in dict(ra=1, rb=1, ca=1, cb=1, ri=2, r_iso=2, c_res=2).items():
        value("transmit", f"driver {k}", k, t[k], 2 * n)
    value("transmit", "switch r_ser", "r", mix.r_ser, 4)
    add("transmit", "drivers", "TLV9062", 2)
    add("transmit", "mixer", "SN74CBTLV3253")
    add("transmit", "clock divider", "SN74LVC74A")
    if plain:
        for v in PLAIN_FILTERS:
            add("filters", "one part per value", v)
    else:
        for f in filters:
            for k, pieces in rf_module.BUILD[f].items():
                for v in pieces:
                    add("filters", f"{f} {k}", f"{v}{'nH' if k[0] == 'l' else 'pF'}")
    add("clock", "synthesizer", synth)
    add("clock", "reference", "25 MHz crystal")
    add("clock", "series resistors", "33R", 4, True)
    if gain == "switch":
        add("switching", "gain, I and Q", "SN74LVC1G3157", 2, True)
    if port == "switch":
        add("switching", "transmit or receive", "SN74LVC1G3157", 1, True)
    add("supply", "regulator", "AP2112K 3.3 V" if plain else "XC6206 3.3 V", 1, True)
    add("supply", "input and analog feed", "ferrite bead", 2, True)
    add("supply", "mid-supply buffer", "TLV9062", 1, True)
    add("supply", "mid-supply and bias", "10k", 5, True)
    add("supply", "bulk", "10uF", 5, True)
    add("supply", "one at each chip", "100nF", 14, True)
    add("protection", "clamps on the ADC pins and the input", "BAV99", 4, True)
    add("protection", "series and static bleed", "1k", 2, True)
    add("protection", "series and static bleed", "100k", 1, True)
    add("hand-fitted", "receive and transmit", "SMA", 2)
    pairs = (2 if len(filters) == 2 else 0) + (2 if gain == "jumper" else 0)
    if pairs:
        add("hand-fitted", "jumpers", "1x3 pins", pairs)
        add("hand-fitted", "jumpers", "shunt", pairs)
    return out


def lines(parts):
    """The engine's lines, and the catalogue rows they need."""
    basic, rows, cat = basics(), [], {}
    for block, what, part, n, guess in parts:
        if part in CHIPS:
            lcsc, pkg, joints = CHIPS[part]
        elif (part, "C0G") in basic or (part, "") in basic or (part, "X7R") in basic or (part, "X5R") in basic:
            r = next(basic[part, d] for d in ("C0G", "", "X7R", "X5R") if (part, d) in basic)
            lcsc, pkg, joints = r["lcsc"], r["package"], 2
        else:
            lcsc, pkg, joints = PLAIN[part], "0603", 2
        cat[lcsc] = dict(lcsc=lcsc, package=pkg, joints=str(joints), leadless="0", class_dom="", ladder_cny="", ladder_cny_src="")
        rows.append(dict(stream="sdr", ref=what, value=part, lcsc=lcsc, role=what, qty=n,
                         block="owner" if block == "hand-fitted" else block, include=True, fixed_usd=None,
                         replaces="", guess=guess))
    for r in engine.rd(EXTRA):
        if r["ref"].startswith("J-hdr"):
            rows.append(dict(stream="sdr", ref=r["ref"], value=r["value"], lcsc="", role="stacking header", qty=int(r["qty"]),
                             block="owner", include=True, fixed_usd=float(r["fixed_usd"]), replaces="", guess=False))
    return rows, cat


class Book:
    """The engine's view of the data, with this shield's prices."""
    def __init__(self, cat, basic_rows):
        self.catalog, self.basic = cat, basic_rows
        self.intl = {r["lcsc"]: r for r in engine.rd(PRICES)} if PRICES.exists() else {}


BLOCKS = ["receive", "transmit", "filters", "clock", "switching", "supply", "protection"]


def price(rows, cat, boards):
    engine.BLOCKS = [(b, b) for b in BLOCKS + ["setup", "pcb", "owner"]]
    flags = []
    data = Book(cat, {r["lcsc"]: r for r in engine.rd(AFE / "v2" / "jlc-basic.csv")})
    for lcsc, r in cat.items():
        if lcsc in data.intl and lcsc not in data.basic:
            r["class_dom"] = data.intl[lcsc]["library"]
    c = engine.cost(data, rows, boards, flags)
    per = c["per"]
    smt = sum(x["qty"] * engine.tier(engine.ladder(data.intl[x["lcsc"]]["ladder_usd"]), per * c["n"][x["lcsc"]])
              for x in rows if x["lcsc"] and x["block"] != "owner")
    overseas = (smt + (INTL["setup"] + INTL["stencil"] + INTL["load"] * len(c["ext"])) / per + INTL["joint"] * c["joints"]
                + engine.usd(engine.block_total(c, "pcb") + engine.block_total(c, "owner")))
    usd = lambda x: round(engine.usd(x), 2)     # noqa: E731
    guess = sum(x["qty"] * engine.tier(c["parts"][x["lcsc"]].lad, per * c["n"][x["lcsc"]]) for x in rows if x["guess"])
    return dict(per_board=usd(c["total"]), order=round(engine.usd(c["total"]) * boards, 2),
                blocks={b: usd(engine.block_total(c, b)) for b in BLOCKS + ["setup", "pcb", "owner"]},
                parts=usd(sum(v["parts"] for b, v in c["blk"].items() if b != "owner")),
                loading=usd(sum(v["load"] for v in c["blk"].values())), joints=usd(sum(v["joints"] for v in c["blk"].values())),
                allowances=usd(guess), overseas_per_board=round(overseas, 2),
                extended=len(c["ext"]), types=len({x["lcsc"] for x in rows if x["lcsc"] and x["block"] != "owner"}),
                placements=c["placements"], unpriced=[x["value"] for x in c["unpriced"]])


CASES = {
    "chosen": dict(),
    "one part per value": dict(plain=True),
    "gain by jumper": dict(gain="jumper"),
    "gain by jumper, transmit or receive by the mixers' own enable pins": dict(gain="jumper", port="mixers"),
    "LOW filter only": dict(filters=("LOW",)),
    "MS5351M for the Si5351A": dict(synth="MS5351M"),
}


def rows_of(case):
    return lines(circuit(**CASES[case]))


def run():
    out = dict(read=sorted({r["read_utc"][:10] for r in engine.rd(PRICES)}), usd_cny=engine.FX, volumes=list(VOLUMES),
               cases={k: {str(n): price(*rows_of(k), n) for n in VOLUMES} for k in CASES})
    book = {r["lcsc"]: r for r in engine.rd(PRICES)}
    rows, cat = rows_of("chosen")
    qty = {}
    for x in rows:
        if x["lcsc"]:
            qty[x["lcsc"]] = [x["value"], qty.get(x["lcsc"], ["", 0])[1] + x["qty"]]
    out["parts"] = [dict(lcsc=c, value=v, mfr=book[c]["mfr"], qty=n, library=book[c]["library"], stock=int(book[c]["stock"]),
                         boards_in_stock=int(book[c]["stock"]) // n, usd_at_5=engine.tier(engine.ladder(book[c]["ladder_usd"]), 5 * n))
                    for c, (v, n) in qty.items()]
    out["parts"].sort(key=lambda p: -p["qty"] * p["usd_at_5"])
    return out


def report(d):
    c, L = d["cases"]["chosen"], []
    L += ["# HF SDR shield: cost", "",
          "Written by `hardware/sdr-shield/bom/cost.py --write`; change that, not this. USD. "
          f"Prices read {', '.join(d['read'])} from JLC's public parts list. No shipping, duty, tax or spare parts.", "",
          "| Per board | " + " | ".join(f"{n} boards" for n in d["volumes"]) + " |", "|---|" + "---|" * len(d["volumes"])]
    row = lambda t, f: L.append(f"| {t} | " + " | ".join(f(c[str(n)]) for n in d["volumes"]) + " |")     # noqa: E731
    for k, t in (("parts", "Parts the board house fits"), ("loading", "Fee for each Extended type"), ("joints", "Solder joints")):
        row(t, lambda x, k=k: f"{x[k]:.2f}")
    for k, t in (("setup", "Setup"), ("pcb", "Bare board"), ("owner", "Connectors and headers, fitted by hand")):
        row(t, lambda x, k=k: f"{x['blocks'][k]:.2f}")
    row("**Total a board**", lambda x: f"**{x['per_board']:.2f}**")
    row("The whole order", lambda x: f"{x['order']:.0f}")
    row("A board through JLC's international service", lambda x: f"{x['overseas_per_board']:.2f}")
    row("In the total: parts of blocks not designed yet", lambda x: f"{x['allowances']:.2f}")
    x = c[str(d["volumes"][0])]
    L += ["", f"{x['placements']} parts of {x['types']} types, {x['extended']} of them Extended.", "",
          "| Choice, a board | " + " | ".join(f"{n} boards" for n in d["volumes"]) + " | Extended types |",
          "|---|" + "---|" * (len(d["volumes"]) + 1)]
    for k, v in d["cases"].items():
        L.append(f"| {k} | " + " | ".join(f"{v[str(n)]['per_board']:.2f}" for n in d["volumes"]) + f" | {v['5']['extended']} |")
    L += ["", "| By block, 5 boards, fees included | USD a board |", "|---|---|"]
    L += [f"| {b} | {c['5']['blocks'][b]:.2f} |" for b in BLOCKS]
    L += ["", "| Part | LCSC | a board | class | USD each at 5 boards | stock | boards that stock makes |", "|---|---|---|---|---|---|---|"]
    L += [f"| {p['value']} ({p['mfr']}) | {p['lcsc']} | {p['qty']} | {'Basic' if p['library'] == 'base' else 'Extended'} | "
          f"{p['usd_at_5']:.4f} | {p['stock']} | {p['boards_in_stock']} |" for p in d["parts"]]
    return "\n".join(L) + "\n"


def read_prices():
    want = sorted({x["lcsc"] for k in CASES for x in rows_of(k)[0] if x["lcsc"]}, key=lambda c: int(c[1:]))
    rows = []
    for c in want:
        rows.append(read_intl.read(c))
        time.sleep(1.5)
    bad = [r["lcsc"] for r in rows if not r["ladder_usd"]]
    if bad:
        raise SystemExit(f"no price for {bad}; prices.csv is unchanged")
    with open(PRICES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "prices read")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--read", action="store_true", help="read every price again")
    ap.add_argument("--write", action="store_true", help="write cost.json and cost.md")
    a = ap.parse_args()
    if a.read:
        read_prices()
    d = run()
    if a.write:
        (HERE / "cost.json").write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
        (HERE / "cost.md").write_text(report(d), encoding="utf-8")
    print(report(d))


if __name__ == "__main__":
    main()
