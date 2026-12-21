# RX-6, 13.56 MHz low gain, 400 kHz, with the worse ends of the receive low-pass parts (by the sign of their effect)
exec(open("sim/rxfinal.py").read().split('if __name__')[0])
import csv
P={}
for r in csv.DictReader(open("delivery/parts.csv")):
    k=r["param"]
    # parts that set the low-pass: a high corner is the worse end
    for pre in ("c_c1a","c_c2a","c_c1b","c_c2b","c_cd2","c_cd4","c_cf","r_r1a","r_r2a","r_r1b","r_r2b","r_rf","r_rd2","r_rd4","r_ro"):
        if k.startswith(pre) and not k.startswith(("r_rfb","r_rfi","c_cfi")): P[k]=float(r["min"])
_run=run
def run(*a,**k): k["params"]=P; return _run(*a,**k)
print(len(P),"parts at min;",rx6(13.56e6,"low",400e3,"mw").replace("RX-6","RX-6 worse ends"),flush=True)
