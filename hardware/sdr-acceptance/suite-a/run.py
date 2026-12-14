"""Run from any directory with SDR_DESIGN set. Forward pytest selection flags."""
import os
import sys
import signal

for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
os.environ.setdefault('SDR_RESULTS','results.json')
sys.dont_write_bytecode = True

import pytest
from pathlib import Path
from core import ROOT

if __name__ == '__main__':
    # A second invocation replays completed cases. --fresh keeps old evidence intact.
    import tempfile
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    directory=Path(os.getenv('SDR_JOURNAL',ROOT/'.resume'))
    if '--fresh' in sys.argv:
        sys.argv.remove('--fresh')
        directory.mkdir(exist_ok=True)
        directory=Path(tempfile.mkdtemp(dir=directory))
    os.environ['SDR_JOURNAL']=str(directory)
    print(f'Case journal in {directory}',flush=True)
    if "--estimate" in sys.argv or (len(sys.argv)==1):
        from check import checked
        from estimate import estimate
        estimate(checked())
        if "--estimate" in sys.argv:
            sys.exit(0)
    status=pytest.main([str(ROOT), '-q', '--tb=short', *sys.argv[1:]])
    sys.exit(status)
