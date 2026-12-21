# TX-1/TX-3 by transient on delivery/: nominal, worst clock/switch timing, and every worse end together.
import sys, json
exec(open("sim/tx.py").read().split('if __name__')[0])
exec(open("sim/corner2.py").read().replace("import csv, math, itertools","import csv"))
exec("\n".join(open("sim/txv.py").read().split("def job")[0].split("\n")[4:]))
BB=json.load(open("sim/txends.json"))
def chain(sign):
    d={}
    for k in range(4): d[f"ten_t{k}"]=4e-9 if sign<0 else 1e-9; d[f"tdis_t{k}"]=1e-9 if sign<0 else 5.5e-9; d[f"r_rlt{k}"]=43*(1-.01*sign)
    d["ron"]=15 if sign<0 else 5
    return d
F_={6.765e6:"BASE",13.56e6:"LOW",29.7e6:"HIGH"}
def job(a):
    kind,fc=a; name=F_[fc]
    try:
        if kind=="nom": r=tx(fc,jumper=name,A=0.90,tag=f"fn{name}")
        elif kind=="timing": r=tx(fc,params=timing(fc),jumper=name,A=0.90,tag=f"ft{name}")
        else:
            s=1 if kind=="max" else -1
            e,_=ends(name,fc,s); e.pop("ron",None); e.update(BB[kind]); e.update(chain(s))
            r=tx(fc,params=e,jumper=name,A=0.90,tag=f"f{kind}{name}")
        return f"TX {kind} {name} {fc/1e6}: "+fmt(r)
    except Exception as x: return f"{a} FAIL {str(x)[-300:]}"
from multiprocessing import Pool
if __name__=="__main__":
  with Pool(3) as p:
    for o in p.imap_unordered(job,[("min",6.765e6),("max",13.56e6),("timing",29.7e6)]): print("A=0.90",o,flush=True)
