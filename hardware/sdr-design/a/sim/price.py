# Prices every placed part of delivery/parts.csv at the board factory (JLCPCB), batch of 5 (and 20).
import csv, re, sys, collections
sys.path.insert(0, "sim"); from jlc import q
def eng(v, unit):
    for f, p in ((1e6, "M"), (1e3, "k"), (1, ""), (1e-6, "uF"), (1e-9, "nF"), (1e-12, "pF")):
        if unit == "Ω" and f >= 1 and v >= f: return f"{v/f:g}{p}Ω"
        if unit == "F" and f < 1 and v >= f * 0.999: return f"{v/f:g}{p}"
FIX = {**{f"Cdc{i}": 1e-7 for i in range(1, 11)}}
CODE = {"Dk1": "C37704", "Qk": "C8542", "U_OP": "C388176", "U_MIX": "C543079", "U_CLK": "C504891", "Qsw": "C20512", "Qp": "C15127", "U_SW2": "C5647",
        "U_LDO": "C82942", "Qset": "C8545", "Dcl": "C81598", "Ddet": "C81598", "Y1": "C20612972", "L": "C139264"}
rows = list(csv.DictReader(open("delivery/parts.csv")))
refs = {}
for r in rows:
    if r["ref"] not in refs: refs[r["ref"]] = r
kinds = collections.Counter(); where = {}
for ref, r in refs.items():
    d = r["distributor_no"]
    if ref.startswith("Cdc"): kinds[("X7R0603", 1e-7)] += 1; where.setdefault(("X7R0603", 1e-7), []).append(ref); continue
    if d.startswith("unpicked") or (d.startswith("C") and r["param"].startswith(("r_","c_"))):
        d = "u-" + ("R0603-0p1pc" if float(r["nominal"]) in (182000, 5760) else "R0603-1pc" if r["param"].startswith("r_") else "X7R0603" if r["param"].startswith("c_") and float(r["nominal"]) > 12e-9 else "C0G0603") if d.startswith("C") else d
        v = FIX.get(ref) or float(r["nominal"])
        k = (d.split("-", 1)[1], v)
    else:
        k = ("code", {"C779410": "C388176"}.get(d, d))
    kinds[k] += 1; where.setdefault(k, []).append(ref)
def cls(c): return "basic" if c["componentLibraryType"] == "base" else "preferred" if c.get("preferredComponentFlag") else "extended"
def unit(c, n):
    p = sorted(c["componentPrices"], key=lambda x: x["startNumber"])
    return [x for x in p if x["startNumber"] <= max(n, p[0]["startNumber"])][-1]["productPrice"]
def qty(c, n): return max(n + (c.get("lossNumber") or 0), c.get("leastPatchNumber") or 0)
def find(kind, v, need):
    if kind == "code":
        return [c for c in q(keyword=v, pageSize=5)[0] if c["componentCode"] == v]
    if kind.startswith("R"):
        tol = "0.1%" if "0p1" in kind else "1%"; val = eng(v, "Ω")
        kws = [f"{val} ±{tol} 0603", f"{val} 0603"]
        def ok(c):
            d = c.get("describe", "")
            return re.search(rf"(?<![\d.]){re.escape(val)}(?![\w])", d) and f"±{tol}" in d and "0603" in d and "Resistor" in c.get("componentTypeEn", "")
    else:
        val = eng(v, "F"); alt = {"100nF": "100nF", "1000pF": "1nF"}.get(val, val)
        diel = "X7R" if kind.startswith("X7R") else "C0G"
        if v == 4.7e-6: diel = "X5R"
        kws = [f"{alt} {diel} 0603", f"{alt} NP0 0603" if diel == "C0G" else f"{alt} 0603"]
        def ok(c):
            d = c.get("describe", "")
            return re.search(rf"(?<![\d.]){re.escape(alt)}(?![\w])", d) and ("0603" in d) and (diel in d or (diel == "C0G" and "NP0" in d))
    found = {}
    pool = {}
    for kw0 in (dict(componentLibraryType="base"), dict(preferredComponentFlag=True)):
        for pg in (1, 2):
            for c in q(keyword="0603", currentPage=pg, **kw0)[0]: pool[c["componentCode"]] = c
    for c in pool.values():
        if ok(c) and c["stockCount"] >= max(500, need * 3): found[c["componentCode"]] = c
    if kind.startswith("C0G"):
        pf = v * 1e12
        code = f"{pf:.1f}".replace(".", "R") if pf < 10 else f"{int(round(pf)) // 10 ** (len(str(int(round(pf)))) - 2)}{len(str(int(round(pf)))) - 2}"
        for mpn in (f"0603CG{code}J500NT", f"0603CG{code}C500NT", f"CL10C{code}JB8NNNC", f"CL10C{code}CB8NNNC", f"CC0603JRNPO9BN{code}", f"CC0603CRNPO9BN{code}", f"GRM1885C1H{code}JA01D"):
            for c in q(keyword=mpn, pageSize=10)[0]:
                if c["componentModelEn"].startswith(mpn) and c["stockCount"] >= max(500, need * 3): found[c["componentCode"]] = c
    for kw in kws:
        for extra in (dict(componentLibraryType="base"), dict(preferredComponentFlag=True), {}):
            for c in q(keyword=kw, **extra)[0]:
                if ok(c) and c["stockCount"] >= max(500, need * 3): found[c["componentCode"]] = c
    return list(found.values())
if __name__ == "__main__":
    out = []; missing = []
    for (kind, v), n in sorted(kinds.items(), key=str):
        need = 5 * n
        c = find(kind, v, need)
        if not c: missing.append((kind, v, n)); continue
        def cost(x, boards): 
            m = qty(x, boards * n); return m * unit(x, m) / boards + (3.07 / boards if cls(x) == "extended" else 0)
        best = min(c, key=lambda x: cost(x, 5))
        out.append(dict(kind="X5R0603" if v == 4.7e-6 else kind, value=v if kind == "code" else f"{v:g}", part=best["componentCode"], model=best["componentModelEn"], cls=cls(best), n_board=n,
                        unit5=unit(best, qty(best, 5 * n)), charged5=qty(best, 5 * n), unit20=unit(best, qty(best, 20 * n)), charged20=qty(best, 20 * n),
                        stock=best["stockCount"], refs=" ".join(where[(kind, v)])))
    with open("delivery/bom_jlc.csv", "w") as f:
        w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
    for o in out: print(o["kind"], o["value"], o["part"], o["model"], o["cls"], o["n_board"], o["unit5"], o["stock"])
    print("missing", missing)
    for b in (5, 20):
        parts = sum(o[f"unit{b}"] * o[f"charged{b}"] / b for o in out)
        ext = [o for o in out if o["cls"] == "extended"]
        print(f"batch {b}: parts {parts:.3f} per board (charged quantities with attrition and minimums); extended types {len(ext)} -> {3.07*len(ext)/b:.3f}; placements {sum(o['n_board'] for o in out)}")
