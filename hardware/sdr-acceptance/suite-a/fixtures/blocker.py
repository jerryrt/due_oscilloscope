from measure import *
from test_rx import wave,response
c=6765000
body=Path('gain/circuit.cir').read_text().split('Rsup V5 GND 1k')[1].split('.ends')[0].replace('318p','3.98n').replace('.055','.14')
make('blocker',body)
d=design('blocker')
for s in (1,2):
    u=unit(d,s=s)
    g='low'
    gain=max(abs(response(u,c,g,10000,True)))
    actual=21/(1+(2*np.pi*10000*3.98e-6)**2)
    ref,*baseline=wave(u,c,g,0,0,native=True,allow_clip=True)
    for level in [gain,actual]:
        t,*v=wave(u,c,g,400000,1.35/level,native=True,allow_clip=True)
        peaks=[max(np.max(abs(a-np.interp(t,ref,b))),np.max(abs(b-np.interp(ref,t,a)))) for a,b in zip(v,baseline)]
        print('step',10/s,'gain',level,'peaks',peaks)
