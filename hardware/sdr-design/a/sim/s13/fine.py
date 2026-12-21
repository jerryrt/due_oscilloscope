import subprocess,numpy as np
t=open('../../delivery/circuit.cir').read()
s='* output only\n'+t[:t.index('.subckt sdr')]+t[t.index('Rpe '):t.index('Rpo ')]+t[t.index('Xqdrv '):t.index('Crl ')]+t[t.index('.model dbat'):t.index('.ends sdr')]+t[t.index('.subckt opa'):]
s+='''V5 V5 0 4.5
Vdue d 0 3.3
Rdr d PWR_EN 50
Xqdet od swg DET nsw
Cad DET 0 2.2n
Rod od 0 48k
V1 f1i 0 sin(1.65 amp 100k)
V2 f1q 0 sin(1.65 amp 100k 0 0 90)
Vrail vr 0 3.3
CUT
.temp 25
.control
tran 2.5n 1400u 1000u 2.5n
linearize v(a1) v(swg)
wrdata single.dat v(a1) v(swg)
.endc
.end
'''
s=s.replace("CUT",t[t.index("R1bi "):t.index("Cnqa ")]+t[t.index("R1bq "):t.index("Rai ")])
a=t[t.index(".subckt nsw"):t.index(".model mnsw")]
s=s.replace("A1 nsw","A1 only").replace(".control",a.replace("nsw","only")+".model monly NMOS(LEVEL=1 VTO=1 KP=1 RD=0.3)\n.control")
for v,r,th in [(4.5,.001,.75)]:
 if v==5: pass
 amp=.1
 for k in range(2):
  open("single.cir","w").write(s.replace("amp ",str(amp)+" ").replace("vth_sw=0.75",f"vth_sw={th}").replace("PWR_EN 50",f"PWR_EN {r}").replace("V5 0 4.5",f"V5 0 {v}"))
  subprocess.run(["ngspice","-b","single.cir"],capture_output=True,timeout=60)
  x,y,_,g=np.loadtxt("single.dat").T
  z=np.stack([np.ones_like(x),np.sin(2*np.pi*1e5*x),np.cos(2*np.pi*1e5*x)]).T
  fit=np.linalg.lstsq(z,y,rcond=None)[0]; h=np.linalg.norm(fit[1:])
  for j in [slice(0,80000),slice(80000,None)]:
   b=np.linalg.lstsq(z[j],y[j],rcond=None)[0]; print(20*np.log10(np.std(y[j]-z[j]@b)*2**.5/np.linalg.norm(b[1:])),flush=True)
  print(v,r,th,amp,h,20*np.log10(h/amp),20*np.log10(np.std(y-z@fit)*2**.5/h),g.min(),g.max(),flush=True)
  amp*=1.6/h
 if v==5:s=s.replace("0 0 90","0 0 270")
