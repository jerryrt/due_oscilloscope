"""Time actual design decks. Counts assume one unique joint corner per limit."""
import time
import resource


def cpu():
    return sum(r.ru_utime+r.ru_stime for r in
               (resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)))

import subprocess
from core import CARRIERS,instance,termination,WORKERS
from tones import AM,source as multitone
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
    full=1+9+2*2  # two half-step repeats at twice the cost
    screens=4*30
    units=3*(screens+full)
    total=0
    projected=busy=0
    censored=False
    print('Full-run projection, 30 varying values, one joint vector and two refined cases per carrier',flush=True)
    print(f'Middle carrier proxy, {WORKERS} workers. Wall model reserves five serial case equivalents per 134.')
    def time_case(label,count,fn):
        nonlocal total,censored,projected,busy
        initial=cpu()
        start=time.monotonic()
        try:
            fn()
        except subprocess.TimeoutExpired:
            censored=True
            print("Timed out, using elapsed lower bound")
        elapsed=time.monotonic()-start
        service=cpu()-initial
        # Two 10 ns carriers and one 5 ns carrier. Spectrum uses 2 ns throughout.
        factor=1 if label in ('DAC admittance','noise per pin','noise gain','TX spectrum','inactive') else 4/3
        hours=count*service*factor/3600
        serial=1/130 if label=='DAC admittance' else 5/134
        wall=hours*(serial+(1-serial)/WORKERS)
        projected+=wall
        busy+=count*elapsed*factor/3600*(serial+(1-serial)/WORKERS)
        print(f'{label:16} {elapsed:6.2f}s elapsed {service:6.3f}s CPU x {count:6} x {factor:.3f} = {hours:7.2f} CPU h, {wall:6.2f} wall h',flush=True)
        total+=hours

    ac='Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65\n'+termination(d,'tx')
    frequency=units-12+200
    time_case('DAC admittance',6*frequency,lambda:d.simulate(d.corner,tx,ac,'ac lin 250 1k 250k','i(Vprobe)'))
    noise='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    time_case('noise per pin',2*(frequency+units),lambda:d.simulate(d.corner,rx,noise,
              'noise v(a1) Vsig lin 10000 1k 10meg\nsetplot noise1','onoise_spectrum',noise=c))
    time_case('noise gain',2*units,lambda:d.simulate(d.corner,rx,noise,'ac lin 10 10k 100k','v(a1) v(a0)',noise=c))
    # Per gain: 6 gains, 6 scaled tones, 4 saturation, 11 blocker, 1 link.
    # Full RX-10 adds two groups, two worst singles and four midpoints.
    time_case('receive',2*(28*units+6*3*full),lambda:transient(d,rx,signal,output,step=step))
    def batch(freqs,duration,nodes):
        src=multitone(freqs,50e-6/len(freqs)**.5)+hold(rx)+'\n'+termination(d,'rx')
        transient(d,rx,src,nodes,duration=duration,step=step)
    time_case('RX-10 group',4*3*full,lambda:batch(range(c+10000,c+100001,5000),200,output))
    time_case('broadcast',8*units,lambda:transient(d,rx,signal,'v(filt) '+output,duration=1000,step=step))
    time_case('AM group',2*units,lambda:batch(AM,1000,'v(filt) '+output))
    overload=signal.replace('Vtone src 0 SIN(0 100u 13590000)',
        'Bsrc src 0 V=time<10m ? 0.63245553*sin(2*pi*13580000*time) : 100u*sin(2*pi*13590000*time)')
    time_case('recovery',8*units,lambda:transient(d,rx,overload,output,11000,1000,step))
    time_case('reference',4*units,lambda:transient(d,rx,signal,output,1000,1000,step))
    def send(f,duration,dt):
        src=dac(d.config['tx_amplitude_v'],f,stop=1000+2*duration)+'\n'+termination(d,'tx')
        transient(d,tx,src,'v(rf_tx) i(vbench)',duration=duration,step=dt)
    # Each sign raw and corrected. One calibration per unique 25 C unit,
    # budget five reads at 30 kHz and three elsewhere (one Jacobian).
    calibrations=3*(60+1+1+2*2)
    time_case('TX spectrum',12*units+11*calibrations,lambda:send(30000,200,2))
    time_case('TX sweep',3*full*20*4+3*6*20*3,lambda:send(60000,200,step))
    time_case('low offset TX',3*full*4*4+3*6*4*3,lambda:send(1000,1000,step))
    quiet=SILENT+termination(d,'rx')+'\n'+hold(rx)
    time_case('inactive',4*units,lambda:transient(d,rx,quiet,'v(rf_rx) v(rf_tx) i(vbench)',1000,2000))
    ramp=sequence(rx+'\n'+hold(rx),pins,5,True,True)
    rf=source.replace('100u','2')+termination(d,'rx')
    volts=rf+'\n'+'\n'.join(f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins))
    ext=dict(d.corner,external=True)
    time_case('powered ramp',16*2*ports*units,lambda:transient(d,ramp,volts,output+' v(dac0) v(dac1)',0,5000,step,ext))
    off='.param jumper=0\nVrail V5 0 PWL(0 0 100u 0 1100u 5 1200u 5 2200u 0 2300u 0)'
    time_case('off voltage',2*ports*units,lambda:transient(d,off,volts,output+' v(dac0) v(dac1)',0,2300,step,ext))
    clamps=rf+'\n.model dcl D(IS=1e-14)'
    for n,p in enumerate(pins):
        clamps+=f'\nVs{n} {p} x{n} 0\nDp{n} x{n} 0 dcl\nDn{n} 0 x{n} dcl'
    vec=' '.join(f'i(vs{n})' for n in range(len(pins)))
    time_case('off clamps',2*ports*units,lambda:transient(d,off,clamps,vec,0,2300,step,ext))
    if censored:
        print("Timeouts make this projection a lower bound for these counts.")
    print(f'Projected full run {projected:.2f} wall hours ({total:.2f} worker hours). '
          'Excludes DSP, contention, extra joint vectors, fallback and retries.',flush=True)
    print(f'Using measured elapsed instead of CPU per task: {busy:.2f} h at the observed slowdown.')
    return projected


if __name__=='__main__':
    from check import checked
    estimate(checked())
