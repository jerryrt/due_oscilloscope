from core import campaign,symmetric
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
            track(result,20-total,total,dict(quantity=q,unit='USD'))
    summary.update(part_types=len(counts),boards_from_stock={k:stocks[k]//n for k,n in counts.items()})
    assert result['margin']>=0


@pytest.mark.calculation
@pytest.mark.limit('CK-1')
def test_clock(design,result):
    listed={r["net"].lower() for r in rows(design.path/"clocks.csv")}
    for r in rows(design.path/'clocks.csv'):
        f=float(r['freq_hz'])
        track(result,min(f-float(r['rated_min_hz']),float(r['rated_max_hz'])-f),f,
              dict(**r,unit='Hz'))
    if result['worst'] is None:
        pytest.skip('no clock declared')
    missing={p.lower() for p in design.controls}-listed
    assert not missing, f'missing clock ratings for {sorted(missing)}'
    assert result['margin']>=0


@pytest.mark.long
@pytest.mark.limit('RX-1',partial=True)
@campaign
def test_carriers(design,result):
    from test_rx import response,GAINS
    from signals import db
    for c in design.carriers:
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
                requests.append((j,[(c,pool.submit(design.drive,'rx',c,'low',j))
                                    for c in range(int(base),int(base)+2001,500)]))
        for j,group in requests:
            prev=None
            for c,task in group:
                actual=lo(task.result())
                case=dict(carrier=c,jumper=j,actual=actual,unit='Hz')
                err=abs(actual-c)
                track(result,500-err,err,dict(**case,metric='error'))
                if prev is not None:
                    step=abs(actual-prev)
                    track(result,1000-step,step,dict(**case,metric='step'))
                prev=actual
    assert result['margin']>=0
