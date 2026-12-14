from core import campaign,resolution
from journal import cached
from ramp import sequence
import itertools
import numpy as np
import pytest
from core import CARRIERS,track
from signals import transient,rf_step
from test_rx import GAINS,noise,response,wave


def peak_current(data,t):
    """Largest sliding 100 us mean of the piecewise linear absolute currents."""
    if np.ndim(t)==0:
        t=np.arange(data.shape[1])*t*1e-9
    width=100e-6
    if t[-1]-t[0]<width or np.any(np.diff(t)<=0):
        raise ValueError("invalid current trace")
    if len(t)>2000000 and t[-1]-t[0]>3*width:
        # Overlap by a full window plus its bracketing knots. This keeps
        # temporary arrays local even for tens of millions of solver steps.
        mid=len(t)//2
        left=t.searchsorted(t[mid]-width)-1
        right=t.searchsorted(t[mid]+width)+1
        if left>0 and right<len(t):
            return max(peak_current(data[:,:right],t[:right]),
                       peak_current(data[:,left:],t[left:]))
    # Insert zeroes before taking magnitudes, even when a step spans a reversal.
    breaks=[t]
    for row in data:
        idx=np.flatnonzero(row[1:]*row[:-1]<0)
        if len(idx):
            breaks.append(t[idx]-row[idx]*(t[idx+1]-t[idx])/(row[idx+1]-row[idx]))
    grid=np.unique(np.concatenate(breaks)) if len(breaks)>1 else t
    y=sum(abs(np.interp(grid,t,row)) for row in data)
    q=np.r_[0.,np.cumsum((y[1:]+y[:-1])*.5*np.diff(grid))]
    def integral(x):
        i=np.maximum(0,grid.searchsorted(x)-1)
        return q[i]+.5*(x-grid[i])*(y[i]+np.interp(x,grid,y))
    # Between knots the derivative is linear. Test its interior maxima too.
    start=np.union1d(grid[grid<=t[-1]-width],grid[grid>=t[0]+width]-width)
    slope=np.interp(start+width,grid,y)-np.interp(start,grid,y)
    idx=np.flatnonzero((slope[:-1]>0)&(slope[1:]<0))
    extra=start[idx]+(start[idx+1]-start[idx])*slope[idx]/(slope[idx]-slope[idx+1])
    x=np.sort(np.r_[start,extra])
    return float(np.max(integral(x+width)-integral(x))*1e6/width)


@pytest.mark.long
@pytest.mark.limit('PR-1',partial=True)
@campaign
def test_protection(design,result):
    import re
    from signals import hold
    from transmit import correction,operating_offsets,powered_drive
    analog=['A0','A1','DAC0','DAC1']
    pins=analog+design.controls
    ports=['RF_RX','RF_TX'][:design.config['antenna_ports']]
    corner=dict(design.corner,external=True)
    v5=corner['supply']
    amplitude=design.config['tx_amplitude_v']
    loads=[f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins)]
    diodes=['.model dcl D(IS=1e-14)']
    for n,p in enumerate(pins):
        diodes.extend([f'Vs{n} {p} x{n} 0',f'Dp{n} x{n} 0 dcl',f'Dn{n} 0 x{n} dcl'])
    currents=' '.join(f'i(vs{n})' for n in range(len(pins)))
    volts=' '.join(f'v({p.lower()})' for p in analog)
    modes=[('rx','low'),('rx','high'),('reset','low'),('tx','low')]
    for c in design.carriers:
        config=re.sub(r'\n[ \t]*\+',' ',design.drive('rx',c,'low'))
        jumper='\n'.join(re.findall(r'(?im)^\s*\.param\s+.*',config))
        for port in ports:
            for f in (c,c+10000):
                src=[f'Vrf src 0 SIN(0 2 {f})',f'Rsrc src {port} 50']
                src.extend(f'Rload {p} 0 50' for p in ports if p!=port)
                case=dict(carrier=c,hz=f,port=port)
                def voltage(drive,duration,**info):
                    def extrema():
                        text=drive
                        if 'mode' in info:
                            if 'correction' in info:
                                text+='\n'+powered_drive(amplitude,info['drive_hz'],info['correction'])
                            text=sequence(text,targets,v5,info['shield_first'],info['shield_off_first'])
                        data=transient(design,text,'\n'.join(src+loads),volts,0,duration,rf_step(c),corner)[1:]
                        return [(x.min(),x.max()) for x in data]
                    # Key the waveform by all of its generating inputs,
                    # including correction and rail order. Rebuild long PWL
                    # decks only for missing records.
                    token=[corner,drive,src,duration,info,amplitude,resolution(design.refinement)[0]]
                    values=cached(design,'protection V',token,extrema)
                    for p,(low,high) in zip(analog,values):
                        loc=dict(case,pin=p,unit='V',**info)
                        track(result,(low+.2)/3.65,low,loc)
                        track(result,(3.45-high)/3.65,high,loc)

                off=jumper+f'\nVrail V5 0 PWL(0 0 1m 0 2m {v5} 3m {v5} 4m 0 5m 0)'
                voltage(off,5000,due=False)
                def injection():
                    data=transient(design,off,'\n'.join(src+diodes),currents,0,5000,rf_step(c),corner)
                    return peak_current(data[1:],data[0])
                ua=cached(design,'protection I',[corner,off,src,resolution(design.refinement)[0]],injection)
                track(result,1-ua/100,ua,dict(case,due=False,unit='uA'))
                for mode,g in modes:
                    drive=design.drive(mode,c,g)
                    targets=pins.copy()
                    if mode=='reset':
                        from reset import check_reset
                        if not check_reset(drive,design.controls):
                            pytest.skip('unverified reset network')
                        drive+='\nVreset pull 0 3.3\nR0bench DAC0 pull 100k\nR1bench DAC1 pull 100k'
                        targets.extend(re.findall(r'(?im)^v\S+\s+(\S+)',drive))
                    elif mode!='tx':
                        drive+='\n'+hold(drive)
                    for offset in operating_offsets() if mode=='tx' else (None,):
                        setting={}
                        if offset is not None:
                            wanted,x=correction(design,c,offset)
                            setting=dict(offset=wanted,drive_hz=offset,correction=x)
                        for first,early in itertools.product((False,True),repeat=2):
                            voltage(drive,5000,mode=mode,gain=g,
                                    shield_first=first,shield_off_first=early,**setting)
                            if design.quick:
                                return


from link_model import campaign as link_campaign,complex_noise,link,model,pulse


@pytest.mark.long
@pytest.mark.limit('LK-1',partial=True)
def test_link(design,result):
    for c in (CARRIERS[:1] if design.quick else CARRIERS):
        for g in GAINS:
            link_campaign(design,result,c,g)
    result['completed']=not design.quick
    assert result['margin']>=0,result
