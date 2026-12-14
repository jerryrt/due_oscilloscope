from measure import *
from signals import dac
from transmit import Record
c=6765000
d=design('bias')
src=dac(.6,30000,stop=200,bias=(.11994683856226285,.0009053013620675253),phase=2.522666655259886e-7,scale=1.000000024206858)+'\nRbench_tx RF_TX 0 50\nRbench_rx RF_RX 0 50'
# This circuit has no memory. Shift the steady PWL sample pattern to start at t=0.
# Instead use the second 100 us period, avoiding any initial step.
t,v=d.simulate(NOM,d.drive('tx',c,'low'),src,'save v(rf_tx)\ntran .1n 200u 99.999u .1n','v(rf_tx)')
ts=100e-6+np.arange(1000000)*1e-10
rec=Record(ts,np.interp(ts,t,v))
a,b=abs(rec.line(28*c)),abs(rec.line(c+30000))
print('0.1 ns harmonic, wanted, ratio',a,b,a/b)
