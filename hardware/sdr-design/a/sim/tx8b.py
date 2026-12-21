# TX-8 receiving: total power at the port, 100 kHz..200 MHz by FFT, TIA offsets at opposite signs, silent 50 ohm
import numpy as np, math
exec(open("sim/run.py").read())
p={"vos_tiaia":1.6e-3,"vos_tiaib":-1.6e-3,"vos_tiaqa":1.6e-3,"vos_tiaqb":-1.6e-3}
for fc,j in ((13.56e6,"LOW"),(29.7e6,"HIGH"),(6.765e6,"BASE")):
    (ts,v),lo=run("t8"+j,"rx",fc,"Rrf RF_RX 0 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65",["v(rf_rx)"],60e-6,2e-9,params=p,jumper=j,tstart=39e-6)
    N=80000; t=40e-6+np.arange(N)*20e-6/N; x=np.interp(t,ts,v); x-=x.mean()
    X=np.abs(np.fft.rfft(x))*2/N; f=np.arange(len(X))/20e-6
    pw=(X[(f>=1e5)&(f<=200e6)]**2/2/50).sum()
    print("TX-8 rx %s %g MHz: %.1f dBm total, 100 kHz..200 MHz over 20 us"%(j,fc/1e6,10*math.log10(pw*1e3+1e-20)),flush=True)
