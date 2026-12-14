from measure import *
from ramp import sequence
from signals import hold,transient
p=make('series','''Rpd TXEN GND 10k
Ba A1 GND V=(V(TXEN)>1 && V(TXEN)<2 ? .8 : 0)*V(V5)
Ra A0 GND 10k''')
drive=p/'drive.py'
drive.write_text(drive.read_text().replace('Vtxen TXEN 0','Vtxen drv 0').replace("a.mode == 'tx'","a.mode == 'rx'").replace('    print(f"Vgain','    print("Rout drv TXEN 10")\n    print(f"Vgain'))
d=design('series')
u=unit(d)
drive=d.drive('rx',6765000,'high')
drive+='\n'+hold(drive)
pins=['A0','A1','DAC0','DAC1']+d.controls
src='Vrf src 0 SIN(0 2 6765000)\nRsrc src RF_RX 50\nRload RF_TX 0 50\n'+'\n'.join(f'Rpin{k} {pin} 0 1meg' for k,pin in enumerate(pins))
for step in [10,5]:
    for targets in [pins,pins+['drv']]:
        text=sequence(drive,targets,5,True,False)
        t,x,y=transient(u,text,src,'v(txen) v(a1)',0,5000,step,dict(NOM,external=True))
        print('step',step,'targets',targets,'TXEN range',x.min(),x.max(),'A1 max',y.max())
