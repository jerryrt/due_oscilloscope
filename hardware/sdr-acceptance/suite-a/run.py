"""Run from any directory with SDR_DESIGN set. Forward pytest selection flags."""
import os
import sys

for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
os.environ['SDR_RESULTS'] = 'results.json'
sys.dont_write_bytecode = True

import pytest
from core import ROOT

if __name__ == '__main__':
    if "--estimate" in sys.argv or (len(sys.argv)==1):
        from check import checked
        from estimate import estimate
        estimate(checked())
        if "--estimate" in sys.argv:
            sys.exit(0)
    sys.exit(pytest.main([str(ROOT), '-q', '--tb=short', *sys.argv[1:]]))
