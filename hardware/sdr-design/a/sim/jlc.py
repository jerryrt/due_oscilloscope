# JLCPCB parts search (public endpoint of jlcpcb.com/parts); responses kept in sim/jlc/.
import json, sys, time, urllib.request, os, hashlib
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
def q(**body):
    body.setdefault("currentPage", 1); body.setdefault("pageSize", 100)
    key = hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
    f = f"sim/jlc/{key}.json"
    if not os.path.exists(f):
        r = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        d = urllib.request.urlopen(r, timeout=30).read()
        open(f, "wb").write(d); time.sleep(0.3)
    p = json.load(open(f))["data"]["componentPageInfo"]
    return p.get("list") or [], p.get("total", 0)
def brief(c):
    pr = sorted(c["componentPrices"], key=lambda x: x["startNumber"])
    return (c["componentCode"], c["componentLibraryType"], bool(c.get("preferredComponentFlag")), c["stockCount"],
            [(x["startNumber"], x["productPrice"]) for x in pr[:4]], c["componentModelEn"], c.get("describe", ""), c.get("minPurchaseNum"), c.get("lossNumber"), c.get("leastPatchNumber"))
