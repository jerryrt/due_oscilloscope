#!/usr/bin/env python3
"""File layer: the design files against the interface, without simulation."""
import csv, json, os, re, sys
from harness import Design
ALL = None
def check(path):
    """returns [(sentence, ids it blocks or ALL)]"""
    out = []; p = lambda n: os.path.join(path, n)
    def bad(s, ids=ALL): out.append((s, ids))
    cols = {"header.csv": "net,due_pin,header_pad,direction", "parts.csv": "ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock",
            "cost.csv": "item,usd_board_5,usd_board_20,source", "clocks.csv": "net,ref,freq_hz,rated_min_hz,rated_max_hz,source"}
    for n in ["circuit.cir", "drive.py", "design.json", "noise.cir", "models", *cols]:
        if not os.path.exists(p(n)): bad(f"Add {n} to {path}.", ["RX-4", "LK-1"] if n == "noise.cir" else ["CO-1"] if n == "cost.csv" else ["CK-1"] if n == "clocks.csv" else ALL)
    if any(i is ALL for _, i in out): return out
    for n, want in cols.items():
        if os.path.exists(p(n)):
            have = ",".join(x.strip() for x in next(csv.reader(open(p(n))), []))
            if have != want: bad(f"Change the first line of {n} to '{want}'.", ["CO-1"] if n == "cost.csv" else ["CK-1"] if n == "clocks.csv" else ALL)
    try: m = json.load(open(p("design.json")))
    except ValueError as e: bad(f"Fix the JSON in design.json ({e})."); return out
    if not (isinstance(m.get("tx_amplitude_v"), (int, float)) and 0 < m["tx_amplitude_v"] <= 0.9): bad("Set tx_amplitude_v in design.json to a number above 0 and at most 0.9.")
    if m.get("antenna_ports") not in (1, 2): bad("Set antenna_ports in design.json to 1 or 2.")
    if m.get("filter_13p56") not in ("LOW", "HIGH"): bad("Set filter_13p56 in design.json to LOW or HIGH.")
    if out: return out
    d = Design(path); join = lambda n: re.sub(r"\n[ \t]*\+", " ", open(p(n)).read()); cir = join("circuit.cir")
    nets = [r["net"] for r in d.table("header.csv")]
    sub = re.search(r"(?im)^\.subckt\s+sdr\s+(.*)$", cir)
    want = "RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND".split() + nets
    if not sub or sub[1].split()[:len(want)] != want: bad(f"Make the first line of the subcircuit '.subckt sdr {' '.join(want)}'.")
    for r in d.parts:
        if r["param"]:
            if not re.search(rf"(?im)^\.param\b.*\b{re.escape(r['param'])}\s*=", cir): bad(f"Add a .param named {r['param']} to circuit.cir, or correct that name in parts.csv.")
            if os.path.exists(p("noise.cir")) and not re.search(rf"(?im)^\.param\b.*\b{re.escape(r['param'])}\s*=", open(p("noise.cir")).read()):
                bad(f"Add the .param {r['param']} to noise.cir.", ["RX-4", "LK-1"])
            if not (r["min"] and r["max"] and r["tc_ppm_c"]): bad(f"Fill min, max and tc_ppm_c for {r['param']} in parts.csv.")
            try:
                m_ = re.search(rf"(?im)^\.param\b.*?\b{re.escape(r['param'])}\s*=\s*([\d.eE+-]+)\s*(?:$|\s)", cir)
                if m_ and abs(float(m_[1])-float(r["nominal"])) > 1e-6*abs(float(r["nominal"])): bad(f"Make {r['param']} in circuit.cir equal its nominal in parts.csv.")
                if r["min"] and not float(r["min"]) <= float(r["nominal"]) <= float(r["max"]): bad(f"Put min, nominal and max of {r['param']} in parts.csv in rising order.")
            except ValueError: bad(f"Write plain numbers for {r['param']} in parts.csv.")
    if os.path.exists(p("cost.csv")):
        have = {r.get("item") for r in d.table("cost.csv")}
        miss = {"parts", "part_type_fees", "assembly", "setup", "bare_board", "connectors"} - have
        if miss: bad(f"Add the rows {', '.join(sorted(miss))} to cost.csv.", ["CO-1"])
    if os.path.exists(p("noise.cir")):
        s_ = re.search(r"(?im)^\.subckt\s+sdr_noise\s+(.*)$", join("noise.cir")); w_ = "RF_RX A1 A0 V5 GND".split() + nets
        if not s_ or s_[1].split()[:len(w_)] != w_: bad(f"Make the noise subcircuit '.subckt sdr_noise {' '.join(w_)}'.", ["RX-4", "LK-1"])
    for mode in ("rx", "tx", "idle", "reset"):
        try: t = d.drive(mode, 13.56e6, "low")
        except Exception as e: bad(f"Fix drive.py, which fails in mode {mode} ({str(e)[:100]})."); return out
        if mode == "reset":
            for n_ in nets:
                if re.search(rf"(?im)^[vib]\S*\s+(?:{n_}\s|\S+\s+{n_}\s)", t) or not re.search(rf"(?im)^r\S*\s+(?:{n_}\s+\S+|\S+\s+{n_})\s+100k", t):
                    bad(f"In reset, put only 100k to 3.3 V on {n_} in drive.py.", ["TX-8", "V5"])
        if not re.search(r"(?im)^\.param\s+jumper\s*=", t): bad(f"Make drive.py print a '.param jumper=' line in mode {mode}.")
        if not re.search(r"(?m)^\* lo_hz \S+", t): bad(f"Make drive.py print a '* lo_hz <Hz>' line in mode {mode}.", ["RX-9"])
        if mode == "idle" and "dac_idle" not in t: bad("Make drive.py print '* dac_idle DAC0=<V> DAC1=<V>' in idle.", ["TX-8"])
    return out
if __name__ == "__main__":
    r = check(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ["SDR_DESIGN"]))
    for s, ids in r: print(s + ("" if ids is ALL else f" (blocks {', '.join(ids)})"))
    print("file check: " + ("ok" if not r else f"{len(r)} thing(s) to fix"))
    sys.exit(1 if r else 0)
