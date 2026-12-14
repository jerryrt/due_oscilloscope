from measure import *
from transmit import corrected,spectra,IDENTITY
import pytest
# Q path is 5 percent too strong. Reducing it fits exactly within the DAC range.
make('legal','Btx RF_TX GND V=.35*((V(DAC0)-1.65)*cos(2*pi*fc*time)-1.05*(V(DAC1)-1.65)*sin(2*pi*fc*time))',amplitude=.9)
c=6765000
d=design('legal')
for scale in (1,2):
    u=unit(d,s=scale)
    try:
        corrected(u,c,30000)
    except pytest.skip.Exception as e:
        print('skipped',scale,e)
    for x in [IDENTITY,(0,0,1/1.05,0)]:
        rec,lo,ma=spectra(u,c,30000,'low',x)
        a,b,l=[abs(rec.line(c+hz)) for hz in [30000,-30000,0]]
        print('step',2/scale,'Q scale',x[2],'wanted dBm',10+20*np.log10(a),'image dBc',20*np.log10(b/a),'LO dBc',20*np.log10(l/a))
