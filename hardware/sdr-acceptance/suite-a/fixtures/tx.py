from measure import *
from transmit import corrected,raw
from test_tx import spectrum
from signals import tx
import pytest
def transmitter(bias,spur=0):
    return f'''Btx RF_TX GND V=.55*((V(DAC0)-1.65-{bias})*cos(2*pi*fc*time)-(V(DAC1)-1.65)*sin(2*pi*fc*time))+{spur}*sin(2*pi*28*fc*time)
Bload V5 GND I=V(TXEN)>2 ? 0.085+0.2*(V(DAC0)-1.65) : 0'''
if __name__=='__main__':
    c=6765000
    for name,a,b in [('bias',.6,.12),('maxdac',.9,0)]:
        make(name,transmitter(b,.0035),amplitude=a)
        d=design(name)
        for scale in [1,2]:
            u=unit(d,s=scale)
            print(name,scale,'raw',raw(u,c,30000))
            try:
                rec,lo,ma,f,x=corrected(u,c,30000)
                print('corrected mA',ma,'x',x,'harmonic 28',rec.peaks[26],'wanted',abs(rec.line(lo+f)), 'ratio',rec.peaks[26][1]/abs(rec.line(lo+f)))
            except pytest.skip.Exception as e:
                print('not run',e)
