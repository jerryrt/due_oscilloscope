"""Replay the bundled campaign up to the first miss, with no solver writes."""
import os
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
os.environ['SDR_DESIGN']=str(here/'seeded')
os.environ['SDR_JOURNAL']=str(here/'journal')
os.environ['SDR_WORKERS']='1'
from journal import Journal, fingerprint
from test_limits import test_dac_load
from test_static import test_carriers
from check import checked

class Missing(Exception):
    pass


def replay(self,kind,key,fn):
    def miss():
        raise Missing(kind,key)
    return lookup(self,kind,key,miss)


if __name__=='__main__':
    db=here/'journal'/(fingerprint(here/'seeded')+'.sqlite3')
    if not db.is_file():
        sys.exit('No matching journal')
    lookup=Journal.cached
    Journal.cached=replay
    d=checked()
    d.quick=False
    for fn in (test_dac_load,test_carriers):
        result=dict(worst=None)
        try:
            fn(d,result)
        except AssertionError:
            assert result['completed'] and result['margin']<0
        except Missing as exc:
            kind,key=exc.args
            print('First missing measurement',kind,key[:4])
            assert fn is test_carriers and not result.get('completed')
            assert abs(result['worst']+6.0206)<.001
            break
        print(fn.__name__,result['worst'],result['case'])
    print('Reused',d.journal.hits,'saved',d.journal.writes)
    assert d.journal.writes==0
