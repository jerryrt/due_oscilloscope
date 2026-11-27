"""A live PAM receiver for a second board's DAC: samples in, symbols out.

`Receiver.feed()` takes the ADC samples as they arrive, a read at a time,
and returns the symbols it has decided. It is told the symbol rate in
source ticks, the receiver's ADC RC and the PRBS the link trains on; it
is not told the clock ratio, the levels, the delay, the channel or where
in the PRBS the source is.

The link runs at SPS_MIN to SPS_MAX receiver samples a symbol. The DAC
holds each level for the whole symbol and leaves it in an edge of about
ten ticks, so at SPS_MIN every symbol has at least one sample on its
settled level, and a symbol is decided from its own samples and the one
symbol before it, with no sequence search. That is what makes the cost
per sample fixed and small.

After the start, every symbol whose samples are all in is decided in the
read that completes it: the receiver holds only the symbol a read ends
inside. The decision delay is the read's own processing.

Clock recovery is blind. Settled samples sit on one of the levels and a
sample inside an edge does not, so a sample's distance from its nearest
level, summed with a phasor at the symbol rate, points at where in the
symbol the edges are: the eye-closure line. On acquisition the line's
phase is read over sixteen sub-blocks and their slope is the clock
ratio's error. After it, each sample's time is predicted as it arrives,
and the line is summed over every BLOCK samples against that prediction:
a second-order loop takes a share of the error into the phase and a
smaller share into the rate for the samples that follow, so the drift of
two crystals is followed without a pattern and nothing waits for it.

The channel is a table, as in `tools/link_capacity.py`: what a sample
reads at each one-tick place in its symbol for every (x[s-1], x[s]), a
mean and a spread. A symbol is decided by the level that best explains
all of its samples under the table, the symbol before it taken from the
decisions - decision feedback - in two vectorised passes: the first with
each symbol's predecessor sliced from its best sample, the second with
the first pass's decisions. Above CANDIDATES levels only the nearest
CANDIDATES to the slice are weighed.

The table is trained once. The receiver decides its first symbols blind
on a table of the levels joined by a ramp at the edge, refitted twice to
its own decisions, finds where the PRBS's recurrence holds in those
bits, seeds a register from it and regenerates the pattern for
TRAIN_SYMBOLS symbols, which is the table's ground truth. From then on
it never consults the PRBS: the table keeps learning from the decisions
with a forgetting factor, the detector's copy refreshed a few bins at a
time.

What the receiver decides during training is not a measurement of the
link; `trained_from` says where the decision-directed symbols start.
"""
import numpy as np

import prbs

#: Receiver samples a symbol the link may run at. Below SPS_MIN a symbol
#: can miss every settled sample (an edge is about ten ticks, and at the
#: board's ADC RC 44 the settled share of a symbol is RC_DAC - 8 ticks);
#: above SPS_MAX the receiver's sample rate, not the link, is idle.
SPS_MIN, SPS_MAX = 1.25, 2.0
#: Samples read before the first decision: levels, clock ratio, phase.
ACQ_SAMPLES = 1 << 18
#: Sub-blocks the acquisition reads the line's phase in.
ACQ_BLOCKS = 16
#: Symbols of regenerated PRBS the table is trained on.
TRAIN_SYMBOLS = 200_000
#: Samples the loop sums the line over before it steps. It sets the
#: loop's noise, not the decision delay: symbols are decided as they
#: complete.
BLOCK = 4096
#: The loop: share of a block's phase error taken into the phase, and
#: into the rate (per block's span).
LOOP_KP, LOOP_KI = 0.5, 0.05
#: Ticks from the start of a symbol to its edge's eye-closure centre. A
#: symbol starts this far before the centre, so nothing in it has begun
#: to move towards the next one: a sample is (x[s-1], x[s]) and no more.
EDGE_LEAD = 2.0
#: The blind table's edge: a ramp this many ticks wide, centred on the
#: eye-closure centre (the 250-300 ns edge measured in equivalent time).
RAMP_TICKS = 12.0
#: Rounds the blind decisions refit their own table before the PRBS search.
BOOT_ROUNDS = 2
#: Ticks a table bin spans: an edge slews about 150 codes a tick.
BIN_TICKS = 1
#: Levels a symbol is weighed over above this many: the nearest to the
#: slice of its best sample, either side.
CANDIDATES = 5
#: The table learns from every block's decisions, forgetting FORGET of
#: its history every LEARN_SAMPLES: about 1 / FORGET of those of memory.
#: The detector's copy of it is refreshed a few bins a block, so that
#: every bin is fresh every LEARN_SAMPLES and no block pays for all.
LEARN_SAMPLES = 1 << 18
FORGET = 0.02
#: ADC codes: slicing a sample is a lookup in a table this long.
CODES = 4096
#: Steps a tick the loop's phasor table is read at.
PHASOR_STEPS = 64
#: Real samples the receiver keeps for its eye, from the first
#: decision-directed symbols on.
EYE_POINTS = 200_000
#: The most samples one feed() may bring: a 256 KiB read.
MAX_READ = 1 << 17
#: PRBS search: bits past the register a candidate seed must obey the
#: recurrence for, bits it must then predict, the share it must get
#: right, and how many candidates are tried.
SYNC_RUN, SYNC_CHECK, SYNC_AGREE, SYNC_CANDIDATES = 16, 20_000, 0.62, 64
# A wrong seed agrees on 0.5 +- 0.0035 over SYNC_CHECK bits, so 0.62 is
# 34 sigma clear of it.
#: A training-window symbol error rate above this means the PRBS was
#: found in the wrong place or the time base is wrong: a wrong sync on
#: PAM4 decides 3 symbols in 4 wrong. Below it the rate is the link's own,
#: and it is reported, not refused.
TRAIN_FAIL = 0.5


