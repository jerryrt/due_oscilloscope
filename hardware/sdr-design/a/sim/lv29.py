# Can a capacitor at the mixer common or other leg resistance narrow the 29.7 MHz level spread?
exec(open("sim/level.py").read().rsplit('if __name__',1)[0])
def job(a):
    ccom,leg=a; fc=29.7e6; p=F["560_HIGH"][1]; lo,hi=fundcorners(fc); r=[]
    for tag,c,pick,ron in (("min",lo,min,15),("max",hi,max,5)):
        r.append(sim(f"c{int(ccom*1e12)}_{leg}_{tag}",fc,100e3,lc(p,fc,pick),c[1],c[2],c[3],ron,ccom=ccom,leg=leg)["sig_dBm"])
    return f"Ccom {ccom*1e12:.0f} pF leg {leg}: {r[0]:.2f} .. {r[1]:.2f} dBm, spread {r[1]-r[0]:.2f} dB"
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(6) as pool:
        for o in pool.map(job,[(0,10),(0,2),(33e-12,10)]): print(o,flush=True)
