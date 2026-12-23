from measure import *
from test_limits import full_scale
from test_rx import sampled
# Known pin waveform to test the full scale analyzer in isolation.
make('pinfit','''Vfund A1 n sin(1.65 1.35 100k)
Vres n GND sin(0 .0675 200meg)
Vq A0 GND sin(1.65 1.35 100k)''')
d=design('pinfit')
for s in [1,2,4,8]:
    for w in windows(s):
        u=unit(d,s=s,w=w)
        print('ns',10/s,'window',w,full_scale(u,6765000,'high',1,.00135)[0])
