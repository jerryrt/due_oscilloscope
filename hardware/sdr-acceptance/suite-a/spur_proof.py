"""Run with timeout 1800 python3 -B spur_proof.py.

Focused RX-3 witness, not a completed design campaign.
"""
import os
import sys
import time
from unittest.mock import patch
import numpy as np
import core
import steady
import test_rx
from check import checked


def main():
    os.environ['SDR_DESIGN'] = str(core.ROOT/'fixtures/spur')
    base = checked()
    base.quick = True
    c = 6765000
    unit = core.instance(base,c,5,25,(),(),1)
    r = steady.Receiver(unit,c,'low')
    pair = [r.sampled(f,.135/max(abs(r.response(f,0)[0]))) for f in (30000,-30000)]
    with patch.object(test_rx,'sampled',side_effect=lambda d,c,g,f:pair[int(f<0)]), \
         patch.object(test_rx,'rx_sense',return_value=test_rx.sense(*pair[0])):
        matrix=test_rx.calibration(unit,c,'low',30000)
        ratio=max(test_rx.image_ratio(matrix,f,*pins)
                  for f,pins in zip((30000,-30000),pair))
    test_rx.calibration.cache_clear()
    print('storage rank',r.circuit.rank,'rejection',-20*np.log10(max(ratio,1e-16)),flush=True)
    assert r.circuit.rank == 8 and ratio < 1e-10
    if '--diagnostic-only' in sys.argv:
        print('PSS diagnostic only. RX-3 regression not run.')
        sys.exit(2)
    start = time.monotonic()
    # Warm the nominal cache (the null is far from the repeat threshold) with independent signed stimuli.
    from concurrent.futures import ThreadPoolExecutor
    def precompute(args):
        scale,f = args
        d = core.instance(base,c,5,25,(),(),scale)
        print(scale,f,test_rx.sampled(d,c,"low",f),time.monotonic()-start,flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(precompute,[(s,f) for f in (30000,-30000) for s in (1,)]))
    result = dict(worst=None,margin=None,case=None)
    with patch.object(test_rx,'GAINS',('low',)), patch.object(test_rx,'OFF',(30000,-30000)):
        test_rx.test_rx_image(base,result)
    assert result['worst']<1e-10 and result['margin']>0
    print('RX-3 paired nominal null',result,time.monotonic()-start)


if __name__ == '__main__':
    main()
