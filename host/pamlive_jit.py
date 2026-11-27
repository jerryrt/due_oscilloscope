"""The live PAM receiver's search between anchors, compiled by numba.

`pamlive.anchored` fixes the symbols a sample decides by itself and
searches the runs between them. In numpy that search - choosing each free
symbol's candidates, costing them, the Viterbi over each run - is many
passes over temporary arrays and a Python loop per step, and it held the
decoder at about 0.9 us a sample: real time at 1.02 Msps, but not with
room. Here it is one loop over the runs.

The same work as `pamlive._candidates`, `pamlive._cand_costs` and
`pamlive._runs`, with the same results to the bit: float32 throughout,
costs summed in sample order, the first minimum taken on a tie.
`tests/test_pamlive.py` holds the two to identical decisions, and the
numpy path stays as the oracle and as the path where numba is absent.

`nogil`: the live receiver reads the port on its own thread, and a
compiled function holds the interpreter lock for its whole run unless
told not to. Without it the reader stalled for every batch's search, the
port backed up and the receiving board overran its ADC ring once a batch
- 54-59 overrun frames in a 15 s run, PRBS lock lost dozens of times,
measured on linux-x1. numpy releases the lock inside its large
operations, which is why the slower numpy search never did this.
"""
import numpy as np
from numba import njit

BIG = np.float32(1e30)


@njit(cache=True, nogil=True)
def search(row, b, y, mean, inv, hlog, before, dec, at, exact, kk, pam):
    """Decide every free symbol between consecutive anchors `at`, in place.

    row[i], b[i], y[i]: sample i's symbol (sorted), table bin and value.
    mean, inv, hlog: the table [bin, x0, x1]; before: mean averaged over
    x1, [bin, x0]. dec holds the anchors' levels. `exact` searches every
    level (kk == pam); otherwise kk candidates about a centre.
    """
    n = dec.shape[0]
    first = np.full(n, -1, np.int64)
    last = np.full(n, -1, np.int64)
    for i in range(row.shape[0]):
        r = row[i]
        if first[r] < 0:
            first[r] = i
        last[r] = i
    half = kk // 2
    # fixed workspace: sized once to the longest run, reused by every run
    gmax = 0
    for q in range(at.shape[0] - 1):
        gmax = max(gmax, at[q + 1] - at[q] - 1)
    cand = np.empty((gmax + 2, kk), np.int64)
    bp = np.zeros((gmax + 1, kk), np.int64)
    cost = np.zeros((kk, kk), np.float32)
    metric = np.empty(kk, np.float32)
    new = np.empty(kk, np.float32)
    for q in range(at.shape[0] - 1):
        a0 = at[q]
        a1 = at[q + 1]
        g = a1 - a0 - 1
        if g <= 0:
            continue
        # candidates of the free symbols a0+1 .. a0+g
        for j in range(kk):
            cand[0, j] = dec[a0]
            cand[g + 1, j] = dec[a1]
        centre = dec[a0]
        for t in range(1, g + 1):
            sym = a0 + t
            if exact:
                for j in range(kk):
                    cand[t, j] = j
                continue
            x0 = centre
            ob = last[sym]
            nb = first[sym + 1] if sym + 1 < n else -1
            # as numpy does: an absent sample reads bin 0 at value 0, and
            # its spread counts as 0
            bb = b[ob] if ob >= 0 else 0
            yv = y[ob] if ob >= 0 else np.float32(0.0)
            lo_ = mean[bb, x0, 0]
            hi_ = mean[bb, x0, 0]
            best = np.abs(yv - mean[bb, x0, 0])
            oc = 0
            for x1 in range(1, pam):
                m = mean[bb, x0, x1]
                lo_ = min(lo_, m)
                hi_ = max(hi_, m)
                dd = np.abs(yv - m)
                if dd < best:
                    best = dd
                    oc = x1
            os_ = hi_ - lo_ if ob >= 0 else np.float32(0.0)
            bb = b[nb] if nb >= 0 else 0
            yv = y[nb] if nb >= 0 else np.float32(0.0)
            lo_ = before[bb, 0]
            hi_ = before[bb, 0]
            best = np.abs(yv - before[bb, 0])
            nc = 0
            for x1 in range(1, pam):
                m = before[bb, x1]
                lo_ = min(lo_, m)
                hi_ = max(hi_, m)
                dd = np.abs(yv - m)
                if dd < best:
                    best = dd
                    nc = x1
            ns_ = hi_ - lo_ if nb >= 0 else np.float32(0.0)
            if ob < 0 and nb < 0:
                centre = x0
            elif os_ >= ns_:
                centre = oc
            else:
                centre = nc
            for j in range(kk):
                cand[t, j] = min(max(centre - half + j, 0), pam - 1)
        # Viterbi over the run, from a0's level into a1's
        for j in range(kk):
            metric[j] = BIG
        metric[0] = np.float32(0.0)
        for t in range(g + 1):
            r = a0 + 1 + t
            for i in range(kk):
                for j in range(kk):
                    cost[i, j] = np.float32(0.0)
            if first[r] >= 0:
                for s_ in range(first[r], last[r] + 1):
                    bb = b[s_]
                    for i in range(kk):
                        c0 = cand[t, i]
                        for j in range(kk):
                            c1 = cand[t + 1, j]
                            d = y[s_] - mean[bb, c0, c1]
                            cost[i, j] += d * d * inv[bb, c0, c1] + hlog[bb, c0, c1]
            for j in range(kk):
                bestv = metric[0] + cost[0, j]
                arg = 0
                for i in range(1, kk):
                    v = metric[i] + cost[i, j]
                    if v < bestv:
                        bestv = v
                        arg = i
                new[j] = bestv
                bp[t, j] = arg
            for j in range(kk):
                metric[j] = new[j]
        st = 0
        for t in range(g, 0, -1):
            st = bp[t, st]
            dec[a0 + t] = cand[t, st]


def warm():
    """Compile `search` now, on a run of one symbol, so the first batch of
    a live stream does not: compiling holds the interpreter lock as long
    as the search would without `nogil`, and a cold cache took seconds."""
    pam, bins = 4, 2
    mean = np.zeros((bins, pam, pam), np.float32)
    inv = np.ones((bins, pam, pam), np.float32)
    search(np.array([0, 1, 2], np.int64), np.zeros(3, np.int64),
           np.zeros(3, np.float32), mean, inv, mean,
           np.zeros((bins, pam), np.float32), np.zeros(3, np.int64),
           np.array([0, 2], np.int64), True, pam, pam)

