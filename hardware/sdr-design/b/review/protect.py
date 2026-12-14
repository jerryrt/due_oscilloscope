"""Envelope screen only. The RF peak and both leakage signs are available
at every instant. This does not model substrate diodes during brownout."""
from math import exp
from itertools import product
# Loaded voltage and unpowered current are separate tests.
def run(dt):
    low,high,current=0.,0.,0.
    for V,mode,order in product((4.5,5,5.25),('reset','idle','rxL','rxH','tx'),(0,1)):
        # Both power-up orders and both power-down orders, with settled
        # holds long enough to arm the 20 ms supervisory delay.
        on=False
        for k in range(4):
            for j in range(int(1000/dt)+1):
                x=j*dt/1000
                a,b=[(x,0.),(1.,x),(1.-x,1.),(0.,1.-x)][k]
                shield,due=(a,b) if order else (b,a)
                local=min(3.424,shield*V)
                control=due*(3.3 if mode.startswith('rx') or mode=='tx' else .15)
                ok=shield*V>=4.25 and control>=3 and local>=3.1
                if k==2 and j==0:on=ok
                if ok:lost=0.
                elif on:lost+=dt
                if on and lost>=20:on=False
                assert not on or (shield>0 and due>0)
                # Permit an injection of either sign even at samples without
                # a switching event. RF bound applies at every frequency.
                for adc in (False,True):
                    cap=(466 if adc else 22)*.945
                    R=(47000 if adc else 10000)*1.011
                    kick=(3.5+2*.1)/cap
                    leak=2e-6/(1/R+1e-6)
                    if adc and on:
                        bottom,top=0.,local
                    elif not adc and due and mode!='reset':
                        bottom,top=(.55*due,2.75*due) if mode=='tx' else (1.65*due,1.65*due)
                    else:
                        bias=0 if adc else 3.3*due*R/(100000+R)
                        bottom,top=-leak,bias+leak
                    low=min(low,bottom-kick)
                    high=max(high,top+kick)
    # For a dead host use no 1 Mohm. Removing the diode load bounds the
    # magnitude with the diode attached. Control pulldowns, 2 uA budget
    # per pin, and the same RF coupling into static control filters or 5 pF stray on serial inputs (assumed).
    for temp in (15,25,35):
        vt=8.617333262e-5*(temp+273.15)
        total=0
        for count,r,c,q in ((2,47000,466,3.5),(2,10000,22,3.5),(3,4700,80000,0),(2,4700,5,0)):
            v=2e-6*r*1.011+(q+.2)/(.945*c)
            total+=count*1e-14*(exp(v/vt)-exp(-v/vt))
        current=max(current,total)
    print(dt,'us',low,high,'V',current*1e6,'uA fixed Is')
for dt in (1.,.5):run(dt)
