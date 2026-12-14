"""Small-signal amplitude sweeps on coherent FFT bins."""
import numpy as np
from check import lo
from core import termination
from paired import paired
from signals import hold,transient,rf_step

AM=(530000,750000,1000000,1350000,1705000)


def source(frequencies,peak):
    # Schroeder phases for a low crest factor on an equally spaced grid.
    lines=[]
    node='src'
    n=len(frequencies)
    for k,hz in enumerate(frequencies):
        tail='0' if k==n-1 else f'tone{k}'
        phase=-180*k*(k-1)/n
        lines.append(f'Vtone{k} {node} {tail} SIN(0 {2*peak} {hz} 0 0 {phase})')
        node=tail
    return '\n'.join(lines)+'\nRsrc src RF_RX 50\n'


@paired
def group(d,c,g,offsets,peak,broadcast):
    drive=d.drive('rx',c,g)
    frequencies=offsets if broadcast else [lo(drive)+f for f in offsets]
    duration=1000 if broadcast else 200
    nodes=('v(filt) ' if broadcast else '')+'v(a1) v(a0)'
    src=source(frequencies,peak)+hold(drive)+'\n'+termination(d,'rx')
    data=transient(d,drive,src,nodes,duration=duration,step=rf_step(c))
    if data[-2:].min()<.05 or data[-2:].max()>3.15:
        return None
    pins=data[1:2] if broadcast else data[1:]
    bins=np.abs(offsets)*duration//1000000
    assert np.all(bins*1000000==np.abs(offsets)*duration)
    values=2*abs(np.fft.rfft(pins,axis=1)[:,bins])/pins.shape[1]/peak
    return dict(zip(offsets,values.T))


def validated(values,checks):
    # Fall back to the original single-tone sweep on disagreement.
    if values is None:
        return False
    return all(np.allclose(values[f],expected,rtol=.001,atol=1e-12)
               for f,expected in checks.items())
