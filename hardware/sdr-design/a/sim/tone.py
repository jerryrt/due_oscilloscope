# TX-8 with the self-calibration test tone on (CLK2 square at carrier + 30 kHz), receiving.
exec(open("sim/run.py").read())
for fc,j in ((6.765e6,"BASE"),(29.7e6,"HIGH")):
    o,lo=drive("rx",fc)
    f2=lo+30e3; per=1/f2
    o2=o.replace("Vclkt clktone 0 0",f"Vclkt clktone 0 PULSE(0 3.3 0 1.7n 1.7n {per/2-1.7e-9:.12g} {per:.12g})")
    drive=(lambda o3,l3: (lambda *a,**k:(o3,l3)))(o2,lo); 
    p={"vos_tiaia":1.6e-3,"vos_tiaib":-1.6e-3,"vos_tiaqa":1.6e-3,"vos_tiaqb":-1.6e-3}
    (ts,v),_=run("tn"+j,"rx",fc,"Rrf RF_RX 0 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65",["v(rf_rx)"],110e-6,2e-9,params=p,jumper=j,tstart=60e-6)
    pw=0;lines=[]
    freqs=[f2*k for k in range(1,8) if f2*k<=200e6]+[lo*k for k in range(1,8) if lo*k<=200e6]
    for f in freqs:
        a=abs(line(ts,v,f,ts[-1]-1/30e3,ts[-1])); pw+=a*a/2/50
    a=abs(line(ts,v,f2,ts[-1]-1/30e3,ts[-1]))
    print("TX-8 rx+tone %s %g: tone %.1f dBm, total with LO lines %.1f dBm"%(j,fc/1e6,10*math.log10(a*a/2/50*1e3),10*math.log10(pw*1e3)),flush=True)
    exec(open("sim/run.py").read())
