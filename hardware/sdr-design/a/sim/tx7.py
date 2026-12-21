# Transmit by transient: DAC held at 500 ks/s, DAC1 1 us after DAC0, 6 V/us edges; lines at the port.
# usage: tx7.py CASE CARRIER_MHZ [f_kHz] [sign]   CASE = nom | min | max
import sys, math, numpy as np
exec(open("sim/run.py").read())
exec(open("sim/corner2.py").read().replace("import csv, math, itertools","import csv"))
NAME={6.78e6:"BASE",13.56e6:"LOW",27.12e6:"HIGH"}
def stair(f,T,A,t0,ph):
    prev=1.65+A*math.cos(ph); pts=[(0,prev)]; k=0
    while t0+k*2e-6<T:
        t=t0+k*2e-6; v=1.65+A*math.cos(2*math.pi*f*t+ph); e=max(abs(v-prev)/6e6,1e-9)
        if t>pts[-1][0]: pts+=[(t,prev),(t+e,v)]
        prev=v; k+=1
    return "PWL("+" ".join(f"{a:.10g} {b:.6f}" for a,b in pts)+")"
def chain(s):
    d={"ron":15 if s<0 else 5,"ron_tm":4.5 if s<0 else 1}
    for k in range(4): d[f"ten_t{k}"]=4e-9 if s<0 else 1e-9; d[f"tdis_t{k}"]=1e-9 if s<0 else 5.5e-9; d[f"r_rlt{k}"]=43*(1-.01*s)
    for c in "iq":
        d.update({f"r_ra{c}":22000*(1-.011*s),f"r_rb{c}":68100*(1+.011*s),f"r_rk1{c}":5230*(1+.011*s),f"r_rk2{c}":10000*(1-.011*s)})
    return d
if __name__=="__main__":
    case,fc=sys.argv[1],float(sys.argv[2])*1e6
    f=float(sys.argv[3])*1e3 if len(sys.argv)>3 else 31250.; sg=int(sys.argv[4]) if len(sys.argv)>4 else 1
    name=NAME[fc]; P={}; temp=25
    if case!="nom":
        s=1 if case=="max" else -1
        P,_=ends(name,fc,s); P.pop("ron",None); P.pop("r_rlt0",None); P.pop("cio_a",None); P.update(chain(s)); temp=35
    T0=12e-6; win=1/f; T=T0+win; A=0.9
    ex=f"Vd0 DAC0 0 {stair(f,T,A,1e-7,0)}\nVd1 DAC1 0 {stair(f,T,A,1.1e-6,sg*math.pi/2)}\nRl RF_TX 0 50"
    tag=f"t{case}{int(fc/1e6)}_{int(f/1e3)}_{sg}"
    (ts,v),lo=run(tag,"tx",fc,ex,["v(rf_tx)"],T,1e-9,params=P,jumper=name,temp=temp,tstart=T0-1e-7)
    ts=np.array(ts); v=np.array(v); N=int(round(win/0.25e-9)); t=T0+np.arange(N)*win/N; x=np.interp(t,ts,v)
    dft=lambda fr:abs(2*np.mean(x*np.exp(-2j*math.pi*fr*t)))        # exact for lines 1/win apart
    sig=dft(lo+sg*f); dbm=10*math.log10(sig**2/100*1e3)
    lofs=20*math.log10(dft(lo)/sig); sb=20*math.log10(dft(lo-sg*f)/sig)
    im=max((20*math.log10(dft(lo+m*(k*500e3+q*f))/sig),m*(k*500e3+q*f)) for k in range(1,5) for q in (-1,1) for m in (-1,1) if k*500e3+q*f<=2e6)
    n=np.arange(N); a=[0.35875,0.48829,0.14128,0.01168]
    w=a[0]-a[1]*np.cos(2*math.pi*n/N)+a[2]*np.cos(4*math.pi*n/N)-a[3]*np.cos(6*math.pi*n/N)
    Z=4; X=np.abs(np.fft.rfft(x*w,Z*N))*2/w.sum(); df=1/(Z*win); worst=(-999,0,0); H={}
    for k in range(2,int(200e6/lo)+2):
        i0=max(int((k*lo-2e6)/df),0); i1=int(min(k*lo+2e6,200e6)/df)+1
        if i1<=i0: continue
        j=i0+int(np.argmax(X[i0:i1])); r=20*math.log10(X[j]/sig); H[k]=r
        if r>worst[0]: worst=(r,k,j*df)
    print("TX %s %s %g MHz f=%+.2f kHz A=%.2f: %.2f dBm, LO %.1f, other sb %.1f, H2 %.1f H3 %.1f, worst harmonic line %.1f dBc (k=%d, %.3f MHz), worst image <=2 MHz %.1f dBc (%+.0f kHz)"%(
        case,name,fc/1e6,sg*f/1e3,A,dbm,lofs,sb,H.get(2,-999),H.get(3,-999),worst[0],worst[1],worst[2]/1e6,im[0],im[1]/1e3),flush=True)
