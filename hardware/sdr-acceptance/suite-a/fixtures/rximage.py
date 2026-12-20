from measure import *
from test_rx import apertures,image_ratio
c=6765000
f=30000
# 65 MHz + f aliases to f at the ADC. Spill only at high supply.
make('image','''Vi A1 n SIN(1.65 .16 30k 0 0 90)
Vq A0 GND SIN(1.65 .16 30k)
Bs n GND V=.014*(V(V5)-5)*cos(2*pi*65030000*time)''')
d=design('image')
print('direct 500 ks/s',.0035/(.32+.0035))
for s in (1,2,4,8):
    a,b=apertures(unit(d,c,s),c,'high',f,.00016)
    for w in windows(s):
        u=instance(d,c,5.25,25,(),(),s,w)
        i,q=apertures(u,c,'high',f,.00016)
        print(10/s,'ns w',w,'image',image_ratio(np.eye(2),f,i,q),'I',i)
