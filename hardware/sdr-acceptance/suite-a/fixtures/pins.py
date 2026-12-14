from measure import *
from signals import transient
from test_system import peak_current
def run():
    d=design('pins')
    drive='.param jumper=0\nVrail V5 0 PWL(0 0 1m 0 2m 5 3m 5 4m 0 5m 0)'
    src='Vrf src 0 SIN(0 2 6765000)\nRsrc src RF_RX 50\nRload RF_TX 0 50\n'+'\n'.join(f'Rpin{k} {pin} 0 1meg' for k,pin in enumerate(['A0','A1','DAC0','DAC1','TXEN','GAIN']))
    for step in [10,5,2.5,.05]:
        t,x=transient(unit(d),drive,src,'v(a1)',0,5000 if step>=2.5 else 10,step,dict(NOM,external=True))
        print(step,len(t),x.min(),x.max(),x[100:105])
if __name__=='__main__':
    make('pins','Vpin ni GND SIN(1.65 1.95 400meg)\nRi ni A1 100k')
    run()