class LinkError(RuntimeError):
    pass


def sps_ok(rc_dac, rc_adc):
    """Whether the pair keeps SPS_MIN to SPS_MAX samples a symbol."""
    return SPS_MIN <= rc_dac / rc_adc <= SPS_MAX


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
    """Mean and spread of a sample per (place bin, x[s-1], x[s])."""

    def __init__(self, bins, pam):
        self.bins, self.pam = bins, pam
        self.ncomb = pam * pam
        size = bins * self.ncomb
        self.n = np.zeros(size)
        self.s1 = np.zeros(size)
        self.s2 = np.zeros(size)
        self.prior_mean = None
        self.prior_var = None
        # the weight a sample added now carries: it grows as the history
        # is forgotten, so forgetting touches only the cells a sample adds
        self.scale = 1.0

    def cells(self, ph, comb):
        b = np.minimum((ph * self.bins).astype(np.int64), self.bins - 1)
        return b * self.ncomb + comb

    def add(self, cell, y, weight=1.0):
        m = len(self.n)
        self.n += weight * np.bincount(cell, minlength=m)
        self.s1 += weight * np.bincount(cell, y, minlength=m)
        self.s2 += weight * np.bincount(cell, y * y, minlength=m)

    def learn(self, cell, y, keep):
        """Add samples at the weight of now, then age the history by
        `keep` - by raising the weight of what comes next."""
        w = self.scale
        np.add.at(self.n, cell, w)
        np.add.at(self.s1, cell, w * y)
        np.add.at(self.s2, cell, w * y * y)
        self.scale /= keep
        if self.scale > 1e30:                # rare: renormalise the sums
            self.n /= self.scale
            self.s1 /= self.scale
            self.s2 /= self.scale
            self.scale = 1.0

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

    def model(self, prior=4.0, cells=slice(None)):
        """[mean, 1 / (2 var), log(var) / 2] per cell, float32 (cells, 3);
        counts are in samples of now's weight, against which `prior`
        weighs the linear model."""
        k = 1.0 / self.scale
        n, s1, s2 = self.n[cells] * k, self.s1[cells] * k, self.s2[cells] * k
        mean = (s1 + prior * self.prior_mean[cells]) / (n + prior)
        within = np.maximum(s2 - s1 * s1 / np.maximum(n, 1e-9), 0)
        var = np.maximum((within + prior * self.prior_var[cells]) / (n + prior), 0.25)
        return np.stack([mean, 0.5 / var, 0.5 * np.log(var)], 1).astype(np.float32)


