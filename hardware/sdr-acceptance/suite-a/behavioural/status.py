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
        case=json.loads(data)['case']
        groups[case.get('carrier'),case.get('unit')]+=1
    for group,n in sorted(groups.items(),key=str):
        print(n,'window records',group)
    # Recreate the nominal RX-1 keys without launching a simulation.
    import hashlib
    from core import CARRIERS,rows,windows
    from journal import dumps
    params={r['param']:float(r['nominal']) for r in rows(here/'seeded'/'parts.csv') if r['param']}
    corner=dict(temp=25,supply=5,params=params,at25=params,nominal=True)
    found=0
    for c in CARRIERS:
        hits=[]
        for scale in (1,2,(1,2),(2,2)):
            for w in windows(scale):
                token=hashlib.sha256(dumps(['window',['test_carriers',False,c,corner,scale,w]]).encode()).hexdigest()
                if db.execute('select 1 from cases where token=?',(token,)).fetchone():
                    hits.append((scale,w))
        if hits:
            print('RX-1',c,corner,'windows',len(hits),hits)
            found+=len(hits)
    print('Other window records',counts.get('window',0)-found)
