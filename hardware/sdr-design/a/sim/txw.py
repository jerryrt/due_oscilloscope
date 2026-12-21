# TX-1 combined worst cases by transient
exec(open("sim/tx.py").read().split('if __name__')[0])
exec(open("sim/corner2.py").read().replace("import csv, math, itertools","import csv"))
def chain(sign):
    d={}
    for h in "t":
        for k in range(4):
            d[f"ten_t{k}"]=4e-9 if sign<0 else 1e-9; d[f"tdis_t{k}"]=1e-9 if sign<0 else 5.5e-9
    for c in "iq":
        d[f"r_ra{c}"]=22000*(1-.01*sign); d[f"r_rb{c}"]=48700*(1+.01*sign); d[f"r_rk1{c}"]=7320*(1+.01*sign); d[f"r_rk2{c}"]=10000*(1-.01*sign)
    for k in range(4): d[f"r_rlt{k}"]=43*(1-.01*sign)
    d["ron"]=15 if sign<0 else 5
    return d
def job(a):
    name,fc,sign=a
    e,delta=ends(name,fc,sign); e.pop("ron",None); e.update(chain(sign))
    try: r=tx(fc,params=e,jumper=name,tag=f"w{name}{'p' if sign>0 else 'm'}")
    except Exception as x: return f"{a} FAIL {str(x)[-300:]}"
    return f"TX worst {name} {fc/1e6} {'max' if sign>0 else 'min'} (filter alone {delta:+.2f} dB): "+fmt(r)
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(4) as p:
        for o in p.imap_unordered(job,[("HIGH",29.7e6,1),("HIGH",29.7e6,-1),("BASE",6.765e6,-1),("LOW",13.56e6,1)]): print(o,flush=True)
