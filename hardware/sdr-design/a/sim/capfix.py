import sys; sys.path.insert(0,'sim'); from rxlin import *
S={"c1a":(2.4e-10,2.2e-10),"c2a":(2.2e-10,2.0e-10),"c1b":(5.6e-10,5.1e-10),"c2b":(8.2e-11,7.5e-11)}
NEW={f"c_{k}{c}":v[1] for k,v in S.items() for c in "iq"}
if __name__=="__main__":
    fc=6.765e6
    for gain in ("low","high"):
        for label,P0 in (("old",{}),("new",NEW)):
            rows=[dict(r) for r in R]
            for r in rows:
                if r["param"] in P0:
                    f=P0[r["param"]]/float(r["nominal"])
                    for k in ("nominal","min","max"): r[k]=str(float(r[k])*f)
            with Pool(4) as p:
                J=[(fc,gain,dict(P0,**{r["param"]:float(r[e])}),5,25,f"c{i}{e}") for i,r in enumerate(rows) if r["min"]!=r["max"] for e in ("min","max")]
                res=p.map(gains,J,chunksize=4)
            out=[]
            names=[r for r in rows if r["min"]!=r["max"]]
            for fig,up in (("flatmin",False),("a400",True),("g10min",False),("g10max",True)):
                P=dict(P0)
                for i,r in enumerate(names):
                    lo,hi=res[2*i][fig],res[2*i+1][fig]; e="min" if (lo-hi)*(1 if up else -1)>1e-9 else "max"
                    P[r["param"]]=float(r[e])*(1+float(r["tc_ppm_c"] or 0)*1e-5*(1 if e=="max" else -1))
                out.append("%s %.2f"%(fig,gains((fc,gain,P,4.5,35,"cw"))[fig]))
            print(gain,label,out,flush=True)