class Model:
    """A table's cells as the detector reads them, with what it derives:
    how well a sample in each bin tells x[s]'s levels apart - one level
    step of x[s] against the spread there, which is small both inside the
    edge and before it, where the sample still reads x[s-1] - and the
    settled levels a best sample is sliced against."""

    def __init__(self, cells, bins, pam):
        self.bins, self.pam = bins, pam
        # a cell's three numbers in 16 bytes, so one gather fetches a cell
        self.four = np.zeros((len(cells), 4), np.float32)
        self.cells = self.four.view(np.complex128).ravel()
        self.score = np.empty(bins, np.float32)
        self.best = None
        self.update(0, bins, cells)

    def update(self, b0, b1, cells):
        """Bins b0 .. b1-1 from these cells, and what they decide."""
        pam = self.pam
        self.four[b0 * pam * pam:b1 * pam * pam, :3] = cells
        c = cells.reshape(b1 - b0, pam, pam, 3)
        step = np.diff(c[..., 0], axis=2)                   # along x[s]
        inv = (c[..., 1:, 1] + c[..., :-1, 1]) / 2
        self.score[b0:b1] = np.median(step * step * inv, axis=(1, 2))
        best = int(np.argmax(self.score))
        if self.best == best and not b0 <= best < b1:
            return
        self.best = best
        m = self.four[best * pam * pam:(best + 1) * pam * pam, 0].reshape(pam, pam)
        lv = np.diagonal(m).astype(np.float64)               # x[s-1] = x[s]
        # the slice of every ADC code, so slicing is a lookup, and its
        # distance from that level, which the clock's loop sums
        code = np.arange(CODES)
        self.slice = np.searchsorted(np.sort((lv[1:] + lv[:-1]) / 2),
                                     code).astype(np.intp)
        self.dist = np.abs(code - lv[self.slice])


