# DAC network in front of a TLV9064 follower. Independent endpoint screen.
# 4 pF of traces, 6 pF of amplifier input, no switch conductance in off mode.
from math import pi
from itertools import product
for active in (False,True):
    rmin,cmax=1e9,0.
    for pull,shunt,ron,sw in product((9890,10110),(23.625,26.375),(0,4.5),((7.5,12) if active else (3.5,6))):
        for k in range(1,251):
            w=2*pi*k*1000
            y=1/pull+1j*w*(shunt+sw+4)*1e-12
            if active:y+=1/(ron+1/(1j*w*6e-12))
            rmin=min(rmin,1/y.real)
            cmax=max(cmax,y.imag/w*1e12)
    print('tx' if active else 'rx',rmin,'ohm',cmax,'pF')
