from make import make
from core import Design,instance,CARRIERS,windows
import numpy as np, os, math
from pathlib import Path
from check import checked
from signals import NOM
def design(name):
    os.environ['SDR_DESIGN']=str(Path(name).resolve())
    d=checked()
    d.quick=False
    return d
def unit(d,c=6765000,s=1,w=0):
    u=instance(d,c,5,25,(),(),s,w)
    u.long_check=False
    u.minima={}
    return u
def start():
    return dict(worst=None,margin=None,_scores=[])
if __name__=='__main__':
    d=design('trap')
    f,i,j=d.simulate(NOM,d.drive('tx',6765000,'low'),'Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65','ac lin 3 100k 101k','i(vprobe)')
    print('TX-4 Hz, R, C in pF',np.c_[f,-1/i,-j/(2*np.pi*f)*1e12])
    d=design('clock')
    print(d.drive('rx',6766000,'high','LOW'))
    print(d.drive('tx',29700000,'low'))
    t,x=d.simulate(NOM,d.drive('tx',29700000,'low'),'','tran 2n 10u','v(txen)')
    print('TXEN rising edges per 10 us',sum((x[1:]>1.65)&(x[:-1]<=1.65)))
