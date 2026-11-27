"""A live PAM receiver for a second board's DAC: samples in, symbols out.

`Receiver.feed()` takes the ADC samples as they arrive, a chunk at a
time, and returns the symbols it has decided. It is told the symbol rate
in source ticks, the receiver's ADC RC and the PRBS the link trains on;
it is not told the clock ratio, the levels, the delay, the channel or
where in the PRBS the source is. Every stage is a fixed amount of numpy
work per chunk, so the cost per sample does not grow with the run.

Clock recovery is blind. Settled samples sit on one of the levels and a
sample inside an edge does not, so a sample's distance from its nearest
level, summed with a phasor at the symbol rate, points at where in the
symbol the edges are: the eye-closure line. On acquisition the line's
phase is read over sixteen sub-blocks and their slope is the clock
ratio's error. After it, the line is read on every chunk against the
time base the loop predicts: the chunk is corrected by its own phase
error and the rate by a share of it, a second-order loop, so the drift of
two crystals is followed without a pattern.

The channel is a table, as in `tools/link_capacity.py`: what a sample
reads at each one-tick place in its symbol for every (x[s-1], x[s]). It is trained once. The receiver decides its first symbols
blind - a Viterbi on a table of the levels joined by a ramp at the edge,
refitted twice to its own decisions - finds where the PRBS's recurrence
holds in those bits, seeds a register from it and regenerates the
pattern for TRAIN_SYMBOLS symbols, which is the table's ground truth.
From then on it never consults the PRBS: a Viterbi over the table
decides, and the table keeps learning from those decisions with a
forgetting factor.

What the receiver decides during training is not a measurement of the
link; `trained_from` says where the decision-directed symbols start.
"""
import numpy as np

import prbs

try:
    import pamlive_jit as _jit
except ImportError:                     # numba absent: the numpy search
    _jit = None
#: The compiled search when numba is there; the numpy one is the oracle
#: the tests hold it to, and the path without numba.
USE_JIT = True

#: Samples read before the first decision: levels, clock ratio, phase.
ACQ_SAMPLES = 1 << 18
#: Sub-blocks the acquisition reads the line's phase in.
ACQ_BLOCKS = 16
#: Symbols of regenerated PRBS the table is trained on.
TRAIN_SYMBOLS = 200_000
#: Symbols before and after its own that a sample's value depends on in
#: the table. A symbol starts EDGE_LEAD ticks before the eye-closure
#: centre, so nothing in it has begun to move towards the next one: a
#: sample is (x[s-1], x[s]) and no more, 16 cells a bin and 4 Viterbi
#: states, a quarter of the work of carrying x[s+1] as well.
BACK, AHEAD = 1, 0
#: Ticks from the start of an edge to its eye-closure centre. On a
#: synthetic two-clock PRBS15Q at 1 Msym/s with a 12-tick settling edge,
#: a lead of 2 ticks read BER 3.5e-2, 5 read 1.3e-2, 12 and 16 read 0.
EDGE_LEAD = 14.0
#: The blind table's edge: a ramp this many ticks wide, centred on the
#: eye-closure centre (the 250-300 ns edge measured in equivalent time).
RAMP_TICKS = 12.0
#: Rounds the blind decisions refit their own table before the PRBS search.
BOOT_ROUNDS = 2
#: Ticks a table bin spans: an edge slews about 150 codes a tick.
BIN_TICKS = 1
#: Viterbi blocks: decisions kept, and the symbols either side run over.
VIT_CORE, VIT_EDGE = 1024, 32
NORM_EVERY = 8
#: A sample fixes its symbol when it sits this many of its own spreads
#: inside that level's decision region under every symbol before it.
ANCHOR_SIGMAS = 6.0
#: Other levels, either side by value, a sample must be clear of to fix
#: its symbol; a level the edge has barely begun towards sits within a
#: few levels of the old one.
NEIGHBOURS = 4
#: Above this many levels a full trellis does not fit (PAM16 is 256
#: states a symbol, PAM64 4096): a run too long is split instead.
TRELLIS_MAX_PAM = 8
#: Samples costed at once in the full trellis, and cells of run search
#: held at once: memory bounds.
CHUNK_ROWS = 4096
RUN_CELLS = 1 << 22
#: Candidate levels a free symbol is searched over above TRELLIS_MAX_PAM:
#: the nearest to its own last sample's slice, either side.
CANDIDATES = 5
#: The longest run between anchors searched as a run; a batch with a
#: longer one takes the full blocked Viterbi instead.
MAX_RUN = 64
#: Samples gathered between detections. The Viterbi's Python loop runs
#: VIT_CORE + 2 VIT_EDGE steps whatever the batch, all its blocks side by
#: side, so a batch this size pays for the loop once in 0.26 s of
#: samples: it is the decoder's latency, and what keeps it real time.
DETECT_SAMPLES = 1 << 18
#: Real samples the receiver keeps for its eye, from the first
#: decision-directed symbols on.
EYE_POINTS = 200_000
#: The most samples one feed() may bring: a 256 KiB read.
MAX_READ = 1 << 17
#: Samples the loop reads the line's phase on, whatever the reads were:
#: its noise and the rate's gain are then fixed.
TRACK_SAMPLES = 1 << 16
#: Share of a block's phase error the rate takes (the loop's integral
#: gain); the phase itself is corrected in full.
RATE_GAIN = 0.5
#: Weight a chunk's samples have against the table's history: about
#: 1 / FORGET chunks of memory.
FORGET = 0.02
#: PRBS search: bits past the register a candidate seed must obey the
#: recurrence for, bits it must then predict, the share it must get
#: right, and how many candidates are tried.
SYNC_RUN, SYNC_CHECK, SYNC_AGREE, SYNC_CANDIDATES = 16, 20_000, 0.62, 64
# A wrong seed agrees on 0.5 +- 0.0035 over SYNC_CHECK bits, so 0.62 is
# 34 sigma clear of it; the right one agreed on 0.72 at 1.36 Msym/s on a
# 0.98 Msps receiver, where 28% of symbols have no sample.
#: A training-window symbol error rate above this means the PRBS was
#: found in the wrong place or the time base is wrong: a wrong sync on
#: PAM4 decides 3 symbols in 4 wrong. Below it the rate is the link's own,
#: and it is reported, not refused: 1.25 Msym/s read 0.061 here.
TRAIN_FAIL = 0.5


