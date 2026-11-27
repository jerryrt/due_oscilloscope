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
        new = np.array([y[idx == i].mean() if np.any(idx == i) else c[i]
                        for i in range(pam)])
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


def _costs(s, ph, y, model, bins, ncomb, lo, hi, rows=None):
    """cost[k - lo, combo]: -log likelihood of symbol k's own samples;
    only the rows marked in `rows`, when given, are filled."""
    mean, inv, hlog = (m.reshape(bins, ncomb) for m in model)
    cost = np.zeros((hi - lo, ncomb), np.float32)
    row = s - lo
    if rows is not None:
        keep = rows[row]
        row, ph, y = row[keep], ph[keep], y[keep]
    if not len(row):
        return cost
    b = np.minimum((ph * bins).astype(np.int64), bins - 1)
    dd = y.astype(np.float32)[:, None] - mean[b]
    cost_s = dd * dd * inv[b] + hlog[b]
    first = np.r_[True, row[1:] != row[:-1]]
    start = np.maximum.accumulate(np.where(first, np.arange(len(row)), 0))
    rank = np.arange(len(row)) - start
    for r in range(int(rank.max()) + 1):
        at = rank == r
        cost[row[at]] += cost_s[at]
    return cost


def _bands(model, bins, pam):
    """Per bin: thresholds between the levels (the table averaged over the
    symbol before), and for each level the band of values that, under
    every symbol before, lies within ANCHOR_SIGMAS of that level's spread
    of its mean and further than ANCHOR_SIGMAS of each other level's own
    spread from that one's: (cuts[b, pam-1], low[b, pam], high[b, pam]).
    An empty band is low > high.

    Each other level is judged by its own spread: early in a symbol a
    level the edge has barely begun towards spreads by the edge's timing,
    and a sample that is close to the old level's mean is not far enough
    from the new one's to rule it out."""
    mean, inv, _ = (m.reshape(bins, pam, pam) for m in model)   # [b, x0, x1]
    sd = np.sqrt(0.5 / inv)
    avg = mean.mean(axis=1)
    cuts = np.sort((avg[:, 1:] + avg[:, :-1]) / 2, axis=1)
    k = ANCHOR_SIGMAS
    m1 = mean[:, :, :, None]                                     # the level
    m2 = mean[:, :, None, :]                                     # any other
    s2 = sd[:, :, None, :]
    other = ~np.eye(pam, dtype=bool)[None, None]
    inf = np.float32(np.inf)
    # clear of every other level by k of that level's own spread
    below = np.where(other & (m2 <= m1), m2 + k * s2, -inf).max(axis=3)
    above = np.where(other & (m2 > m1), m2 - k * s2, inf).min(axis=3)
    # and within k of the level's own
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
    level = np.zeros(len(yy), np.int64)
    for i in range(pam - 1):
        level += yy > cuts[b, i]
    clear = (yy >= low[b, level]) & (yy <= high[b, level])
    row = s - lo
    row, level = row[clear], level[clear]
    dec = np.zeros(n, np.int64)
    anchor = np.zeros(n, bool)
    dec[row] = level
    anchor[row] = True
    # a symbol whose clear samples disagree is not an anchor
    clash = np.zeros(n, bool)
    clash[row[level != dec[row]]] = True
    anchor &= ~clash
    anchor[0] = anchor[-1] = True                        # in the discarded edges
    at = np.flatnonzero(anchor)
    gap = np.diff(at) - 1
    if gap.max(initial=0) > MAX_RUN:
        # anchors too sparse to pay: the full trellis, bounded cost
        return viterbi(_costs(s, ph, y, model, bins, pam * pam, lo, hi), pam)
    need = np.zeros(n, bool)
    free = ~anchor
    need[free] = True
    need[1:][free[:-1]] = True                           # the row after a free one
    cost = _costs(s, ph, y, model, bins, pam * pam, lo, hi, rows=need)
    c = cost.reshape(n, pam, pam)
    for lo_len, hi_len in ((1, 1), (2, 2), (3, 4), (5, 8), (9, 16), (17, 32),
                           (33, MAX_RUN)):
        pick = (gap >= lo_len) & (gap <= hi_len)
        if pick.any():
            _runs(c, dec, at[:-1][pick], gap[pick], int(gap[pick].max()), pam)
    return dec


