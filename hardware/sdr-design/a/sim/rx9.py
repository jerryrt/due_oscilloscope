# RX-9 on the drive file's synthesis: every 997 Hz-spaced carrier group, and N/VCO limits
import runpy, sys, io
src=open("delivery/drive.py").read().split("p = argparse")[0]; exec(src)
err=0; step=0; prev=None; f=6.765e6
while f<=29.7e6:
    g=[synth(f+k*500) for k in range(5)]
    err=max(err,max(abs(x-(f+k*500)) for k,x in enumerate(g))); step=max(step,max(abs(b-a) for a,b in zip(g,g[1:])))
    n=int(870e6//f); n-=n%2; n=min(n,126)
    assert 600e6<=n*f<=900e6 and n<=127, (f,n,n*f)
    f+=9973
print("max |lo-asked| %.3f Hz, max step %.1f Hz"%(err,step))
