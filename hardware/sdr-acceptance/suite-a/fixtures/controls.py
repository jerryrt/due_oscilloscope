from measure import *
from test_limits import test_dac_load
from signals import inactive
import pytest
for ohms,pf in [(5000,50),(4999,50),(5000,50.01)]:
    name=f'parallel{ohms}_{pf}'
    make(name,f'Ri DAC0 GND {ohms}\nCi DAC0 GND {pf}p\nRq DAC1 GND 10k')
    d=design(name)
    r=start()
    try:
        test_dac_load(d,r)
        print(ohms,pf,'pass',r['worst'])
    except AssertionError:
        print(ohms,pf,'fail',r['worst'])
make('bins','V1 RF_RX GND SIN(0 .003 10k)\nV2 RF_TX GND SIN(0 .0033 11k)')
d=design('bins')
for s in [1,2]:
    with pytest.raises(pytest.skip.Exception,match='unresolved'):
        inactive(unit(d,s=s),6765000,'idle','low')
