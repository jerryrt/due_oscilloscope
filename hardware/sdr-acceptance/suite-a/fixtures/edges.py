"""Check the TX-8 edge mechanism independently of the circuit integration."""
import numpy as np
for f,a in ((9500,.006),(10500,.00323)):
    for ms in (1,2,4):
        t=np.arange(ms*500000)*2e-9
        x=a*np.sin(2*np.pi*f*t)
        lines=np.fft.rfft(x)*2/len(t)
        mw=10*np.sum(abs(lines[10*ms:200000*ms+1])**2)
        print(f,ms,'ms',mw,'mW',10*np.log10(mw),'dBm', 'pass' if mw<=1e-4 else 'fail')
