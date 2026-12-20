from measure import *
import link_model as m
from types import SimpleNamespace
import pytest
# Fixed envelope coefficients to isolate campaign dependence on prior RX-4.
class Fixed(Design):
    def sample(self,c,measure):
        measure(dict(NOM,at25={},nominal=True))
def clean(unit,c,g,offset):
    row=dict(tx_peak=.316,rx_gain=1000.,noise_dbm=-110.,bands_dbm=[-110.]*4)
    for stage in ['rx','tx']:
        row.update(m.terms(stage,1,0,0,0))
    return row
if __name__=='__main__':
    os.environ['SDR_DESIGN']='mix'
    m.model=clean
    c=6765000
    for prior in [None,-70.]:
        d=Fixed()
        d.quick=False
        if prior:
            d.link_noise[c]=(prior,dict(draw=1))
        r=start()
        m.campaign(d,r,c,'high')
        print('prior',prior,'models',len(r['models']),'max errors',r['worst'],'worst floor',r['models'][0]['signed'][0]['noise_dbm'])
