"""Read-only progress for the bundled circuit, including interrupted tests."""
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from journal import fingerprint

key = fingerprint(here/'seeded')
print('Expected journal',key)
path = here/'journal'/(key+'.sqlite3')
if not path.is_file():
    sys.exit('No matching journal. Check the suite, fixture and tool versions.')
results = here/'results.json'
if results.is_file():
    report=json.loads(results.read_text())
    if report.get('restart',{}).get('fingerprint')==key:
        for name,item in report.items():
            if isinstance(item,dict) and 'status' in item:
                print(name,item['status'],item['worst'])
    else:
        print('Results checkpoint has no matching fingerprint yet.')
with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
    counts=dict(db.execute('select kind,count(*) from cases group by kind'))
    print(sum(counts.values()),'records',counts)
    # Each entry is one reduced window, not a completed corner.
    groups=Counter()
    for data, in db.execute("select data from cases where kind='window'"):
        case=json.loads(data)[0]['case']
        groups[case.get('carrier'),case.get('unit')]+=1
    for group,n in sorted(groups.items(),key=str):
        print(n,'window records',group)
    # Recreate RX-1's nominal and individual screen inputs in sampler order.
    # Only count journal hits, never schedule a simulation or change a record.
    import hashlib
    import os
    from core import CARRIERS, Design
    from journal import dumps
    os.environ['SDR_DESIGN']=str(here/'seeded')
    os.environ.pop('SDR_JOURNAL',None)
    design=Design()
    design.quick=False
    found=set()
    class Stop(Exception):
        pass
    class Immediate:
        def submit(self,fn,corner):
            if not ('screen' in corner or 'nominal' in corner):
                raise Stop
            fn(corner)
            return self
        def result(self):
            return [0.]
    def inspect(corner):
        hits=[]
        for scale in [1,2,(1,2),(2,2)]:
            for w in (0,1):
                token=hashlib.sha256(dumps(['window',['test_carriers',False,c,corner,scale,w,None]]).encode()).hexdigest()
                if db.execute('select 1 from cases where token=?',(token,)).fetchone():
                    hits.append((scale,w))
                    found.add(token)
        if hits:
            print('RX-1',c,corner,'windows',len(hits),hits if len(hits)<8 else '')
    for c in CARRIERS:
        try:
            design._sample(Immediate(),c,inspect,False,False)
        except Stop:
            pass
    print('Other window records',counts.get('window',0)-len(found))
