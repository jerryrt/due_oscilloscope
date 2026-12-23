# delivery/cost.csv from delivery/bom_jlc.csv and parts.csv; run sim/gen.py first
import csv
bom = list(csv.DictReader(open("delivery/bom_jlc.csv")))
rows = [r for r in csv.DictReader(open("delivery/parts.csv")) if r["price5"]]
pins = {"C37704": 3, "C8542": 3, "C139264": 2, "C14663": 2, "C15127": 3, "C20512": 3, "C388176": 14, "C504891": 10, "C543079": 16, "C5647": 16, "C81598": 2, "C82942": 5, "C8545": 3, "C9006": 4, "C5241163": 4, "C5605": 14}
joints = sum(int(o["n_board"]) * pins.get(o["part"], 2) for o in bom)
placed = sum(int(o["n_board"]) for o in bom); assert placed == len(rows), (placed, len(rows))
ext = sum(o["cls"] == "extended" for o in bom)
# name, quantity per board, unit price at {boards}; LCSC lines carry their minimum buy (20 headers, 50 shunts, 5 SMA)
CONN = [("SMA LCSC C496551", 1, {5: 0.5242, 20: 0.5242}), ("2x3 pin header LCSC C42431837 (20 bought; 2 fitted)", 4, {5: 0.0331, 20: 0.01655}),
        ("shunt LCSC C100114 (50 bought; 2 fitted)", 10, {5: 0.0098, 20: 0.00245}), ("Adafruit 85 stacking set (10, 8, 8, 2x3)", 1, {5: 1.95, 20: 1.76}),
        ("SparkFun PRT-09279 8-way stacking", 3, {5: 0.95, 20: 0.90}), ("2x18 11 mm stacking, shop.tavir.hu (215 HUF on 2026-12-20, not found again), charged 2.25, SparkFun PRT-16581 list, straight; a stacking 2x18 is listed by opencircuit.shop at 1.50 EUR for two, tail length not stated", 1, {5: 2.25, 20: 2.14})]
v = {}
for b in (5, 20):
    parts = sum(float(r[f"price{b}"]) for r in rows)
    charged = sum(float(o[f"unit{b}"]) * int(o[f"charged{b}"]) for o in bom) / b
    v[b] = dict(parts=parts, part_type_fees=3.07 * ext / b, assembly=joints * 0.0016 + charged - parts,
                setup=(8.18 + 1.53) / b, bare_board={5: .40, 20: .30}[b], connectors=sum(n * u[b] for _, n, u in CONN))
src = dict(parts="sum of parts.csv unit prices (JLCPCB parts search 2026-12-21, delivery/bom_jlc.csv)",
    part_type_fees=f"{ext} extended types x 3.07 per order (jlcpcb.com/help/article/pcb-assembly-price); basic and preferred types free (check for preferred)",
    assembly=f"{joints} joints x 0.0016 for {placed} placements, plus the factory's attrition and minimum quantities above the parts used",
    setup="Economic PCBA setup 8.18 + stencil 1.53 per order (same page)", bare_board="JLC 5 boards to 100x100 mm 2 USD (check)",
    connectors="hand soldered, not from the board factory; per board, quantity x unit price (5 boards / 20 boards), prices read 2026-12-21, LCSC at minimum buy: " + "; ".join(f"{t}: {n} x {u[5]} / {u[20]}" for t, n, u in CONN))
with open("delivery/cost.csv", "w") as f:
    w = csv.writer(f); w.writerow(["item", "usd_board_5", "usd_board_20", "source"])
    for k in v[5]: w.writerow([k, f"{v[5][k]:.3f}", f"{v[20][k]:.3f}", src[k]])
print({b: round(sum(v[b].values()), 2) for b in v}, "joints", joints, "placements", placed, "ext", ext)
for k in v[5]: print(k, round(v[5][k], 3), round(v[20][k], 3))
