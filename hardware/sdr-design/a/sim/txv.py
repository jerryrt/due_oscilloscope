# TX-1 at the final amplitude (worst low corner) and TX-3 at worst clock/switch timing, by transient
exec(open("sim/tx.py").read().split('if __name__')[0])
exec(open("sim/corner2.py").read().replace("import csv, math, itertools","import csv"))
exec("H3="+repr(0))
import random, cmath
def timing(fc):
    """clock duty/skew and switch times with the largest 2nd/3rd harmonic (frequency-domain search)"""
    T=1e9/fc; best=None
    for d0,d1,sk in itertools.product((.45,.55),(.45,.55),(-.5,.5)):
        ed=[0,T/4+sk,d0*T,T/4+sk+d1*T,T]
        for ten in itertools.product((1,4),repeat=4):
          for td in itertools.product((1,5.5),repeat=4):
            w=[(ed[p]+ten[p],ed[p+1]+td[p]) for p in range(4)]
            c=lambda n,s: abs(sum(1j**(s*p)*(cmath.exp(-2j*math.pi*n*a/T)-cmath.exp(-2j*math.pi*n*b/T)) for p,(a,b) in enumerate(w)))/n
            h=max(c(2,1),c(2,-1))/max(c(1,1),c(1,-1))
            if best is None or h>best[0]: best=(h,d0,d1,sk,ten,td)
    h,d0,d1,sk,ten,td=best
    ch={0:0,1:1,2:2,3:3}
    d={"duty0":d0,"duty1":d1,"skew":sk*1e-9,"ron":5}
    for p in range(4): d[f"ten_t{p}"]=ten[p]*1e-9; d[f"tdis_t{p}"]=td[p]*1e-9
    return d
def job(a):
    kind,name,fc=a
    try:
        if kind=="low":
            e,_=ends(name,fc,-1); e.pop("ron",None)
            exec_d={f"ten_t{k}":4e-9 for k in range(4)}; exec_d.update({f"tdis_t{k}":1e-9 for k in range(4)})
            for c in "iq": exec_d.update({f"r_ra{c}":22220,f"r_rb{c}":48213,f"r_rk1{c}":7247,f"r_rk2{c}":10100})
            exec_d.update({f"r_rlt{k}":43.43 for k in range(4)}); exec_d["ron"]=15
            e.update(exec_d)
            return f"TX-1 worst low, {name}, 0.85 V: "+fmt(tx(fc,params=e,jumper=name,A=0.85,tag="v_low"))
        return f"TX-3 worst timing {name} {fc/1e6}: "+fmt(tx(fc,params=timing(fc),jumper=name,A=0.85,tag=f"v{name}"))
    except Exception as x: return f"{a} FAIL {str(x)[-300:]}"
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(4) as p:
        for o in p.imap_unordered(job,[("low","BASE",6.765e6),("h","BASE",6.765e6),("h","LOW",13.56e6),("h","HIGH",29.7e6)]): print(o,flush=True)
