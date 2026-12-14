"""Check the saved counterexamples. Assertions describe the reviewed revision."""
import json, math, re
from pathlib import Path

def record(name,key,status):
    data=json.loads(Path(name+'.json').read_text())[key]
    assert data['status']==status and data['sampled'], (name,data)
    print(name,key,status,data['worst'])
    return data['worst']

def log(name):
    data=Path(name+'.log').read_text()
    assert 'Traceback' not in data and data
    return data

record('load','TX-4','pass')
record('clockcase','CK-1','pass')
record('clockcase','RX-9','pass')
for key in ['CO-1','CK-1','RX-9']:
    record('dummy',key,'pass')
assert '9.90099010e+02' in log('direct')
assert log('indirect').count('A1 max 0.0')==2 and log('indirect').count('A1 max 3.999')==2
assert ' -0.272' in log('pins')
assert log('tx').count('corrected mA 113.')==2
assert float(log('fine').split()[-1])>.01
for name in ['nearby','levelspur']:
    pairs=re.findall(r'suite ratio (\S+) coherent fit (\S+)',log(name))
    assert len(pairs)==12 and all(float(a)<.01<float(b) for a,b in pairs)
levels=re.findall(r'wanted suite dBm (\S+) coherent dBm (\S+)',log('levelspur'))
assert len(levels)==4 and all(abs(float(a))<2<abs(float(b)) for a,b in levels)
assert log('legal').count('skipped')==2
assert '49469' in log('link')
assert '-30.04' in log('broadcast') and '-29.88' in log('broadcast')
assert '-96.93' in log('receive') and log('receive').count('-107.35')==2
assert '0.01054' in log('rximage')
assert '0.0386' in log('acfit')
assert log('gain').count('incremental dB [26.44')==8
assert '0.0132' in log('blocker') and '0.01689' in log('blocker')
assert log('recovery').count('-1.42')==2
assert 'over fail' in log('costs')
assert log('controls').count(' fail ')==2 and log('controls').count('TX8')==2
assert log('edges').count('pass')==3
assert record('loudcase','TX-8','pass') < 1e-4 < 10*.00323**2
assert record('quietcase','TX-8','fail') > 1e-4
print('All expected counterexamples recorded.')