class LinkError(RuntimeError):
    pass


def kmeans_levels(y, pam, rounds=30):
    """Level codes as cluster centres, started at the quantiles."""
    y = np.asarray(y, float)
    c = np.quantile(y, (np.arange(pam) + 0.5) / pam)
    for _ in range(rounds):
        cut = (c[1:] + c[:-1]) / 2
        idx = np.searchsorted(cut, y)
        cnt = np.bincount(idx, minlength=pam)
        tot = np.bincount(idx, y, minlength=pam)
        new = np.where(cnt > 0, tot / np.maximum(cnt, 1), c)
        if np.allclose(new, c, atol=1e-3):
            break
        c = new
    return np.sort(c)


def closure(y, tau, levels, rc_dac):
    """Phase, in ticks, of the eye-closure line over these samples."""
    cut = (levels[1:] + levels[:-1]) / 2
    d = np.abs(y - levels[np.searchsorted(cut, y)])
    z = np.sum(d * np.exp(2j * np.pi * (tau % rc_dac) / rc_dac))
    return float(np.angle(z) * rc_dac / (2 * np.pi)), float(np.abs(z) / max(d.sum(), 1e-9))


def wrap(x, period):
    return (x + period / 2) % period - period / 2


class Table:
    """Mean and spread of a sample per (place bin, symbols around it)."""

    def __init__(self, bins, pam):
        self.bins, self.pam = bins, pam
        self.ncomb = pam ** (BACK + AHEAD + 1)
        size = bins * self.ncomb
        self.n = np.zeros(size)
        self.s1 = np.zeros(size)
        self.s2 = np.zeros(size)
        self.prior_mean = None
        self.prior_var = None

    def cells(self, ph, comb):
        b = np.minimum((ph * self.bins).astype(np.int64), self.bins - 1)
        return b * self.ncomb + comb

    def add(self, cell, y, weight=1.0):
        m = len(self.n)
        self.n += weight * np.bincount(cell, minlength=m)
        self.s1 += weight * np.bincount(cell, y, minlength=m)
        self.s2 += weight * np.bincount(cell, y * y, minlength=m)

    def forget(self, keep):
        self.n *= keep
        self.s1 *= keep
        self.s2 *= keep

    def set_prior(self, cell, y, digits):
        """A linear model per bin, for the cells the data leaves thin."""
        b = cell // self.ncomb
        comb = cell % self.ncomb
        pm = np.empty((self.bins, self.ncomb))
        pv = np.empty((self.bins, self.ncomb))
        full = np.hstack([np.ones((self.ncomb, 1)), digits])
        for i in range(self.bins):
            at = b == i
            if at.sum() < 8:
                pm[i] = np.mean(y)
                pv[i] = np.var(y)
                continue
            a = full[comb[at]]
            w = np.linalg.lstsq(a, y[at], rcond=None)[0]
            pm[i] = full @ w
            pv[i] = max(np.mean((a @ w - y[at]) ** 2), 1.0)
        self.prior_mean, self.prior_var = pm.ravel(), pv.ravel()

    def model(self, prior=4.0):
        """(mean, 1 / (2 var), log(var) / 2) per cell, float32."""
        n = self.n
        mean = (self.s1 + prior * self.prior_mean) / (n + prior)
        within = np.maximum(self.s2 - self.s1 * self.s1 / np.maximum(n, 1e-9), 0)
        var = np.maximum((within + prior * self.prior_var) / (n + prior), 0.25)
        return (mean.astype(np.float32), (0.5 / var).astype(np.float32),
                (0.5 * np.log(var)).astype(np.float32))


def combos(sym, idx, pam):
    """Index of (x[i-BACK] .. x[i+AHEAD]) for each i in `idx`."""
    c = np.zeros(len(idx), np.int64)
    for j in range(-BACK, AHEAD + 1):
        c = c * pam + sym[idx + j]
    return c


