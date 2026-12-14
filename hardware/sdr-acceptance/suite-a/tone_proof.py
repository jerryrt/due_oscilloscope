"""Exercise the actual batched sweeps including fallback and refinement."""
import os,tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from core import Design,ROOT,instance
from prove import fixture
from test_limits import filter_pair,test_broadcast
from test_rx import BAND,level,response,test_rx_flat
from tones import AM,group,validated


def check(path,broken,scale):
    d=Design()
    d.quick=False
    c=6765000
    unit=instance(d,c,5,25,(),(),scale)
    unit.screen=False
    g='low'
    # Compare both pins of a translated receiver and the direct filter output.
    offsets=tuple(BAND)
    rx=group(unit,c,g,offsets,level(g)/np.sqrt(len(offsets)),False)
    am=group(unit,c,g,AM,50e-6/np.sqrt(len(AM)),True)
    assert rx is not None and am is not None
    if scale==1:
        drive=d.drive('rx',c,g)
        def single(f):
            if f in AM:
                return filter_pair(d,c,drive,5,25,(),f,scale)[0]/50e-6
            return abs(response(unit,c,g,f))
        points=(*AM,10000,30000,60000,100000)
        expected=dict(zip(points,map(single,points)))
        errors=[np.max(abs((am if f in AM else rx)[f]/v-1)) for f,v in expected.items()]
        print('relative errors',errors,flush=True)
        assert max(errors)<.001
        assert not validated(rx,{10000:expected[10000]*1.01})
    for fn in (test_broadcast,test_rx_flat):
        result=dict(worst=None)
        fn.__wrapped__(unit,result)
        print(fn.__name__,scale,broken,result['worst'],flush=True)
        assert (result['margin']<0)==broken


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path=fixture(tmp)
        os.environ['SDR_DESIGN']=str(path)
        net=path/'circuit.cir'
        orig=net.read_text().replace('V(FILT,GND)','2*cos(2*pi*6765000*time)*V(RF_RX,GND)')
        import test_rx
        test_rx.GAINS=('low',)
        for broken in (False,True):
            circuit=orig.replace('Ri     ni    A1  {r_out}', 'Ri ni A1 1k\nCi A1 0 '+('6.3662n' if broken else '159.155p'))
            if not broken:
                hp=[]
                prev='RF_RX'
                for k in range(4):
                    hp.extend([f'E{k} b{k} 0 {prev} 0 1',f'C{k} b{k} o{k} 23.526p',f'R{k} o{k} 0 1k'])
                    prev=f'o{k}'
                circuit=circuit.replace('Efilt  FILT  GND RF_RX GND 1','\n'.join(hp)+'\nEfilt FILT 0 o3 0 1')
            net.write_text(circuit)
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(lambda scale:check(path,broken,scale),(1,2)))