def _runs(c, dec, a0, g, longest, pam):
    """Exact search of the free runs that follow anchors `a0`, `g` long,
    right-aligned in `longest` + 1 steps; steps before a run's start hold
    its first anchor's level."""
    big = np.float32(1e30)
    m, steps = len(a0), longest + 1
    first = steps - (g + 1)                              # each run's first step
    sc = np.full((m, steps, pam, pam), big, np.float32)
    eye = np.arange(pam)
    sc[:, :, eye, eye] = 0.0                             # hold the level
    seg = np.repeat(np.arange(m), g + 1)
    off = np.arange(len(seg)) - np.repeat(np.cumsum(g + 1) - (g + 1), g + 1)
    sc[seg, first[seg] + off] = c[a0[seg] + 1 + off]
    end = dec[a0 + g + 1]                                # the next anchor
    keep = sc[np.arange(m), steps - 1, :, end].copy()
    sc[:, steps - 1] = big
    sc[np.arange(m), steps - 1, :, end] = keep
    metric = np.full((m, pam), big, np.float32)
    metric[np.arange(m), dec[a0]] = 0.0
    bp = np.empty((steps, m, pam), np.int8)
    best = np.empty((m, pam), np.float32)
    cand = np.empty((m, pam), np.float32)
    lt = np.empty((m, pam), bool)
    for t in range(steps):
        # the minimum over the symbol before, as elementwise steps
        np.add(metric[:, :1], sc[:, t, 0], out=best)
        bp[t] = 0
        for x0 in range(1, pam):
            np.add(metric[:, x0:x0 + 1], sc[:, t, x0], out=cand)
            np.less(cand, best, out=lt)
            np.copyto(best, cand, where=lt)
            np.copyto(bp[t], x0, where=lt)
        metric, best = best, metric
    st = end.copy()
    rows = np.arange(m)
    for t in range(steps - 1, 0, -1):
        st = bp[t, rows, st].astype(np.int64)
        k = t - 1 - first                                # free symbol index
        ok = (k >= 0) & (k < g)
        dec[a0[ok] + 1 + k[ok]] = st[ok]


class Receiver:
    """Samples in, decided symbols out. See the module docstring."""

    def __init__(self, rc_dac, rc_adc, prbs_n, pam=4):
        self.bps = prbs.bits_per_symbol(pam)     # refuses a non-power of two
        self.rc_dac, self.rc_adc, self.pam = float(rc_dac), float(rc_adc), pam
        self.prbs_n = prbs_n
        self.stage = "acquire"
        self.k = np.zeros(0, np.int64)        # retained samples
        self.y = np.zeros(0, np.float32)
        self.tau = np.zeros(0, np.float64)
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
        self.stage_y, self.stage_k = [], []   # samples not yet in a block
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
        self.tau = self._predict(k)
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
        self.k, self.y, self.tau = self.k[keep], self.y[keep], self.tau[keep]
        return start_sym, out

    # -- the stream ------------------------------------------------------------

    sync = None
    pending = 0
    staged = 0


    def feed(self, y, k):
        """Samples `y` at global sample numbers `k` (a gap is lost samples).

        Any number of samples at a time; the loop runs on blocks of
        TRACK_SAMPLES whatever the reads were. Returns (first symbol
        number, decided levels) or None.
        """
        self.stage_y.append(np.asarray(y, np.float32))
        self.stage_k.append(np.asarray(k, np.int64))
        self.staged += len(y)
        out = []
        while self.staged >= (ACQ_SAMPLES if self.stage == "acquire"
                              else TRACK_SAMPLES):
            r = self._block()
            if r is not None:
                out.append(r)
        if not out:
            return None
        return out[0][0], np.concatenate([o[1] for o in out])

    def _take_staged(self, n):
        y, k = np.concatenate(self.stage_y), np.concatenate(self.stage_k)
        self.stage_y, self.stage_k = [y[n:]], [k[n:]]
        self.staged -= n
        return y[:n], k[:n]

    def _block(self):
        if self.stage == "acquire":
            self.y, self.k = self._take_staged(ACQ_SAMPLES)
            self._acquire()
            self.stage = "train"
        else:
            y, k = self._take_staged(TRACK_SAMPLES)
            tau = self._track(k, y.astype(float))
            self.k = np.concatenate([self.k, k])
            self.y = np.concatenate([self.y, y])
            self.tau = np.concatenate([self.tau, tau])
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
        if self.staged:
            y, k = self._take_staged(self.staged)
            self.tau = np.concatenate([self.tau, self._track(k, y.astype(float))])
            self.k = np.concatenate([self.k, k])
            self.y = np.concatenate([self.y, y])
        if not len(self.k):
            return None
        return self._detect(final=True)
