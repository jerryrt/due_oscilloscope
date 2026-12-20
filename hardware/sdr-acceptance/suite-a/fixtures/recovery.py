from receive import *
from test_rx import test_recovery,fitted
import test_rx
# A peak detector holds evidence of the overload, followed by a short gain dropout.
body=mixer(0).replace('1.65+V(qq)','1.65+V(qq)*(V(mem)>0.05 && abs(time-0.0110666666667)<0.0000028 ? 0 : 1)')+'''
Bdetect detect GND V=abs(V(RF_RX))>0.2 ? 1 : 0
Rdet detect mem 1meg
Cdet mem GND 10n'''
make('recovery',body)
d=design('recovery')
orig=test_rx.transient
readings=[]
def observe(*args,**kwargs):
    data=orig(*args,**kwargs)
    if len(args)>4 and args[4]==11000:
        t,i,q=data
        idx=(t>=.011+1/30000)&(t<.011+3/30000)
        readings.append(fitted(t[idx],i[idx],q[idx]))
    return data
test_rx.transient=observe
for s in (1,2):
    readings.clear()
    u=unit(d,s=s)
    u.quick=True
    u.long_check=True
    r=start()
    test_recovery.__wrapped__(u,r)
    print('ns',10/s,'worst regular dB',r['worst'],'shifted I and Q dB',20*np.log10(readings[1]/readings[0]))
