exec(open("sim/run.py").read())
ex="Vd0 DAC0 0 SIN(1.65 0.85 100k 0 0 90)\nVd1 DAC1 0 SIN(1.65 0.85 100k)\nRl RF_TX 0 50"
(ts,a,b,c,d,y,io),lo=run("dbg","tx",6.765e6,ex,["v(x1.v0)","v(x1.v2)","v(filt)","v(rf_tx)","v(x1.yi)","v(x1.ioi)"],22e-6,1e-9,jumper="BASE",tstart=12e-6)
for n,v in zip(("v0","v2","filt","port","yi","ioi"),(a,b,c,d,y,io)): print(n,"%.3f..%.3f"%(min(v),max(v)))
print("v0-v2 100k amp",abs(line(ts,[p-q for p,q in zip(a,b)],100e3,12e-6,22e-6)))
