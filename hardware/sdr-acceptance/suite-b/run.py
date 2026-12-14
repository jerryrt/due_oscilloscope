#!/usr/bin/env python3
"""SDR_DESIGN=<dir> run.py [--only ID,ID] [-o results.json]"""
import argparse, json, os, shlex, sys, time
from harness import Design
from check import check
import engine as E

def main():
    a = argparse.ArgumentParser(); a.add_argument("--only"); a.add_argument("-o", default="results.json"); a.add_argument("--no-estimate", action="store_true")
    a = a.parse_args(); path = os.path.abspath(os.environ["SDR_DESIGN"])
    checks = check(path)
    for s, _ in checks: print("design file:", s)
    ids = a.only.split(",") if a.only else [*E.ORDER, *E.DERIVED]
    cmd = lambda k: f"SDR_DESIGN={shlex.quote(path)} {shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))} --only {','.join(E.DERIVED[k][1]) if k in E.DERIVED else k}"
    d = None if any(i is None for _, i in checks) else Design(path)
    res = {k: {"status": "not run", "worst": None, "margin": None, "case": "not selected", "sampled": False} for k in E.REQ}
    def write():
        out = dict(res)
        top = {"typical_only": "see models/README.md"}
        if d:
            try:
                parts = d.parts; refs = {p["ref"]: p["distributor_no"] for p in parts}
                top.update(part_types=len(set(refs.values())), v5_ma=res["V5"]["worst"],
                    boards_from_stock={p["distributor_no"]: int(float(p["stock"])) // max(1, list(refs.values()).count(p["distributor_no"])) for p in parts if p["stock"]})
                for n in (5, 20): top[f"cost{n}"] = sum(float(r[f"usd_board_{n}"]) for r in d.table("cost.csv"))
            except (KeyError, ValueError, OSError) as e: top["form_error"] = str(e)
        json.dump({**out, **top}, open(a.o, "w"), indent=1)
    if d and not a.no_estimate:
        import estimate
        estimate.show(d, ids)
    end = time.time() + float(os.environ.get("SDR_TOTAL_S", 12*3600))
    for k in [i for i in ids if i in E.REQ]:
        block = [s for s, i in checks if i is None or k in i]
        r = ({"status": "not run", "worst": None, "margin": None, "case": "file check: " + block[0], "sampled": False}
             if block else E.evaluate(d, k, budget=max(1.0, min(float(os.environ.get("SDR_BUDGET_S", 1800)), end-time.time()))))
        r["command"] = cmd(k); res[k] = r; write()
        print(f"{k:6s} {r['status']:8s} worst={r['worst']} margin={r['margin']}  {r['case'][:90]}", flush=True)
    write()
if __name__ == "__main__": main()
