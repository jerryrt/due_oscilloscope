import re
from core import campaign,symmetric,TX,parallel
from decimal import Decimal
import pytest
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from core import CARRIERS, rows, track
from check import lo


@pytest.mark.file
@pytest.mark.limit('interface')
def test_delivery(design):
    # The session fixture validates all deliveries even for selected tests.
    assert design.path.is_dir()
    if not design.reset_known:
        pytest.skip("unverified reset pull-ups")


@pytest.mark.calculation
@pytest.mark.limit('CO-1')
def test_cost(design,result,summary):
    counts,stocks,seen={},{},set()
    for r in design.parts:
        if r['ref'] in seen:
            continue
        seen.add(r['ref'])
        c=r['distributor_no']
        counts[c]=counts.get(c,0)+1
        stocks[c]=int(r['stock'])
    costs=rows(design.path/'cost.csv')
    for q in (5,20):
        total=sum(Decimal(r[f'usd_board_{q}']) for r in costs)
        summary[f'cost{q}']=float(total)
        if q==5:
            quoted=next(Decimal(r['usd_board_5']) for r in costs if r['item']=='parts')
            itemized=total-quoted+sum(Decimal(r['price5']) for r in design.parts if r['price5'])
            track(result,30-total,total,dict(quantity=q,unit='USD',itemized=float(itemized)))
    summary.update(part_types=len(counts),boards_from_stock={k:stocks[k]//n for k,n in counts.items()})
    if (itemized>30)!=(result['margin']<0):
        pytest.skip('reconcile component prices across USD 30 before acceptance')
    assert result['margin']>=0


@pytest.mark.calculation
@pytest.mark.limit('CK-1')
def test_clock(design,result):
    listed={r["net"].lower() for r in rows(design.path/"clocks.csv")}
    for r in rows(design.path/'clocks.csv'):
        f=float(r['freq_hz'])
        track(result,min(f-float(r['rated_min_hz']),float(r['rated_max_hz'])-f),f,
              dict(**r,unit='Hz'))
    directions={r['net'].lower():r['direction'].strip().lower()
                for r in rows(design.path/'header.csv')}
    required={p for p,v in directions.items() if v in ('out','inout')}
    from frequency import number
    rates={}
    slowest={}
    at_listed={}
    uncertain=[]
    for mode,gain in (('rx','low'),('rx','high'),('tx','low'),('idle','low')):
        text=re.sub(r'\n[ \t]*\+', ' ',design.drive(mode,(TX if mode=="tx" else CARRIERS)[-1],gain))
        for line in text.lower().splitlines():
            fields=re.split('[;$]',line)[0].split()
            if len(fields)<3 or fields[0][0] in '*.':
                continue
            # Even indirect connections in a drive deck require review.
            pins=set(fields[1:3] if fields[0][0] in 'vbiegfh' else fields[1:]) & directions.keys()
            for pin in pins:
                if directions[pin]=='in':
                    if fields[0][0] in 'vbiegfh':
                        raise AssertionError(f'Due drives input-labelled {pin}')
                    pytest.skip(f'check indirect drive on {pin}')
                required.add(pin)
                if fields[0][0]!='v' or fields[1]!=pin or fields[2]!='0':
                    uncertain.append(pin)
                    continue
                value=' '.join(fields[3:])
                source=re.fullmatch(r'(pulse|sin)\s*\(([^)]*)\)',value)
                if source:
                    args=list(map(number,source[2].replace(',',' ').split()))
                    if source[1]=='pulse' and len(args)>=7 and args[6]>0:
                        hz=1/args[6] if args[0]!=args[1] else 0
                    elif source[1]=='sin' and len(args)>=3:
                        hz=args[2] if args[1] else 0
                    else:
                        uncertain.append(pin)
                        continue
                else:
                    number(value.removeprefix('dc '))
                    hz=0.
                rates[pin]=max(rates.get(pin,0),hz)
                if hz:
                    slowest[pin]=min(slowest.get(pin,hz),hz)
                    # The listed frequency is the one at the 29.7 MHz carrier.
                    if mode!='tx':
                        at_listed.setdefault(pin,set()).add(hz)
    missing=required-listed
    assert not missing, f'missing clock ratings for {sorted(missing)}'
    for row in rows(design.path/'clocks.csv'):
        pin=row['net'].lower()
        if pin in rates:
            actual=rates[pin]
            limit=float(row['rated_max_hz'])
            declared=float(row['freq_hz'])
            track(result,limit-actual,actual,dict(**row,measured=True,unit='Hz'))
            if pin in slowest:
                low=float(row['rated_min_hz'])
                track(result,slowest[pin]-low,slowest[pin],dict(**row,measured=True,unit='Hz'))
            # Every rate at the listed carrier and the fastest of all must be
            # the listed one. The interface defines no bus that may be still.
            for hz in sorted(at_listed.get(pin,set())|{actual}):
                if not np.isclose(hz,declared,rtol=1e-12,atol=0):
                    track(result,-abs(hz-declared),max(hz,declared),
                          dict(**row,observed_hz=hz,contradiction=True,unit='Hz'))
    if uncertain and (result.get('margin') or 0)>=0:
        pytest.skip(f'unresolved control timing {uncertain}')
    if result['worst'] is None:
        pytest.skip('no clock declared')
    assert result['margin']>=0
    # The required independent circuit and datasheet review is external.
    from journal import fingerprint
    import os
    token=fingerprint(design.path)
    result['review_fingerprint']=token
    if os.environ.get('SDR_CLOCK_REVIEW')!=token:
        pytest.skip(f'clock list and ratings require review for {token}')


@pytest.mark.long
@pytest.mark.limit('RX-1',partial=True)
@campaign
def test_carriers(design,result):
    from test_rx import response,GAINS,pin_line,level
    from signals import db
    for c in design.carriers:
        jobs=[(g,f) for g in GAINS for f in (0,10000,-10000)]
        parallel(lambda job:pin_line(design,c,job[0],job[1] or 10000,level(job[0]) if job[1] else 0),jobs)
        for g in GAINS:
            error=abs(lo(design.drive('rx',c,g))-c)
            track(result,500-error,error,dict(carrier=c,gain=g,unit='Hz'))
            for f in (-10000,10000):
                for pin,gain in enumerate(abs(response(design,c,g,f))):
                    delta=db(gain)-(30 if g=='low' else 60)
                    symmetric(result,3,delta,dict(carrier=c,gain=g,offset=f,pin=pin,unit='dB error'))


@pytest.mark.calculation
@pytest.mark.limit('RX-9')
def test_tuning(design,result):
    with ThreadPoolExecutor(max_workers=4) as pool:
        requests=[]
        for j,a,b in [('LOW',6765000,14350000),('HIGH',13553000,29700000)]:
            for base in [a,b-2000,*np.random.default_rng(3).integers(a,b-2000,20)]:
                for gain in ('low','high'):
                    requests.append((j,gain,[(c,pool.submit(design.drive,'rx',c,gain,j))
                                    for c in range(int(base),int(base)+2001,500)]))
        for j,gain,group in requests:
            prev=None
            for c,task in group:
                actual=lo(task.result())
                case=dict(carrier=c,gain=gain,jumper=j,actual=actual,unit='Hz')
                err=abs(actual-c)
                track(result,500-err,err,dict(**case,metric='error'))
                if prev is not None:
                    step=abs(actual-prev)
                    track(result,1000-step,step,dict(**case,metric='step'))
                prev=actual
    assert result['margin']>=0


@pytest.mark.long
@pytest.mark.limit('diagnostic',partial=True)
def test_diagnostic(design,result):
    from core import instance
    from test_rx import pin_line,level,response,sampled
    from transmit import raw,IDENTITY,tx_quiet_lines,spectra
    from signals import inactive
    params=tuple((r['param'],float(r['nominal'])) for r in design.parts if r['param'])
    c,t=CARRIERS[0],TX[0]
    rx,tx=[instance(design,hz,5,25,params,params,1) for hz in (c,t)]
    def receive(g,f):
        return pin_line(rx,c,g,f or 10000,level(g) if f else 0)
    def batch(g,extra):
        tasks=[lambda f=f:receive(g,f) for f in (0,10000,30000,-30000)]
        parallel(lambda job:job(),tasks+extra)
        result[g]={str(f):abs(response(rx,c,g,f)).tolist() for f in (10000,30000,-30000)}
    mid=instance(design,TX[1],5,25,params,params,1)
    result.update(rx_hz=c,tx_hz=t,inactive_hz=TX[1])
    batch('low',[lambda:spectra(tx,t,30000,'low',IDENTITY),
                 lambda:spectra(tx,t,-30000,'low',IDENTITY),
                 lambda:tx_quiet_lines(tx,t,'low',IDENTITY[:2]),
                 lambda:inactive(mid,TX[1],'idle','low')])
    batch('high',[lambda:sampled(rx,c,'low',30000),lambda:sampled(rx,c,'low',-30000),
                  lambda:raw(tx,t,100000),lambda:inactive(mid,TX[1],'reset','low')])
    result['raw_tx_v']={str(f):list(map(abs,raw(tx,t,f)[:2])) for f in (30000,-30000,100000)}
    result['inactive_mw']={mode:inactive(mid,TX[1],mode,'low')[0] for mode in ('reset','idle')}
    result['low_aperture_v']={str(f):list(map(abs,sampled(rx,c,'low',f))) for f in (30000,-30000)}
    result['completed']=True
