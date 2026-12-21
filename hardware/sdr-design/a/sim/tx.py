exec(open("sim/run.py").read())
import sys, time, random
def fft(x):
    N=len(x); j=0
    for i in range(1,N):
        bit=N>>1
        while j&bit: j^=bit; bit>>=1
        j|=bit
        if i<j: x[i],x[j]=x[j],x[i]
    n=2
    while n<=N:
        w=cmath.exp(-2j*math.pi/n); h=n//2; tw=[1]*h
        for k in range(1,h): tw[k]=tw[k-1]*w
        for s in range(0,N,n):
            for k in range(h):
                u=x[s+k]; v=x[s+k+h]*tw[k]; x[s+k]=u+v; x[s+k+h]=u-v
        n*=2
    return x
def tx(fc, params={}, jumper=None, A=0.8, fb=100e3, temp=25, tag="tx", t0=12e-6, tstep=1e-9, Bsign=1):
    extra=f"""Vd0 DAC0 0 SIN(1.65 {A} {fb} 0 0 90)
Vd1 DAC1 0 SIN(1.65 {A} {fb} 0 0 {90-90*Bsign})
Rl RF_TX 0 50"""
    win=1/fb; t=time.time()
    (ts,v),lo=run(tag,"tx",fc,extra,["v(rf_tx)"],t0+win,tstep,opts="method=gear reltol=1e-2 abstol=1e-9 vntol=1e-4 chgtol=1e-13 trtol=10",params=params,jumper=jumper,tstart=t0-1e-7,temp=temp)
    N=1<<16; x=[0]*N; j=0
    for i in range(N):
        tt=t0+win*i/N
        while ts[j+1]<tt: j+=1
        x[i]=complex(v[j]+(v[j+1]-v[j])*(tt-ts[j])/(ts[j+1]-ts[j]),0)
    X=fft(x); amp=lambda f: 2*abs(X[int(round(f*win))%N])/N
    # exact-frequency lines (LO is not on a bin): direct DFT with a flat window correction
    def dft(f):
        return abs(line(ts,v,f,t0,t0+win))
    sig=max(dft(lo+fb),dft(lo-fb)); side=min(dft(lo+fb),dft(lo-fb))
    res={"dbm":10*math.log10(sig**2/2/50*1000),"lo":20*math.log10(dft(lo)/sig+1e-12),"usb":20*math.log10(side/sig+1e-12)}
    # harmonics: scan lines near k*lo within 2 MHz (FFT bins, scalloping bounded by +-1 bin search)
    worst=(-999,0); hk={}
    for k in range(2,int(200e6/lo)+2):
        c=k*lo
        cand=[int(round((c+m*fb)*win)) for m in range(-int(2e6/fb),int(2e6/fb)+1) if c+m*fb<=200e6]
        if not cand: continue
        top=sorted(cand,key=lambda b:-abs(X[b]))[:3]
        val=max(dft(lo*k+round(b/win-c,-3)) for b in top)
        r=20*math.log10(val/sig+1e-12); hk[k]=r
        if r>worst[0]: worst=(r,k)
    res.update(H2=hk.get(2,-999),H3=hk.get(3,-999),worst=worst[0],k=worst[1],secs=time.time()-t)
    return res
def fmt(r): return "%.2f dBm, LO %.1f, other sb %.1f, H2 %.1f H3 %.1f worst %.1f (k=%d) dBc (%.0fs)"%(r["dbm"],r["lo"],r["usb"],r["H2"],r["H3"],r["worst"],r["k"],r["secs"])
if __name__=="__main__":
    print(fmt(tx(float(sys.argv[1]))))