def viterbi(cost, pam):
    """x[k + AHEAD] for every row k of cost[k, combo]; blocks side by side.

    Row k belongs to the samples of symbol k and is indexed by
    (x[k-BACK] .. x[k+AHEAD]); every block of VIT_CORE decisions is run
    VIT_EDGE symbols beyond either end with nothing known there.

    A state is the last BACK + AHEAD symbols. The combination index is
    (oldest symbol, state); the costs are laid out (state, oldest), so a
    step is a broadcast of the metric and a minimum over the contiguous
    last axis: no gathers. The metric is renormalised every NORM_EVERY
    steps, which float32 holds with room to spare.
    """
    d = BACK + AHEAD
    nst = pam ** d
    rest = nst // pam
    n = len(cost)
    nb = -(-n // VIT_CORE)
    span = VIT_CORE + 2 * VIT_EDGE
    pad = np.zeros((nb * VIT_CORE + 2 * VIT_EDGE, cost.shape[1]), np.float32)
    pad[VIT_EDGE:VIT_EDGE + n] = cost
    rows = np.arange(span)[:, None] + np.arange(nb)[None, :] * VIT_CORE
    blk = np.ascontiguousarray(
        pad[rows].reshape(span, nb, pam, nst).transpose(0, 1, 3, 2))
    blk = blk.reshape(span, nb, rest, pam, pam)       # (.., rest, new, oldest)
    metric = np.zeros((nb, nst), np.float32)
    bp = np.empty((span, nb, nst), np.uint8)
    for t in range(span):
        mt = metric.reshape(nb, pam, rest).transpose(0, 2, 1)[:, :, None, :]
        cand = (blk[t] + mt).reshape(nb, nst, pam)
        bp[t] = cand.argmin(axis=2)
        metric = cand.min(axis=2)
        if t % NORM_EVERY == 0:
            metric -= metric.min(axis=1, keepdims=True)
    st = np.argmin(metric, axis=1)
    dec = np.empty((span, nb), np.int64)
    ar = np.arange(nb)
    for t in range(span - 1, -1, -1):
        dec[t] = st % pam
        st = bp[t, ar, st].astype(np.int64) * rest + st // pam
    return dec[VIT_EDGE:VIT_EDGE + VIT_CORE].T.ravel()[:n]


def decide(s, ph, y, model, bins, ncomb, pam, lo, hi):
    """Decisions x[k + AHEAD] for symbols k = lo .. hi-1 from the samples
    (symbol, place, value) of those symbols and a table model: the
    Viterbi's answer, computed by `anchored` where the table allows."""
    if (BACK, AHEAD) != (1, 0):
        return viterbi(_costs(s, ph, y, model, bins, ncomb, lo, hi), pam)
    return anchored(s, ph, y, model, bins, pam, lo, hi)


def _costs(s, ph, y, model, bins, ncomb, lo, hi):
    """cost[k - lo, combo]: -log likelihood of symbol k's own samples, for
    the full trellis (TRELLIS_MAX_PAM levels at most)."""
    mean, inv, hlog = (m.reshape(bins, ncomb) for m in model)
    row = s - lo
    cost = np.zeros((hi - lo, ncomb), np.float32)
    for a in range(0, len(row), CHUNK_ROWS):
        sl = slice(a, a + CHUNK_ROWS)
        b = np.minimum((ph[sl] * bins).astype(np.int64), bins - 1)
        dd = y[sl].astype(np.float32)[:, None] - mean[b]
        cost_s = dd * dd * inv[b] + hlog[b]
        r = row[sl]
        first = np.r_[True, r[1:] != r[:-1]]
        start = np.maximum.accumulate(np.where(first, np.arange(len(r)), 0))
        rank = np.arange(len(r)) - start
        for k in range(int(rank.max()) + 1 if len(r) else 0):
            at = rank == k
            cost[r[at]] += cost_s[at]
    return cost


def _bands(model, bins, pam):
    """Per bin: thresholds between the levels (the table averaged over the
    symbol before), and for each level the band of values that, under
    every symbol before, lies within ANCHOR_SIGMAS of that level's spread
    of its mean and further than ANCHOR_SIGMAS of each of the NEIGHBOURS
    nearest other levels' own spreads from that level's mean, on either
    side: (cuts[b, pam-1], low[b, pam], high[b, pam]). An empty band is
    low > high.

    The neighbours are by value, not by level: early in a symbol every
    level reads what the symbol before left and the means do not rise
    with the level. Each is judged by its own spread: early in a symbol a
    level the edge has barely begun towards spreads by the edge's timing,
    and a sample near the old level's mean is not far enough from it to
    rule it out. A single largest spread for the whole row is not used:
    at 64 levels most of a bin's 4096 cells are thinly trained and carry
    a prior wide enough to close every band, and a board stream then
    anchored too few symbols to decode in real time."""
    mean, inv, _ = (m.reshape(bins, pam, pam) for m in model)   # [b, x0, x1]
    sd = np.sqrt(0.5 / inv)
    avg = mean.mean(axis=1)
    cuts = np.sort((avg[:, 1:] + avg[:, :-1]) / 2, axis=1)
    k = ANCHOR_SIGMAS
    order = np.argsort(mean, axis=2, kind="stable")
    ms = np.take_along_axis(mean, order, axis=2)                  # by value
    ss = np.take_along_axis(sd, order, axis=2)
    inf = np.float32(np.inf)
    below_s = np.full(ms.shape, -inf, np.float32)
    above_s = np.full(ms.shape, inf, np.float32)
    for d in range(1, min(pam - 1, NEIGHBOURS) + 1):
        np.maximum(below_s[:, :, d:], ms[:, :, :-d] + k * ss[:, :, :-d],
                   out=below_s[:, :, d:])
        np.minimum(above_s[:, :, :-d], ms[:, :, d:] - k * ss[:, :, d:],
                   out=above_s[:, :, :-d])
    below = np.empty_like(below_s)
    above = np.empty_like(above_s)
    np.put_along_axis(below, order, below_s, axis=2)
    np.put_along_axis(above, order, above_s, axis=2)
    low = np.maximum(below, mean - k * sd).max(axis=1)           # over x0
    high = np.minimum(above, mean + k * sd).min(axis=1)
    return cuts, low, high


def anchored(s, ph, y, model, bins, pam, lo, hi):
    """The Viterbi's answer, searching only where the samples leave doubt.

    A sample that lies inside one level's decision region whatever the
    symbol before was, ANCHOR_SIGMAS of its spread clear of the
    thresholds (`_bands`), fixes its symbol: an anchor. Between two anchors
    the free symbols are searched exactly from the cost table, every run
    of similar length side by side, starting at one anchor's level and
    ending at the next one's. Costs are built only for the free symbols
    and the symbol after each run, so with a settled sample in most
    symbols the work is a fraction of a full trellis.
    """
    n = hi - lo
    cuts, low, high = _bands(model, bins, pam)
    b = np.minimum((ph * bins).astype(np.int64), bins - 1)
    yy = y.astype(np.float32)
    # the level by arithmetic: the levels are near enough uniform in a bin
    # to round to, and the band check below refuses any it gets wrong
    top = cuts[:, -1] + (cuts[:, -1] - cuts[:, 0]) / max(pam - 2, 1) / 2
    bot = cuts[:, 0] - (cuts[:, -1] - cuts[:, 0]) / max(pam - 2, 1) / 2
    stp = np.maximum((top - bot) / (pam - 1), 1e-3)
    level = np.clip(np.rint((yy - bot[b]) / stp[b]), 0, pam - 1).astype(np.int64)
    clear = (yy >= low[b, level]) & (yy <= high[b, level])
    row = s - lo
    dec = np.zeros(n, np.int64)
    anchor = np.zeros(n, bool)
    dec[row[clear]] = level[clear]
    anchor[row[clear]] = True
    # a symbol whose clear samples disagree is not an anchor
    clash = np.zeros(n, bool)
    clash[row[clear][level[clear] != dec[row[clear]]]] = True
    anchor &= ~clash
    anchor[0] = anchor[-1] = True                        # in the discarded edges
    at = np.flatnonzero(anchor)
    gap = np.diff(at) - 1
    if gap.max(initial=0) > MAX_RUN:
        if pam <= TRELLIS_MAX_PAM:
            # anchors too sparse to pay: the full trellis, bounded cost
            return viterbi(_costs(s, ph, y, model, bins, pam * pam, lo, hi), pam)
        # too many levels for a trellis: split each long run at every
        # MAX_RUN-th symbol on that symbol's own last sample
        last = np.r_[row[1:] != row[:-1], True]
        guess = np.zeros(n, np.int64)
        guess[row[last]] = level[last]
        for a0, g in zip(at[:-1][gap > MAX_RUN], gap[gap > MAX_RUN]):
            cut_at = np.arange(a0 + MAX_RUN, a0 + g + 1, MAX_RUN)
            anchor[cut_at] = True
            dec[cut_at] = guess[cut_at]
        at = np.flatnonzero(anchor)
        gap = np.diff(at) - 1
    if _jit is not None and USE_JIT:
        mean, inv, hlog = (np.ascontiguousarray(m.reshape(bins, pam, pam))
                           for m in model)
        exact = pam <= TRELLIS_MAX_PAM
        _jit.search(row, b, yy, mean, inv, hlog,
                    np.ascontiguousarray(mean.mean(axis=2)), dec, at, exact,
                    pam if exact else CANDIDATES, pam)
        return dec
    free = ~anchor
    if pam <= TRELLIS_MAX_PAM:
        cand = np.broadcast_to(np.arange(pam), (n, pam)).copy()
    else:
        cand = _candidates(row, b, yy, model, bins, pam, anchor, dec, at, gap)
    cand[anchor] = dec[anchor, None]
    kk = cand.shape[1]
    need = free.copy()
    need[1:] |= free[:-1]                                # the row after a free one
    rc, pos = _cand_costs(s, ph, y, model, bins, pam, lo, need, cand)
    for lo_len, hi_len in ((1, 1), (2, 2), (3, 4), (5, 8), (9, 16), (17, 32),
                           (33, MAX_RUN)):
        pick = (gap >= lo_len) & (gap <= hi_len)
        if not pick.any():
            continue
        a0s, gs = at[:-1][pick], gap[pick]
        longest = int(gs.max())
        per = max(1, RUN_CELLS // ((longest + 1) * kk * kk))
        for i in range(0, len(a0s), per):
            _runs(rc, pos, cand, dec, a0s[i:i + per], gs[i:i + per], longest)
    return dec


def _candidates(row, b, y, model, bins, pam, anchor, dec, at, gap):
    """Candidate levels of every free symbol, CANDIDATES about a centre.

    A free symbol's samples all lie in edges, so slicing one against the
    settled thresholds lands between the old level and the new. The centre
    is read off the table instead, from whichever of two samples moves
    more with the unknown level: the symbol's own last sample, inverted
    along the new level given the level before; or the next symbol's
    first sample, which reads this symbol's level before its own edge has
    moved, inverted along the level before. Runs are walked in order, so
    a free symbol's level before is the centre just found."""
    n = len(anchor)
    mean = model[0].reshape(bins, pam, pam)                      # [b, x0, x1]
    before = mean.mean(axis=2)                                   # [b, x0]
    lastk = np.r_[row[1:] != row[:-1], True]
    firstk = np.r_[True, row[1:] != row[:-1]]
    own_b = np.full(n, -1, np.int64)
    own_y = np.zeros(n, np.float32)
    own_b[row[lastk]] = b[lastk]
    own_y[row[lastk]] = y[lastk]
    nxt_b = np.full(n, -1, np.int64)
    nxt_y = np.zeros(n, np.float32)
    nxt_b[row[firstk] - 1] = b[firstk]                           # of symbol k+1
    nxt_y[row[firstk] - 1] = y[firstk]
    centre = dec.copy()
    lv = np.arange(pam)
    for p in range(1, int(gap.max(initial=0)) + 1):
        sym = at[:-1][gap >= p] + p                              # p-th free of each run
        x0 = centre[sym - 1]
        ob, nb = own_b[sym], nxt_b[sym]
        # own sample: |y - mean[b, x0, x1]| over x1; its spread over x1
        oc = np.argmin(np.abs(own_y[sym, None] - mean[np.maximum(ob, 0), x0]), axis=1)
        os_ = np.ptp(mean[np.maximum(ob, 0), x0], axis=1) * (ob >= 0)
        ncand = np.argmin(np.abs(nxt_y[sym, None] - before[np.maximum(nb, 0)]), axis=1)
        ns_ = np.ptp(before[np.maximum(nb, 0)], axis=1) * (nb >= 0)
        centre[sym] = np.where(os_ >= ns_, oc, ncand)
        centre[sym[(ob < 0) & (nb < 0)]] = x0[(ob < 0) & (nb < 0)]
    r = CANDIDATES // 2
    return np.clip(centre[:, None] + np.arange(-r, r + 1), 0, pam - 1)


def _cand_costs(s, ph, y, model, bins, pam, lo, need, cand):
    """cost[packed row, i, j]: -log likelihood of symbol k's samples under
    (x[k-1], x[k]) = (cand[k-1, i], cand[k, j]), for the rows in `need`;
    and each row's packed index or -1."""
    mean, inv, hlog = (m.reshape(bins, pam * pam) for m in model)
    kk = cand.shape[1]
    pos = np.cumsum(need) - 1
    pos[~need] = -1
    row = s - lo
    keep = need[row] & (row > 0)
    row, ph, y = row[keep], ph[keep], y[keep].astype(np.float32)
    cost = np.zeros((int(pos.max(initial=-1)) + 1, kk, kk), np.float32)
    if not len(row):
        return cost, pos
    b = np.minimum((ph * bins).astype(np.int64), bins - 1)
    # an anchor's candidates are one level: a row with one fixed side needs
    # kk combinations, not kk^2
    fixed0 = (cand[row - 1] == cand[row - 1][:, :1]).all(axis=1)
    fixed1 = (cand[row] == cand[row][:, :1]).all(axis=1)
    cost_s = np.empty((len(row), kk, kk), np.float32)
    mf, vf, hf = mean.ravel(), inv.ravel(), hlog.ravel()
    for sel, ii, jj in ((fixed0 & ~fixed1, slice(0, 1), slice(None)),
                        (~fixed0 & fixed1, slice(None), slice(0, 1)),
                        (fixed0 & fixed1, slice(0, 1), slice(0, 1)),
                        (~fixed0 & ~fixed1, slice(None), slice(None))):
        if not sel.any():
            continue
        c0 = cand[row[sel] - 1][:, ii]
        c1 = cand[row[sel]][:, jj]
        flat = b[sel][:, None, None] * (pam * pam) + c0[:, :, None] * pam + c1[:, None, :]
        d = y[sel][:, None, None] - mf[flat]
        cost_s[sel] = d * d * vf[flat] + hf[flat]                # broadcasts
    prow = pos[row]
    first = np.r_[True, prow[1:] != prow[:-1]]
    start = np.maximum.accumulate(np.where(first, np.arange(len(prow)), 0))
    rank = np.arange(len(prow)) - start
    for k in range(int(rank.max()) + 1):
        at = rank == k
        cost[prow[at]] += cost_s[at]
    return cost, pos


def _runs(rc, pos, cand, dec, a0, g, longest):
    """Exact search of the free runs that follow anchors `a0`, `g` long,
    over each symbol's candidates, right-aligned in `longest` + 1 steps;
    steps before a run's start hold its first anchor's level. A state is
    an index into the symbol's candidates; an anchor's are all one level,
    so its index 0 stands for it."""
    big = np.float32(1e30)
    kk = cand.shape[1]
    m, steps = len(a0), longest + 1
    first = steps - (g + 1)                              # each run's first step
    sc = np.full((m, steps, kk, kk), big, np.float32)
    eye = np.arange(kk)
    sc[:, :, eye, eye] = 0.0                             # hold the level
    seg = np.repeat(np.arange(m), g + 1)
    off = np.arange(len(seg)) - np.repeat(np.cumsum(g + 1) - (g + 1), g + 1)
    sc[seg, first[seg] + off] = rc[pos[a0[seg] + 1 + off]]
    # into the next anchor: only its index 0
    last = sc[:, steps - 1, :, 0].copy()
    sc[:, steps - 1] = big
    sc[:, steps - 1, :, 0] = last
    metric = np.full((m, kk), big, np.float32)
    metric[:, 0] = 0.0
    bp = np.empty((steps, m, kk), np.uint8)
    best = np.empty((m, kk), np.float32)
    cnd = np.empty((m, kk), np.float32)
    lt = np.empty((m, kk), bool)
    for t in range(steps):
        # the minimum over the symbol before, as elementwise steps
        np.add(metric[:, :1], sc[:, t, 0], out=best)
        bp[t] = 0
        for x0 in range(1, kk):
            np.add(metric[:, x0:x0 + 1], sc[:, t, x0], out=cnd)
            np.less(cnd, best, out=lt)
            np.copyto(best, cnd, where=lt)
            np.copyto(bp[t], x0, where=lt)
        metric, best = best, metric
    st = np.zeros(m, np.int64)
    rows = np.arange(m)
    for t in range(steps - 1, 0, -1):
        st = bp[t, rows, st].astype(np.int64)
        k = t - 1 - first                                # free symbol index
        ok = (k >= 0) & (k < g)
        sym = a0[ok] + 1 + k[ok]
        dec[sym] = cand[sym, st[ok]]


class Window:
    """Samples kept in place: fixed arrays, written after the last sample
    and trimmed from the front by sliding the rest down, never regrown.
    `k`, `y`, `tau` are views of what is held."""

    def __init__(self, capacity, timed=True):
        self.cap = int(capacity)
        self._k = np.empty(self.cap, np.int64)
        self._y = np.empty(self.cap, np.float32)
        self._tau = np.empty(self.cap, np.float64) if timed else None
        self.n = 0

    k = property(lambda self: self._k[:self.n])
    y = property(lambda self: self._y[:self.n])
    tau = property(lambda self: self._tau[:self.n])

    def append(self, k, y, tau=None):
        m = len(k)
        if self.n + m > self.cap:
            raise LinkError(f"window of {self.cap} samples overflowed")
        self._k[self.n:self.n + m] = k
        self._y[self.n:self.n + m] = y
        if tau is not None:
            self._tau[self.n:self.n + m] = tau
        self.n += m

    def drop(self, m):
        """Forget the first `m` samples."""
        rest = self.n - m
        self._k[:rest] = self._k[m:self.n]
        self._y[:rest] = self._y[m:self.n]
        if self._tau is not None:
            self._tau[:rest] = self._tau[m:self.n]
        self.n = rest


class Receiver:
    """Samples in, decided symbols out. See the module docstring."""

    def __init__(self, rc_dac, rc_adc, prbs_n, pam=4):
        self.bps = prbs.bits_per_symbol(pam)     # refuses a non-power of two
        self.rc_dac, self.rc_adc, self.pam = float(rc_dac), float(rc_adc), pam
        self.prbs_n = prbs_n
        self.stage = "acquire"
        # every buffer sized once: the acquisition, the training window
        # at this rate, a detection batch and a read, with room to spare
        train = int(TRAIN_SYMBOLS * rc_dac / rc_adc) + 4 * TRACK_SAMPLES
        self.win = Window(ACQ_SAMPLES + train + DETECT_SAMPLES + MAX_READ)
        self.stage_buf = Window(ACQ_SAMPLES + TRACK_SAMPLES + MAX_READ,
                                timed=False)
        self.levels = None
        self.rate = self.rc_adc               # source ticks a sample
        self.anchor = None                    # (k, tau) the model runs from
        self.theta = None                     # the edge's phase, the reference
        self.trained_from = None              # first decision-directed symbol
        self.next_sym = None                  # first symbol not yet decided
        self.table = Table(max(16, int(rc_dac) // BIN_TICKS), pam)
        self.digits = np.array(
            [(np.arange(self.table.ncomb) // pam ** (BACK + AHEAD - i)) % pam
             for i in range(BACK + AHEAD + 1)]).T
        self.log = []                         # per-block loop state
        self.eye_t = np.zeros(0, np.float32)  # ticks from a symbol change
        self.eye_y = np.zeros(0, np.uint16)

        self.report = {}

    # -- the time base ---------------------------------------------------

    def _predict(self, k):
        k0, t0 = self.anchor
        return t0 + (k - k0) * self.rate

    def _where(self, tau):
        u = (tau - self.theta + EDGE_LEAD) / self.rc_dac
        s = np.floor(u).astype(np.int64)
        return s, u - s

    def _acquire(self):
        y, k = self.y.astype(float), self.k
        self.levels = kmeans_levels(y, self.pam)
        tau0 = k * self.rc_adc
        part = np.array_split(np.arange(len(y)), ACQ_BLOCKS)
        th = np.array([closure(y[p], tau0[p], self.levels, self.rc_dac)[0]
                       for p in part])
        mid = np.array([k[p].mean() for p in part])
        th = np.unwrap(th * 2 * np.pi / self.rc_dac) * self.rc_dac / (2 * np.pi)
        slope = np.polyfit(mid, th, 1)[0]
        # the edge's phase in nominal ticks falls back by the rate's error
        self.rate = self.rc_adc - slope
        self.anchor = (int(k[0]), float(k[0] * self.rc_adc))
        self.win._tau[:self.win.n] = self._predict(k)
        self.theta, strength = closure(y, self.tau, self.levels, self.rc_dac)
        self.report["acquire"] = {
            "levels": [round(float(v), 1) for v in self.levels],
            "ppm": float((self.rate / self.rc_adc - 1) * 1e6),
            "line_strength": strength,
            "phase_rms_ticks": float(np.std(th - np.polyval(np.polyfit(mid, th, 1), mid)))}

    def _track(self, k, y):
        """Time base of a new chunk, the loop advanced by it."""
        tau = self._predict(k)
        th, _ = closure(y, tau, self.levels, self.rc_dac)
        err = wrap(th - self.theta, self.rc_dac)
        tau = tau - err
        if len(k) >= TRACK_SAMPLES // 2:          # a short last block reads noise
            self.rate -= RATE_GAIN * err / max(k[-1] - k[0], 1) * 2
        self.anchor = (int(k[-1]), float(tau[-1]))
        self.log.append((int(k[0]), float(err), float(self.rate)))
        return tau

    # -- training ----------------------------------------------------------

    def _blind_model(self):
        """The table before anything is known: each level held until the
        edge, a straight ramp across it to the next, and the spread of a
        settled sample everywhere but the ramp, where a tick of timing
        error costs the ramp's slope."""
        lv = self.levels
        bins = self.table.bins
        place = (np.arange(bins) + 0.5) / bins * self.rc_dac   # ticks into symbol
        g = np.clip((place - (EDGE_LEAD - RAMP_TICKS / 2)) / RAMP_TICKS, 0, 1)
        x0 = self.digits[:, 0]
        x1 = self.digits[:, -1]
        step = lv[x1] - lv[x0]
        mean = lv[x0][None, :] + step[None, :] * g[:, None]
        cut = (lv[1:] + lv[:-1]) / 2
        settled = np.abs(self.y - lv[np.searchsorted(cut, self.y)])
        # the noise of samples on a level: those within a quarter step
        near = settled[settled < np.diff(lv).min() / 4]
        noise = max((1.4826 * float(np.median(near))) ** 2, 1.0)
        slope = (step[None, :] / RAMP_TICKS) * ((g[:, None] > 0) & (g[:, None] < 1))
        var = noise + slope ** 2
        return (mean.ravel().astype(np.float32), (0.5 / var).ravel().astype(np.float32),
                (0.5 * np.log(var)).ravel().astype(np.float32))

    def _first_decisions(self, s, ph):
        """Symbols of the acquisition window, decided blind: the Viterbi on
        the blind table, then twice on a table fitted to its own last
        decisions."""
        lo, hi = int(s.min()), int(s.max()) + 1
        bins, nc = self.table.bins, self.table.ncomb
        y = self.y.astype(np.float32)
        model = self._blind_model()
        for rnd in range(1 + BOOT_ROUNDS):
            dec = decide(s, ph, y, model, bins, nc, self.pam, lo, hi)
            if rnd == BOOT_ROUNDS:
                break
            sym = np.zeros(hi - lo + AHEAD + 1, np.int64)
            sym[AHEAD:AHEAD + len(dec)] = dec
            inner = (s >= lo + BACK) & (s < hi - AHEAD)
            t = Table(bins, self.pam)
            cell = t.cells(ph[inner], combos(sym, s[inner] - lo, self.pam))
            t.set_prior(cell, y[inner].astype(float), self.digits)
            t.add(cell, y[inner].astype(float))
            model = t.model()
        return lo + AHEAD, dec

    def _sync(self, lo, lev):
        """(first symbol of the regenerated PRBS, its levels from there).

        The first decisions can be poor - above the receiver's sample rate
        some symbols have no sample at all - so no run of perfect bits is
        assumed. Every short run that obeys the recurrence is a candidate
        seed; each predicts SYNC_CHECK bits on, and the one that agrees
        best with the decisions wins if it agrees on at least SYNC_AGREE of
        them. A wrong seed agrees on half.
        """
        b = prbs.to_bits(lev, self.pam)
        taps = prbs.TAPS[self.prbs_n]
        big = max(taps)
        e = prbs.recurrence_misses(b, taps)
        bad = np.flatnonzero(e)
        edges = np.concatenate([[-1], bad, [len(e)]])
        runs = np.diff(edges) - 1
        ok = np.flatnonzero(runs >= SYNC_RUN)
        best = None
        for i in ok[:SYNC_CANDIDATES]:
            u = big + edges[i] + 1 + SYNC_RUN        # bits before u obey it
            if u + SYNC_CHECK > len(b):
                break
            pred = prbs.extend(b[u - self.prbs_n:u], taps,
                               self.prbs_n + SYNC_CHECK)[self.prbs_n:]
            agree = float(np.mean(pred == b[u:u + SYNC_CHECK]))
            if best is None or agree > best[0]:
                best = (agree, u)
        if best is None or best[0] < SYNC_AGREE:
            raise LinkError("the PRBS was not found in the first decisions"
                            + ("" if best is None else
                               f" (best seed agrees on {best[0]:.2f})"))
        agree, u = best
        self.report["sync"] = {"agree": agree, "candidates": int(min(len(ok), SYNC_CANDIDATES))}
        more = prbs.extend(b[u - self.prbs_n:u], taps,
                           self.prbs_n + self.bps * (TRAIN_SYMBOLS + 1))
        ref = more[self.prbs_n:]                    # bits from u on
        pad = -u % self.bps                         # finish the symbol
        ref, u = ref[pad:], u + pad
        return (lo + u // self.bps,
                prbs.from_bits(ref[:self.bps * TRAIN_SYMBOLS], self.pam))

    def _train(self):
        s, ph = self._where(self.tau)
        if self.sync is None:
            lo, lev = self._first_decisions(s, ph)
            self.sync = self._sync(lo, lev)
        s0, truth = self.sync
        end = s0 + len(truth)
        if s.max() < end + AHEAD + 1:
            return False                            # not enough yet
        at = (s >= s0 + BACK) & (s < end - AHEAD)
        cell = self.table.cells(ph[at], combos(truth, s[at] - s0, self.pam))
        y = self.y[at].astype(float)
        self.table.set_prior(cell, y, self.digits)
        self.table.add(cell, y)
        self.trained_from = end
        self.next_sym = s0 + BACK + VIT_EDGE
        self.truth = (s0, truth)
        return True

    # -- detection -----------------------------------------------------------

    def _detect(self, final=False):
        """Decide every symbol whose samples and look-ahead are in."""
        s, ph = self._where(self.tau)
        last = int(s.max()) - AHEAD - (0 if final else VIT_EDGE + 1)
        if last <= self.next_sym:
            return None
        lo = self.next_sym - VIT_EDGE
        hi = last + VIT_EDGE if not final else int(s.max()) + 1
        a, z = np.searchsorted(s, [lo, hi])
        ss, pp, yy = s[a:z], ph[a:z], self.y[a:z]
        dec = decide(ss, pp, yy, self.table.model(), self.table.bins,
                     self.table.ncomb, self.pam, lo, hi)   # x[k + AHEAD]
        first_sym = lo + AHEAD
        take_lo = self.next_sym - first_sym
        take_hi = last - first_sym
        out = dec[take_lo:take_hi]
        start_sym = self.next_sym
        if "train_ser" not in self.report:
            # the training window, decided as data and held to its truth
            s0, truth = self.truth
            syms = start_sym + np.arange(len(out))
            at = (syms >= s0) & (syms < s0 + len(truth))
            if at.sum() > 1000:
                ser = float(np.mean(out[at] != truth[syms[at] - s0]))
                self.report["train_ser"] = ser
                if ser > TRAIN_FAIL:
                    raise LinkError(f"training window decided with symbol "
                                    f"error rate {ser:.3f}: wrong sync or "
                                    f"time base")
        # learn from the decisions, the training window's truth where it applies
        sym = np.zeros(len(dec) + AHEAD + 1, np.int64)
        sym[AHEAD:AHEAD + len(dec)] = dec
        inner = (ss >= lo + BACK + VIT_EDGE) & (ss < last - AHEAD)
        if inner.any():
            idx = ss[inner] - lo
            cell = self.table.cells(pp[inner], combos(sym, idx, self.pam))
            self.table.forget(1 - FORGET)
            self.table.add(cell, yy[inner].astype(float), weight=FORGET *
                           self.table.n.sum() / max(inner.sum(), 1))
        if len(self.eye_t) < EYE_POINTS and self.next_sym >= self.trained_from:
            # the eye as the receiver sees it: every real sample at its
            # place in a two-symbol window, on the recovered clock
            at = (ss >= self.next_sym) & (ss < last)
            room = EYE_POINTS - len(self.eye_t)
            t = ((ss[at] % 2) + pp[at]) * self.rc_dac - EDGE_LEAD
            self.eye_t = np.concatenate([self.eye_t, t[:room].astype(np.float32)])
            self.eye_y = np.concatenate([self.eye_y, yy[at][:room].astype(np.uint16)])
        self.next_sym = last
        # drop what no later decision needs
        keep = s >= self.next_sym - VIT_EDGE - BACK - 2
        # the samples are in time order, so what is kept is a tail
        self.win.drop(int(np.argmax(keep)) if keep.any() else self.win.n)
        return start_sym, out

    # -- the stream ------------------------------------------------------------

    sync = None
    pending = 0
    # the retained samples, views of the fixed window
    k = property(lambda self: self.win.k)
    y = property(lambda self: self.win.y)
    tau = property(lambda self: self.win.tau)


    def feed(self, y, k):
        """Samples `y` at global sample numbers `k` (a gap is lost samples).

        Any number of samples at a time; the loop runs on blocks of
        TRACK_SAMPLES whatever the reads were. Returns (first symbol
        number, decided levels) or None.
        """
        self.stage_buf.append(np.asarray(k, np.int64), np.asarray(y, np.float32))
        out = []
        while self.stage_buf.n >= (ACQ_SAMPLES if self.stage == "acquire"
                              else TRACK_SAMPLES):
            r = self._block()
            if r is not None:
                out.append(r)
        if not out:
            return None
        return out[0][0], np.concatenate([o[1] for o in out])

    def _block(self):
        st = self.stage_buf
        if self.stage == "acquire":
            self.win.append(st.k[:ACQ_SAMPLES], st.y[:ACQ_SAMPLES])
            st.drop(ACQ_SAMPLES)
            self._acquire()
            self.stage = "train"
        else:
            k, y = st.k[:TRACK_SAMPLES], st.y[:TRACK_SAMPLES]
            self.win.append(k, y, self._track(k, y.astype(float)))
            st.drop(TRACK_SAMPLES)
        if self.stage == "train":
            if not self._train():
                return None
            self.stage = "run"
        self.pending += TRACK_SAMPLES
        if self.pending < DETECT_SAMPLES:
            return None
        self.pending = 0
        return self._detect()

    def finish(self):
        """Decide what is left, the last part block included."""
        if self.stage != "run":
            return None
        st = self.stage_buf
        if st.n:
            k, y = st.k, st.y
            self.win.append(k, y, self._track(k, y.astype(float)))
            st.drop(st.n)
        if not len(self.k):
            return None
        return self._detect(final=True)
