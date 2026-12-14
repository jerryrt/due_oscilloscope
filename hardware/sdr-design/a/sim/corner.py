# All 2^10 tolerance corners (L +-5 %, C +-5 %) of each filter; also Q 15..50.
import itertools, json, math, sys
exec(open("sim/filt.py").read().split('if __name__')[0])
from multiprocessing import Pool
out=json.load(open("sim/filt.json"))
def metrics(name,p):
    def g(fs): return [gain(f,p) for f in fs]
    car={'BASE':[6.765e6],'LOW':[6.765e6,13.56e6],'HIGH':[13.56e6,29.7e6]}[name]
    r={}
    for fc in car:
        side=g([fc-1e5,fc,fc+1e5]); r[f"loss@{fc/1e6}"]=-min(side)
        for n in range(2,int(200e6//fc)+1):
            lines=[gain(min(200e6,n*fc+d),p) for d in (-2e6,-1e6,-3e5,0,3e5,1e6,2e6)]
            r[f"H{n}@{fc/1e6}"]=min(side)-max(lines)
        r[f"AM@{fc/1e6}"]=min(side)-max(g(AM))
    return r
def run(key):
    name=key.split('_')[1]; p=out[key][1]; worst={}
    for sg in itertools.product((-1,1),repeat=10):
        m=metrics(name,[v*(1+0.05*s) for v,s in zip(p,sg)])
        for k,v in m.items():
            w=max if k.startswith('loss') else min
            worst[k]=w(worst.get(k,v),v)
    return key,metrics(name,p),worst
if __name__=="__main__":
    with Pool() as pool:
        for key,nom,w in pool.map(run,list(out)):
            keys=[k for k in w if k.startswith(('loss','AM','H2','H3'))]
            print(key, {k:(round(nom[k],1),round(w[k],1)) for k in keys}, "min Hn>3:",round(min(v for k,v in w.items() if k[0]=='H' and not k.startswith(('H2','H3'))),1))
