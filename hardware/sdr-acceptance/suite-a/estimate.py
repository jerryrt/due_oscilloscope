"""Time actual design decks. Counts assume one unique joint corner per limit."""
import time
import resource
import pytest


def cpu():
    return sum(r.ru_utime+r.ru_stime for r in
               (resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)))

import subprocess
from core import CARRIERS,instance,termination,WORKERS
from journal import cached
from signals import rf_step
from signals import hold,dac,transient,SILENT
from ramp import sequence


def estimate(base):
    c=CARRIERS[1]
    step=rf_step(c)
    params=tuple((r['param'],float(r['nominal'])) for r in base.parts if r['param'])
    d=instance(base,c,5,25,params,params,1)
    rx=d.drive('rx',c,'low')
    tx=d.drive('tx',c,'low')
    source='Vtone src 0 SIN(0 100u 13590000)\nRsrc src RF_RX 50\n'
    signal=source+hold(rx)+'\n'+termination(d,'rx')
    output='v(a1) v(a0)'
    ports=d.config['antenna_ports']
    pins=['A0','A1','DAC0','DAC1']+d.controls
    from frequency import admittance,variance
    screens=4*len(params)
    units=3*(screens+10)
    total=0
    projected=busy=0
    censored=False
    print(f'Routine projection, {WORKERS} workers, one joint vector per carrier. '
          '20 us transient pilots extrapolated by duration. One TX update, '
          'one link level trial per sign, one payload per clock pair.',flush=True)
    def time_case(label,count,fn,record=0):
        nonlocal total,censored,projected,busy
        def timed():
            initial=cpu()
            start=time.monotonic()
            fn()
            return time.monotonic()-start,cpu()-initial
        try:
            elapsed,service=cached(base,'timing',label,timed)
        except subprocess.TimeoutExpired as exc:
            censored=True
            print(f'{label} timed out at {exc.timeout}s, projection incomplete')
            return
        except (pytest.skip.Exception,ValueError,RuntimeError) as exc:
            censored=True
            print(f'{label} omitted: {exc}')
            return
        factor=record/20 if record else 1
        hours=count*service*factor/3600
        serial=0
        wall=hours/WORKERS
        projected+=wall
        busy+=count*elapsed*factor/3600*(serial+(1-serial)/WORKERS)
        print(f'{label:16} {elapsed:6.2f}s elapsed {service:6.3f}s CPU x {count:6} x {factor:.3f} = {hours:7.2f} CPU h, {wall:6.2f} wall h',flush=True)
        total+=hours

    ac='Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65\n'+termination(d,'tx')
    frequency=units+200
    time_case('DAC admittance',6*frequency,lambda:admittance(d,d.corner,tx,ac))
    noise='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    time_case('noise per pin',2*(frequency+7),lambda:variance(d,c,rx,d.corner,noise,'a1',1))
    time_case('noise gain',frequency+7,lambda:d.simulate(d.corner,rx,noise,'ac lin 10 10k 100k','v(a1) v(a0)',noise=c))
    def pilot(label,count,drive,src,nodes,dt=step,corner=None,length=300):
        time_case(label,count,lambda:transient(d,drive,src,nodes,0,20,dt,corner,
                                                allow_clip=True),length)
    # Ten carrier/gain pairs in the union of RX and LK. Each near gain agreement
    # repeat adds a short half-step and both densities of the late deck.
    extra=2*300+3*1400
    pilot('RX lines',70,rx,signal,output)
    pilot('RX apertures',26,rx,signal+'\nVap aperture 0 PULSE(0 1 2u 950n 50n 500n 2u)',output)
    pilot('RX native',24,rx,signal,output)
    filters=sum(len(d.broadcast_filters(hz)) for hz in CARRIERS[::2])
    pilot('broadcast',4*filters,rx,signal,output+' v(filt)')
    overload=signal.replace('Vtone src 0 SIN(0 100u 13590000)',
        'Bsrc src 0 V=time<10u ? 0.63245553*sin(2*pi*13580000*time) : 100u*sin(2*pi*13590000*time)')
    pilot('recovery',2,rx,overload,output)
    pilot('link level',12,rx,signal,output)
    pilot('gain agreement',56,rx,signal,output,length=extra)
    mod=dac(d.config['tx_amplitude_v'],30000,stop=30)
    src=mod+'\n'+termination(d,'tx')
    pilot('TX spectrum',60,tx,src,'v(rf_tx) i(vbench)',.51)
    quiet=SILENT+termination(d,'rx')+'\n'+hold(rx)
    pilot('inactive',12,rx,quiet,'v(rf_rx) v(rf_tx) i(vbench)',1.13)
    rf=source.replace('100u','2').replace('13590000','13570000')+termination(d,'rx')
    volts=rf+'\n'+'\n'.join(f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins))
    ext=dict(d.corner,external=True)
    for label,drive,count in [('powered ramp',rx+'\n'+hold(rx),6),('TX ramp',tx+'\n'+mod,2)]:
        ramp=sequence(drive,pins,5,True,True,False)
        pilot(label,count,ramp,volts,output+' v(dac0) v(dac1)',step,ext,500)
    import re
    off='\n'.join(re.findall(r'(?im)^\s*\.param\s+.*',rx))+'\nVrail V5 0 0'
    pilot('off voltage',ports,off,volts,output+' v(dac0) v(dac1)',step,ext)
    clamps=rf+'\n.model dcl D(IS=1e-14)'
    for n,p in enumerate(pins):
        clamps+=f'\nVs{n} {p} x{n} 0\nDp{n} x{n} 0 dcl\nDn{n} 0 x{n} dcl'
    vec=' '.join(f'i(vs{n})' for n in range(len(pins)))
    pilot('off clamps',ports,off,clamps,vec,step,ext)
    from link_model import link,FIELDS
    row={name:0. for k in FIELDS for name in (k,k+'_rad')}
    row.update(tx_peak=.3,rx_gain=31.6,noise_dbm=-105)
    time_case('link payload',24,lambda:link(c,30,-30,row))
    if censored:
        print('Incomplete pilots omitted.')
    print(f'Projected full run {projected:.2f} wall hours ({total:.2f} worker hours). '
          'Ideal parallelism. Excludes contention, extra joints, retries and near repeats except nominal noise gain agreement.',flush=True)
    print(f'Using elapsed per task: {busy:.2f} h at the observed slowdown.')
    return projected


if __name__=='__main__':
    from check import checked
    estimate(checked())