def detect(r, b, y, model, nsym, prev):
    """Decisions for symbols 0 .. nsym-1 from samples sorted by symbol.

    r[i], b[i], y[i]: sample i's symbol, table bin and value; `prev` is
    the decision of the symbol before 0. A symbol no sample falls in
    (lost frames) repeats the one before it. Returns int64 levels.

    A symbol holds at most a few samples (SPS_MAX, and one more where the
    clocks' ratio rounds up), so its samples are a symbol's slots 0, 1,
    ..: sums and best-of over a symbol are a loop over the slots, not a
    reduction over ragged groups.
    """
    pam = model.pam
    n = len(r)
    if n == 0:
        return np.full(nsym, prev, np.int64)
    new = np.empty(n, bool)
    new[0] = True
    np.not_equal(r[1:], r[:-1], out=new[1:])
    starts = np.flatnonzero(new)
    g = len(starts)
    ends = np.empty(g, np.int64)
    ends[:-1] = starts[1:]
    ends[-1] = n
    slots = int((ends - starts).max())
    sym = r[starts]
    # slot m of each symbol, or n (a sample of zero cost) where it has none
    later = []
    for m in range(1, slots):
        at = starts + m
        at[at >= ends] = n
        later.append(at)
    # each symbol's best sample, sliced: the centre of its candidates
    score = np.empty(n + 1, np.float32)
    np.take(model.score, b, out=score[:n])
    score[n] = -1.0
    best = starts.copy()
    for at in later:
        better = np.take(score, at) > np.take(score, best)
        best[better] = at[better]
    centre = np.take(model.slice, np.take(y, best).astype(np.intp))
    k = min(pam, CANDIDATES)
    grp = np.cumsum(new) - 1
    if pam > CANDIDATES:
        cand = centre[:, None] + (np.arange(k) - k // 2)
        np.clip(cand, 0, pam - 1, out=cand)
        c1 = np.take(cand, grp, axis=0)                     # (n, K)
    else:
        cand = np.broadcast_to(np.arange(k), (g, k))
        c1 = np.arange(k)
    row = b * (pam * pam)
    yy = y.astype(np.float32)[:, None]
    hold = None
    if g < nsym:                        # symbols with no sample repeat the last
        have = np.zeros(nsym + 1, bool)
        have[0] = True
        have[1 + sym] = True
        hold = np.maximum.accumulate(np.where(have, np.arange(nsym + 1), 0))
    full = np.empty(nsym + 1, np.int64)                     # [prev, dec...]
    cost = np.zeros((n + 1, k), np.float32)
    got = np.minimum(centre, pam - 1)
    for _ in range(2):
        full[0] = prev
        full[1 + sym] = got
        if hold is not None:
            full = full[hold]
        x0 = np.take(full, r)                               # x[s-1]
        row_x0 = row + x0 * pam
        t = np.take(model.cells, row_x0[:, None] + c1).view(np.float32)
        t = t.reshape(n, k, 4)
        d = yy - t[..., 0]
        np.multiply(d, d, out=d)
        np.multiply(d, t[..., 1], out=d)
        np.add(d, t[..., 2], out=cost[:n])
        tot = np.take(cost, starts, axis=0)
        for at in later:
            tot += np.take(cost, at, axis=0)
        j = np.argmin(tot, axis=1)
        got = np.take_along_axis(cand, j[:, None], axis=1)[:, 0]
    full[0] = prev
    full[1 + sym] = got
    if hold is not None:
        full = full[hold]
    return full[1:].copy()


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
        if not sps_ok(rc_dac, rc_adc):
            raise LinkError(
                f"{rc_dac / rc_adc:.3f} samples a symbol (DAC RC {rc_dac}, ADC "
                f"RC {rc_adc}): the receiver runs at {SPS_MIN} to {SPS_MAX}")
        self.rc_dac, self.rc_adc, self.pam = float(rc_dac), float(rc_adc), pam
        self.prbs_n = prbs_n
        self.stage = "acquire"
        # every buffer sized once: the acquisition and training window at
        # this rate, a block's carry, and a read waiting to be blocked
        train = int(TRAIN_SYMBOLS * rc_dac / rc_adc) + 4 * BLOCK
        self.win = Window(ACQ_SAMPLES + train + 2 * MAX_READ)
        self.stage_buf = Window(ACQ_SAMPLES + MAX_READ, timed=False)
        self.loop_z, self.loop_n, self.loop_k0 = 0j, 0, None
        self.levels = None
        self.rate = self.rc_adc               # source ticks a sample
        self.anchor = None                    # (k, tau) the model runs from
        self.theta = None                     # the edge's phase, the reference
        self.trained_from = None              # first decision-directed symbol
        self.next_sym = None                  # first symbol not yet decided
        self.last_dec = 0                     # the symbol before next_sym
        self.table = Table(max(16, int(rc_dac) // BIN_TICKS), pam)
        self.model = None
        self.refresh_at = 0                   # next bin the detector refreshes
        self.refresh_due = 0.0                # bins owed a refresh
        self.digits = np.array([np.arange(pam * pam) // pam,
                                np.arange(pam * pam) % pam]).T
        self.log = []                         # per-block loop state
        self.eye_t_buf = np.empty(EYE_POINTS, np.float32)  # ticks from a symbol change
        self.eye_y_buf = np.empty(EYE_POINTS, np.uint16)
        self.eye_n = 0
        self.sync = None
        self.report = {}
        # the line's phasor by place in the symbol, PHASOR_STEPS a tick
        place = (np.arange(int(rc_dac) * PHASOR_STEPS) + 0.5) / PHASOR_STEPS
        self.ph_re = np.cos(2 * np.pi * place / rc_dac)
        self.ph_im = np.sin(2 * np.pi * place / rc_dac)
        self.dist = None

    eye_t = property(lambda self: self.eye_t_buf[:self.eye_n])
    eye_y = property(lambda self: self.eye_y_buf[:self.eye_n])

    # -- the time base ---------------------------------------------------

    def _predict(self, k):
        k0, t0 = self.anchor
        return t0 + (k - k0) * self.rate

    def _where(self, tau):
        u = (tau - self.theta + EDGE_LEAD) / self.rc_dac
        s = np.floor(u).astype(np.int64)
        return s, u - s

    def _bins(self, ph):
        bins = self.table.bins
        return np.minimum((ph * bins).astype(np.int64), bins - 1)

    def _acquire(self):
        y, k = self.win.y.astype(float), self.win.k
        self.levels = kmeans_levels(y, self.pam)
        code = np.arange(CODES)
        near = np.searchsorted((self.levels[1:] + self.levels[:-1]) / 2, code)
        self.dist = np.abs(code - self.levels[near])        # code -> to its level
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
        self.theta, strength = closure(y, self.win.tau, self.levels, self.rc_dac)
        self.anchor = (int(k[-1]), float(self.win.tau[-1]))
        self.report["acquire"] = {
            "levels": [round(float(v), 1) for v in self.levels],
            "ppm": float((self.rate / self.rc_adc - 1) * 1e6),
            "line_strength": strength,
            "phase_rms_ticks": float(np.std(th - np.polyval(np.polyfit(mid, th, 1), mid)))}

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
        x1 = self.digits[:, 1]
        step = lv[x1] - lv[x0]
        mean = lv[x0][None, :] + step[None, :] * g[:, None]
        y = self.win.y
        cut = (lv[1:] + lv[:-1]) / 2
        settled = np.abs(y - lv[np.searchsorted(cut, y)])
        # the noise of samples on a level: those within a quarter step
        near = settled[settled < np.diff(lv).min() / 4]
        noise = max((1.4826 * float(np.median(near))) ** 2, 1.0)
        slope = (step[None, :] / RAMP_TICKS) * ((g[:, None] > 0) & (g[:, None] < 1))
        var = noise + slope ** 2
        cells = np.stack([mean.ravel(), (0.5 / var).ravel(),
                          (0.5 * np.log(var)).ravel()], 1).astype(np.float32)
        return Model(cells, bins, self.pam)

    def _cells(self, s, ph, dec, lo):
        """Table cells of samples in symbols lo+1 .. under decisions dec[0..]
        for symbols lo .. ."""
        x1 = dec[s - lo]
        x0 = dec[s - lo - 1]
        return self.table.cells(ph, x0 * self.pam + x1)

    def _first_decisions(self, s, ph):
        """Symbols of the acquisition window, decided blind: on the blind
        table, then twice on a table fitted to its own last decisions."""
        lo, hi = int(s[0]), int(s[-1]) + 1
        y = self.win.y
        b = self._bins(ph)
        model = self._blind_model()
        for rnd in range(1 + BOOT_ROUNDS):
            dec = detect(s - lo, b, y, model, hi - lo, 0)
            if rnd == BOOT_ROUNDS:
                break
            inner = s >= lo + 1
            t = Table(self.table.bins, self.pam)
            cell = self._cells(s[inner], ph[inner], dec, lo)
            t.set_prior(cell, y[inner].astype(float), self.digits)
            t.add(cell, y[inner].astype(float))
            model = Model(t.model(), t.bins, self.pam)
        return lo, dec

    def _sync(self, lo, lev):
        """(first symbol of the regenerated PRBS, its levels from there).

        Every short run that obeys the recurrence is a candidate seed; each
        predicts SYNC_CHECK bits on, and the one that agrees best with the
        decisions wins if it agrees on at least SYNC_AGREE of them. A wrong
        seed agrees on half.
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
        """Train the table on the regenerated PRBS once its window is in,
        then decide everything held, as data; False while waiting."""
        s, ph = self._where(self.win.tau)
        if self.sync is None:
            lo, lev = self._first_decisions(s, ph)
            self.sync = self._sync(lo, lev)
        s0, truth = self.sync
        end = s0 + len(truth)
        if s[-1] < end + 1:
            return False                            # not enough yet
        at = (s >= s0 + 1) & (s < end)
        y = self.win.y
        cell = self._cells(s[at], ph[at], truth, s0)
        self.table.set_prior(cell, y[at].astype(float), self.digits)
        self.table.add(cell, y[at].astype(float))
        self.model = Model(self.table.model(), self.table.bins, self.pam)
        self.trained_from = end
        self.next_sym = s0 + 1
        self.last_dec = int(truth[0])
        r = self._run(s, ph, y)
        start, out = r
        syms = start + np.arange(len(out))
        sel = (syms >= s0) & (syms < end)
        ser = float(np.mean(out[sel] != truth[syms[sel] - s0]))
        self.report["train_ser"] = ser
        if ser > TRAIN_FAIL:
            raise LinkError(f"training window decided with symbol error rate "
                            f"{ser:.3f}: wrong sync or time base")
        return r

    # -- detection -----------------------------------------------------------

    def _run(self, s, ph, y):
        """Decide the symbols from next_sym up to the one the last sample
        is in, and keep that one's samples: it may have more to come."""
        last = int(s[-1])
        if last <= self.next_sym:
            return None
        lo = self.next_sym
        a, z = np.searchsorted(s, [lo, last])
        ss, pp, yy = s[a:z], ph[a:z], y[a:z]
        dec = detect(ss - lo, self._bins(pp), yy, self.model, last - lo,
                     self.last_dec)
        # learn from the decisions, and refresh a few of the detector's bins
        full = np.empty(len(dec) + 1, np.int64)
        full[0] = self.last_dec
        full[1:] = dec
        t = self.table
        t.learn(self._cells(ss, pp, full, lo - 1), yy.astype(np.float64),
                (1 - FORGET) ** (len(ss) / LEARN_SAMPLES))
        self.refresh_due += t.bins * len(ss) / LEARN_SAMPLES
        while self.refresh_due >= 1:
            b0 = self.refresh_at
            b1 = min(b0 + int(self.refresh_due), t.bins)
            self.model.update(b0, b1, t.model(cells=slice(b0 * t.ncomb, b1 * t.ncomb)))
            self.refresh_due -= b1 - b0
            self.refresh_at = b1 % t.bins
        if self.eye_n < EYE_POINTS and lo >= self.trained_from:
            # the eye as the receiver sees it: every real sample at its
            # place in a two-symbol window, on the recovered clock
            room = min(EYE_POINTS - self.eye_n, len(ss))
            e = slice(self.eye_n, self.eye_n + room)
            self.eye_t_buf[e] = ((ss[:room] % 2) + pp[:room]) * self.rc_dac - EDGE_LEAD
            self.eye_y_buf[e] = yy[:room]
            self.eye_n += room
        self.next_sym = last
        self.last_dec = int(dec[-1])
        # keep what the next block still needs: the symbol still open
        self.win.drop(z)
        return lo, dec

    # -- the stream ------------------------------------------------------------

    k = property(lambda self: self.win.k)
    y = property(lambda self: self.win.y)
    tau = property(lambda self: self.win.tau)

    @property
    def held(self):
        """Samples received and not yet part of a decision."""
        return self.stage_buf.n + self.win.n

    def feed(self, y, k):
        """Samples `y` at global sample numbers `k` (a gap is lost samples).

        Any number of samples at a time. Every symbol whose samples are
        all in is decided before this returns; the loop steps on every
        BLOCK samples whatever the reads were. Returns (first symbol
        number, decided levels) or None.
        """
        k = np.asarray(k, np.int64)
        y = np.asarray(y, np.float32)
        if self.stage == "acquire":
            st = self.stage_buf
            st.append(k, y)
            if st.n < ACQ_SAMPLES:
                return None
            self.win.append(st.k[:ACQ_SAMPLES], st.y[:ACQ_SAMPLES])
            k, y = st.k[ACQ_SAMPLES:].copy(), st.y[ACQ_SAMPLES:].copy()
            st.drop(st.n)
            self._acquire()
            self.stage = "train"
        if len(k):
            self.win.append(k, y, self._loop(k, y))
        if self.stage == "train":
            r = self._train()
            if r is False:
                return None
            self.stage = "run"
            return r
        s, ph = self._where(self.win.tau)
        return self._run(s, ph, self.win.y)

    def _loop(self, k, y):
        """The time base of new samples, predicted; the loop steps at every
        BLOCK samples on the line read over that block."""
        tau = self._predict(k)
        d = np.take(self.dist if self.model is None else self.model.dist,
                    y.astype(np.intp))
        i = ((tau % self.rc_dac) * PHASOR_STEPS).astype(np.intp)
        np.minimum(i, len(self.ph_re) - 1, out=i)
        at = 0
        while at < len(k):
            m = min(len(k) - at, BLOCK - self.loop_n)
            seg = slice(at, at + m)
            self.loop_z += complex(np.dot(d[seg], np.take(self.ph_re, i[seg])),
                                   np.dot(d[seg], np.take(self.ph_im, i[seg])))
            if self.loop_n == 0:
                self.loop_k0 = int(k[at])
            self.loop_n += m
            at += m
            if self.loop_n == BLOCK:
                end = at - 1
                th = float(np.angle(self.loop_z) * self.rc_dac / (2 * np.pi))
                err = wrap(th - self.theta, self.rc_dac)
                self.rate -= LOOP_KI * err / max(int(k[end]) - self.loop_k0, 1)
                # what follows this block runs on the corrected base
                self.anchor = (int(k[end]), float(tau[end]) - LOOP_KP * err)
                tau[at:] = self._predict(k[at:])
                i[at:] = ((tau[at:] % self.rc_dac) * PHASOR_STEPS).astype(np.intp)
                np.minimum(i, len(self.ph_re) - 1, out=i)
                self.log.append((self.loop_k0, float(err), float(self.rate)))
                self.loop_z, self.loop_n = 0j, 0
        if self.loop_n:                             # the base runs on from here
            self.anchor = (int(k[-1]), float(tau[-1]))
        return tau

    def finish(self):
        """Every complete symbol is decided as it arrives, so nothing is
        left: the symbol the stream ended inside has its samples cut
        short and is not decided."""
        return None
