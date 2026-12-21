# TX-8 while receiving: LO leakage at the port from TIA offsets (opposite signs), silent 50 ohm load
exec(open("sim/run.py").read())
for fc,j in ((6.765e6,"BASE"),(29.7e6,"HIGH")):
    p={"vos_tiaia":1.6e-3,"vos_tiaib":-1.6e-3,"vos_tiaqa":1.6e-3,"vos_tiaqb":-1.6e-3}
    (ts,v),lo=run("t8"+j,"rx",fc,"Rrf RF_RX 0 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65",["v(rf_rx)"],60e-6,2e-9,params=p,jumper=j,tstart=49e-6)
    pw=0;lines=[]
    for k in range(1,8):
        if k*lo<=200e6:
            a=abs(line(ts,v,k*lo,50e-6,60e-6)); pw+=a*a/2/50; lines.append(round(10*math.log10(a*a/2/50*1e3+1e-20),1))
    print("TX-8 rx %s %g: LO and harmonics %s dBm, sum %.1f dBm"%(j,fc/1e6,lines,10*math.log10(pw*1e3+1e-20)),flush=True)
