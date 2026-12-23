from receive import *
from test_rx import wave
c=6765000
body=mixer(0).replace('31.62278','21').replace('Vspur spur GND sin(0 0 200meg)','Vspur spur GND sin(0 .055 10k 0 0 90)\nVspurq spurq GND sin(0 .055 10k)').replace('1.65+V(qq)','1.65+V(qq)+V(spurq)')
make('gain',body)
d=design('gain')
for s in (1,2):
    for w in windows(s):
        u=unit(d,s=s,w=w)
        for f in (-10000,10000):
            t,i,q=wave(u,c,'low',f,0)
            ref=2*np.mean(np.array([i,q])*np.exp(-2j*np.pi*f*t),axis=1)/(.135/10**1.5)
            measured=response(u,c,'low',f)
            print(10/s,w,f,'suite dB',20*np.log10(abs(measured)),'incremental dB',20*np.log10(abs(measured-ref)))
