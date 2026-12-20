from core import campaign,resolution
from journal import cached
from ramp import sequence
import itertools
import numpy as np
import pytest
from core import CARRIERS,track,TX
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
    # Integrate the excess over the limit so subtracting long prefixes
    # cannot manufacture a violation on a constant 100 uA plateau.
    y-=100e-6
    q=np.r_[0.,np.cumsum((y[1:]+y[:-1])*.5*np.diff(grid),dtype=np.longdouble)]
    def integral(x):
        i=np.maximum(0,grid.searchsorted(x)-1)
        return q[i]+.5*(x-grid[i])*(y[i]+np.interp(x,grid,y))
    # Between knots the derivative is linear. Test its interior maxima too.
    start=np.union1d(grid[grid<=t[-1]-width],grid[grid>=t[0]+width]-width)
    slope=np.interp(start+width,grid,y)-np.interp(start,grid,y)
    idx=np.flatnonzero((slope[:-1]>0)&(slope[1:]<0))
    extra=start[idx]+(start[idx+1]-start[idx])*slope[idx]/(slope[idx]-slope[idx+1])
    x=np.sort(np.r_[start,extra])
    excess=float(np.max(integral(x+width)-integral(x))*1e6/width)
    return 100. if abs(excess)<=8*np.spacing(100.) else 100.+excess


def protection_cases(c,ports,long):
    modes=[('reset','low'),('rx','low'),('rx','high'),('tx','low')]
    for port in ports:
        for hz in ((c,c+10000) if long else (c+10000,)):
            base=dict(carrier=c,hz=hz,port=port)
            if c in CARRIERS:
                yield dict(base,due=False)
            for mode,gain in modes:
                if c not in (TX if mode=='tx' else CARRIERS):
                    continue
                orders=(itertools.product((False,True),repeat=2) if long else
                        [(first,first) for first in (True,False)
                         if port==ports[0 if first else -1]])
                for first,early in orders:
                    yield dict(base,mode=mode,gain=gain,shield_first=first,shield_off_first=early)


@pytest.mark.long
@pytest.mark.limit('PR-1',partial=True)
@campaign
def test_protection(design,result):
    import re
    from core import parallel
    from signals import hold
    from transmit import correction,powered_drive,drive_offset
    from reset import check_reset
    analog=['A0','A1','DAC0','DAC1']
    pins=analog+design.controls
    ports=['RF_RX','RF_TX'][:design.config['antenna_ports']]
    corner=dict(design.corner,external=True)
    v5=corner['supply']
    loads=[f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins)]
    diodes=['.model dcl D(IS=1e-14)']
    for n,p in enumerate(pins):
        diodes.extend([f'Vs{n} {p} x{n} 0',f'Dp{n} x{n} 0 dcl',f'Dn{n} 0 x{n} dcl'])
    currents=' '.join(f'i(vs{n})' for n in range(len(pins)))
    volts=' '.join(f'v({p.lower()})' for p in analog)
    long=design.long_check

    def measure(case):
        c,port,hz=case['carrier'],case['port'],case['hz']
        src=[f'Vrf src 0 SIN(0 2 {hz})',f'Rsrc src {port} 50']
        src.extend(f'Rload {p} 0 50' for p in ports if p!=port)
        mode=case.get('mode')
        if mode:
            drive=design.drive(mode,c,case['gain'])
            if mode=='reset':
                if not check_reset(drive,design.controls):
                    pytest.skip('unverified reset network')
                drive+='\nVreset pull 0 3.3\nR0bench DAC0 pull 100k\nR1bench DAC1 pull 100k'
            elif mode=='tx':
                rotation=drive_offset(design,30000)
                wanted,x=correction(design,c,rotation)
                case.update(offset=wanted,drive_hz=rotation,correction=x)
                drive+='\n'+powered_drive(design.config['tx_amplitude_v'],rotation,x)
            else:
                drive+='\n'+hold(drive)
            drive=sequence(drive,pins,v5,case['shield_first'],case['shield_off_first'],long)
            duration=5000 if long else 500
        else:
            config=re.sub(r'\n[ \t]*\+',' ',design.drive('rx',c,'low'))
            jumper='\n'.join(re.findall(r'(?im)^\s*\.param\s+.*',config))
            drive=jumper+'\nVrail V5 0 '+(f'PWL(0 0 1m 0 2m {v5} 3m {v5} 4m 0 5m 0)' if long else '0')
            duration=5000 if long else 300
        def run(load,nodes):
            return transient(design,drive,'\n'.join(src+load),nodes,0,duration,rf_step(c),corner)
        def extrema():
            return [(x.min(),x.max()) for x in run(loads,volts)[1:]]
        key=[corner,case,long,design.refinement]
        values=cached(design,'protection V',key,extrema)
        ua=None
        if not mode:
            def injection():
                data=run(diodes,currents)
                return peak_current(data[1:],data[0])
            ua=cached(design,'protection I',key,injection)
        return case,values,ua

    cases=[case for c in design.carriers for case in protection_cases(c,ports,long)]
    # Reduce in schedule order to compare identical figures at half step.
    readings=list(map(measure,cases)) if long else parallel(measure,cases)
    for case,values,ua in readings:
        for p,(low,high) in zip(analog,values):
            loc=dict(case,pin=p,unit='V')
            track(result,(low+.2)/3.65,low,dict(loc,edge='min'))
            track(result,(3.45-high)/3.65,high,dict(loc,edge='max'))
        if ua is not None:
            track(result,1-ua/100,ua,dict(case,unit='uA'))


from link_model import campaign as link_campaign,complex_noise,link,model,pulse


@pytest.mark.long
@pytest.mark.limit('LK-1',partial=True)
def test_link(design,result):
    from core import parallel
    def measure(job):
        c,g=job
        local=dict(worst=None)
        link_campaign(design,local,c,g)
        return local
    for row in parallel(measure,itertools.product(TX[:1] if design.quick else TX,GAINS)):
        result.setdefault('models',[]).extend(row['models'])
        track(result,row['margin'],row['worst'],row['case'])
    result['completed']=not design.quick
    assert result['margin']>=0,result
