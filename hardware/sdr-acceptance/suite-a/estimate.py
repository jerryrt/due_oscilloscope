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
    from transmit import operating_offsets
    full=1+9
    offsets=operating_offsets()
    screens=4*len(params)
    units=3*(screens+full)
    total=0
    projected=busy=0
    censored=False
    print('Full-run projection, actual varying rows, one joint vector per carrier, four resolution settings per transient',flush=True)
    print(f'Middle carrier proxy, {WORKERS} workers. Wall model reserves five serial case equivalents per {screens+full}.')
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
        # Assume cost proportional to simulated steps. For a steady
        # recording the 1 ms warmup is common to both lengths.
        factor=1
        if record:
            factor=3*(1+(1+2*record)/(1+record))
        elif 'ramp' in label or label.startswith('off') or label in ('recovery','reference'):
            factor=3
        if not (label.startswith(('DAC','noise')) or label in ('inactive','TX spectrum')):
            factor*=sum(CARRIERS)/(3*c)
        hours=count*service*factor/3600
        serial=1/(screens+10) if label=='DAC admittance' else 5/(screens+full)
        wall=hours*(serial+(1-serial)/WORKERS)
        projected+=wall
        busy+=count*elapsed*factor/3600*(serial+(1-serial)/WORKERS)
        print(f'{label:16} {elapsed:6.2f}s elapsed {service:6.3f}s CPU x {count:6} x {factor:.3f} = {hours:7.2f} CPU h, {wall:6.2f} wall h',flush=True)
        total+=hours

    ac='Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65\n'+termination(d,'tx')
    frequency=units+200
    time_case('DAC admittance',6*frequency,lambda:admittance(d,d.corner,tx,ac))
    noise='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    time_case('noise per pin',2*(frequency+units),lambda:variance(d,c,rx,d.corner,noise,'a1',1))
    time_case('noise gain',2*units,lambda:d.simulate(d.corner,rx,noise,'ac lin 10 10k 100k','v(a1) v(a0)',noise=c))
    # Single tones only. Each sign adds 16 grid points and up to two neighbours.
    time_case('receive',2*(35*units+72*3*full),lambda:transient(d,rx,signal,output,step=step),.4)
    filters=sum(len(d.broadcast_filters(hz)) for hz in CARRIERS)
    time_case('broadcast',32*filters*(screens+full),lambda:transient(d,rx,signal,'v(filt) '+output,duration=1000,step=step),2)
    overload=signal.replace('Vtone src 0 SIN(0 100u 13590000)',
        'Bsrc src 0 V=time<10m ? 0.63245553*sin(2*pi*13580000*time) : 100u*sin(2*pi*13590000*time)')
    time_case('recovery',8*units,lambda:transient(d,rx,overload,output,11000,1000,step))
    time_case('reference',4*units,lambda:transient(d,rx,overload.replace('0.63245553','0'),output,11000,1000,step))
    def send(f,duration,dt):
        src=dac(d.config['tx_amplitude_v'],f,stop=1000+2*duration)+'\n'+termination(d,'tx')
        transient(d,tx,src,'v(rf_tx) i(vbench)',duration=duration,step=dt)
    # Each sign raw and corrected. One calibration per unique 25 C unit,
    # budget five reads at 30 kHz and three elsewhere (one Jacobian).
    calibrations=3*(2*len(params)+2)
    def count(points):
        # Modulated and quiet for raw and corrected runs.
        return len(points)*(4*units+3*calibrations//2)
    time_case('TX spectrum',24*units+11*calibrations,lambda:send(30000,400,.51),.8)
    for label,points,duration in [
            ('TX sweep',[f for f in offsets if abs(f)>=10000 and f%5000==0 and abs(f) not in (10000,30000,100000)],400),
            ('TX midpoint',[f for f in offsets if abs(f)>=10000 and f%5000],800),
            ('low offset TX',[f for f in offsets if abs(f)<10000],2000)]:
        time_case(label,count(points),lambda:send(points[0],duration,step),duration/500)
    quiet=SILENT+termination(d,'rx')+'\n'+hold(rx)
    time_case('inactive',4*units,lambda:transient(d,rx,quiet,'v(rf_rx) v(rf_tx) i(vbench)',1000,2000,1.13),2)
    ramp=sequence(rx+'\n'+hold(rx),pins,5,True,True)
    rf=source.replace('100u','2')+termination(d,'rx')
    volts=rf+'\n'+'\n'.join(f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins))
    ext=dict(d.corner,external=True)
    time_case('powered ramp',12*2*ports*units,lambda:transient(d,ramp,volts,output+' v(dac0) v(dac1)',0,5000,step,ext))
    tx_ramp=sequence(tx+'\n'+dac(d.config['tx_amplitude_v'],30000,stop=5000),pins,5,True,True)
    time_case('TX ramp',4*len(offsets)*2*ports*units,lambda:transient(d,tx_ramp,volts,output+' v(dac0) v(dac1)',0,5000,step,ext))
    import re
    params_off='\n'.join(re.findall(r'(?im)^\s*\.param\s+.*',re.sub(r'\n[ \t]*\+', ' ', rx)))
    off=params_off+'\nVrail V5 0 PWL(0 0 1m 0 2m 5 3m 5 4m 0 5m 0)'
    time_case('off voltage',2*ports*units,lambda:transient(d,off,volts,output+' v(dac0) v(dac1)',0,5000,step,ext))
    clamps=rf+'\n.model dcl D(IS=1e-14)'
    for n,p in enumerate(pins):
        clamps+=f'\nVs{n} {p} x{n} 0\nDp{n} x{n} 0 dcl\nDn{n} 0 x{n} dcl'
    vec=' '.join(f'i(vs{n})' for n in range(len(pins)))
    time_case('off clamps',2*ports*units,lambda:transient(d,off,clamps,vec,0,5000,step,ext))
    if censored:
        print("Incomplete decks are omitted.")
    print(f'Projected full run {projected:.2f} wall hours ({total:.2f} worker hours). '
          'Excludes DSP, contention, extra joint vectors, fallback and retries.',flush=True)
    print(f'Using measured elapsed instead of CPU per task: {busy:.2f} h at the observed slowdown.')
    return projected


if __name__=='__main__':
    from check import checked
    estimate(checked())
