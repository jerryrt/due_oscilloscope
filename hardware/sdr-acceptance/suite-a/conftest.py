import json
import os
import shlex
import sys
import pytest
from core import IDS, ROOT, TIERS

def pytest_addoption(parser):
    parser.addoption('--long-check',action='store_true',help='pre-order RX-7 and PR-1')
    parser.addoption('--quick',action='store_true',help='nominal screens only')


def pytest_configure(config):
    config.quick = config.getoption('quick')
    config.long_check=config.getoption('long_check')
    if config.quick and config.long_check:
        raise pytest.UsageError('choose one run type')
    config.results = dict(cost5=None,cost20=None,part_types=None,boards_from_stock=None,
                          v5_ma=None,quick=config.quick,long_check=config.long_check,typical_only='check models/README.md')
    for key in IDS+['interface','diagnostic']:
        config.results[key] = dict(status='not run',sampled=False,worst=None,margin=None,
                                   case=None,command=None,method='with random' if not config.quick and key in ('RX-4','TX-4') else 'without random',tests=[])


@pytest.fixture(scope='session',autouse=True)
def design(request):
    from check import checked
    try:
        d = checked()
    except ValueError as e:
        request.config.results['interface']['error']=str(e)
        request.config.results['interface']['status']='fail'
        pytest.exit(str(e),returncode=2)
    from core import ALL
    request.config.results['operating_filters']={str(c):d.operating_filter(c) for c in ALL}
    d.long_check=request.config.long_check
    d.quick=request.config.quick
    request.config.results['schedule']=schedule(d)
    request.config.decks=d.decks
    request.config.journal=getattr(d,'journal',None)
    request.config.results['typical_only']=(d.path/'models/README.md').read_text()
    return d


@pytest.fixture
def result(request):
    return request.node.record


@pytest.fixture
def summary(request):
    return request.config.results


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    if config.quick and not config.option.keyword:
        items[:]=[i for i in items if i.get_closest_marker('long') is None or i.name=='test_diagnostic']
    else:
        if not config.quick:
            items[:]=[i for i in items if i.name!='test_diagnostic']
    if config.long_check:
        items[:]=[i for i in items if i.name in ('test_recovery','test_protection')]
    for item in items:
        layers = [m.name for m in item.iter_markers() if m.name in TIERS]
        marks = list(item.iter_markers('limit'))
        if len(layers)!=1 or len(marks)!=1:
            raise pytest.UsageError(f'{item.nodeid} needs one layer and one limit')
        entry=config.results[marks[0].args[0]]
        command=shlex.join([sys.executable,'-B',str(ROOT/'run.py'),
                            *(['--quick'] if config.quick else ['--long-check'] if config.long_check else []),'-k',item.name])
        entry['command']=command
        item.record=dict(layer=layers[0],partial=marks[0].kwargs.get('partial',False),
                         status='not run',seconds=0,worst=None,margin=None,case=None)
        entry['tests'].append(item.record)
    # Incremental cost with shared measurements, cheap layers always first.
    order='RX-1 RX-4 RX-5 RX-3 RX-10 RX-6 RX-8 TX-2 TX-1 TX-3 TX-5 TX-7 TX-6 TX-8 V5 RX-7 PR-1 LK-1'.split()
    def priority(item):
        key=item.get_closest_marker('limit').args[0]
        return TIERS.index(item.record['layer']),order.index(key) if key in order else -1
    items.sort(key=priority)
    checkpoint(config)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item,call):
    report=(yield).get_result()
    r=item.record
    r['seconds']+=report.duration
    if report.failed or report.skipped:
        r['error']=str(call.excinfo.value) if call.excinfo else 'skipped'
        r['status']='fail' if report.failed and isinstance(call.excinfo.value,AssertionError) else 'not run'
    elif report.when=='call':
        r['status']='pass'
    if report.when=='teardown':
        checkpoint(item.config)
        key=item.get_closest_marker('limit').args[0]
        reporter=item.config.pluginmanager.getplugin('terminalreporter')
        if reporter:
            reporter.write_line(f" {key} {item.config.results[key]['status']} ({r['seconds']:.2f} s)")


def pytest_sessionfinish(session,exitstatus):
    checkpoint(session.config)


def checkpoint(config):
    data=config.results
    if hasattr(config,'decks'):
        data['ngspice']={key:dict(stats,unique=len(stats['unique']))
                         for key,stats in config.decks.items()}
    journal=getattr(config,'journal',None)
    if journal:
        data['restart']=dict(fingerprint=journal.identity,reused=journal.hits,saved=journal.writes)
    for key in IDS+['interface','diagnostic']:
        e=data[key]
        for t in e['tests']:
            e.update({k:t[k] for k in ('worst','margin','case')})
            if t.get("completed") and t["status"] in ("pass","fail"):
                e.update(status=t["status"],sampled=True)
            elif t["margin"] is not None and t["margin"]<0:
                e["observed_failure"]=True
            if not t['partial'] and 'error' not in e:
                e['status']=t['status']
                e['sampled']=t['status']=='pass'
    if os.getenv('SDR_RESULTS'):
        p=ROOT/os.environ['SDR_RESULTS']
        if config.long_check:
            p=p.with_name(p.stem+'-long.json')
        tmp=p.with_suffix('.json.tmp')
        tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
        tmp.replace(p)


def schedule(d):
    """Describe the planned sample separately from completed verdicts."""
    from core import CARRIERS, TX, ALL
    from test_system import protection_cases
    info=dict(rx_hz=CARRIERS,tx_hz=TX,transients='nominal',
              initial_window_us=[100,300],near_window_us=[[1000,1200],[1200,1400]],
              near_db=1,near_fraction=.1,near_step_fraction=.5)
    if d.quick:
        return dict(info,diagnostic_only=True)
    ports=['RF_RX','RF_TX'][:d.config['antenna_ports']]
    grid=ALL if d.long_check else CARRIERS[1:2]
    info['PR-1']=dict(cases=sum(1 for c in grid for _ in protection_cases(c,ports,d.long_check)),
                      ramp_us=1000 if d.long_check else 50,tx_offset_hz=30000,
                      tone_offsets_hz=[0,10000] if d.long_check else [10000])
    info['RX-7']=dict(carrier_hz=CARRIERS[1],gain='low',offsets_hz=[20000,30000],
                      overload_us=10000 if d.long_check else 100,
                      after_stop_us=[1000,2000] if d.long_check else [100,200])
    if not d.long_check:
        info.update(random_draws={'RX-4':200,'TX-4':200},seed=1,
                    offsets_khz={'RX-1':[-10,10],'RX-3':[-30,30],'RX-5':[-10,10,100],
                                 'RX-6':[400],'RX-10':[-100,-30,-10,10,30,100],
                                 'TX-1/2/3/5/6/7':[-30,30],'TX-6 raw':[10,30,100]},
                    broadcast_hz=[530000,1705000],inactive_emission_hz=TX[1],
                    link=dict(pair='nominal',payload_bits=100000,ppm=[-30,30]))
    return info
