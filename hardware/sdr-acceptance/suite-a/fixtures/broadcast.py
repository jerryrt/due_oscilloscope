from measure import *
from test_limits import filter_pair
lo,hi=1705000,29700000
ratio=10**(-30.04/20)
pole=math.sqrt((1-ratio)/(ratio/lo**2-1/hi**2))
cap=1/(2*np.pi*1000*pole)
make('highpass',f'''C1 RF_RX x {cap}
R1 x GND 1k
E1 y GND x GND 1
C2 y FILT {cap}
R2 FILT GND 1k
V1 A1 GND 1.65
V0 A0 GND 1.65'''.replace('C1 RF_RX','Ein buf GND RF_RX GND 1\nC1 buf'))
d=design('highpass')
drive=d.drive('rx',hi,'low')
f,x,y=d.simulate(NOM,drive,'Vsig src 0 AC 2\nRsrc src RF_RX 50','ac lin 3 1705k 29700k','v(filt)')
a,_,b=np.hypot(x,y)
print('Hz',f,'exact dB',20*np.log10(ratio),'AC dB',20*np.log10(a/b))
for s in (1,2,4):
    a,b=[np.array(filter_pair(d,hi,drive,5,25,(),hz,s)) for hz in (lo,hi)]
    print('step ns',5/s,'v',a,b,'dB',20*np.log10(a/b))
