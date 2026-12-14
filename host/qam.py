"""A single-carrier modem on a digital IF: PSK and QAM through a DAC and
an ADC on two clocks.

The transmitter is one looped period of real samples. Time is counted in
transmitter DAC samples throughout. One board's carrier and symbol clock
come from one crystal, so the receiver has one clock error to find, not
two: a decision-directed loop reads the carrier phase and moves the time
base, which corrects the carrier and the symbol timing together.

The receiver knows the sequence only for its first `TRAIN` symbols. After
that the loop and the equalizer run on its own decisions, and the known
sequence is used to count errors and for nothing else.
"""
import numpy as np

TRAIN = 8192            # symbols of known data at the start
BLOCK = 256             # symbols a loop update
SPAN = 16               # matched filter half width, symbols
EQ_HALF = 10            # equalizer half width, half symbols
KP, KI = 0.3, 0.02      # loop gains a block
FORGET = 0.9            # equalizer memory kept a block
ORDERS = (2, 4, 8, 16, 64, 256, 1024, 4096)


def constellation(m):
    """Points of unit mean power, indexed by their Gray-coded bits."""
    k = int(np.log2(m))
    if m == 2:
        return np.array([1, -1], complex)
    if m == 8:
        g = np.arange(8) ^ (np.arange(8) >> 1)
        p = np.empty(8, complex)
        p[g] = np.exp(2j * np.pi * np.arange(8) / 8)
        return p
    side = 1 << (k // 2)
    if side * side != m:
        raise ValueError(f"{m}-QAM is not square")
    g = np.arange(side) ^ (np.arange(side) >> 1)
    lv = np.empty(side)
    lv[g] = 2.0 * np.arange(side) - (side - 1)
    i = np.arange(m)
    p = lv[i >> (k // 2)] + 1j * lv[i & (side - 1)]
    return p / np.sqrt(np.mean(np.abs(p) ** 2))


def decide(z, m):
    """Index of the nearest point to each `z`."""
    if m == 2:
        return (z.real < 0).astype(np.int64)
    if m == 8:
        s = np.rint(np.angle(z) / (2 * np.pi / 8)).astype(np.int64) % 8
        return s ^ (s >> 1)
    side = int(np.sqrt(m))
    half = int(np.log2(side))
    scale = np.sqrt(2 * (side * side - 1) / 3)

    def axis(v):
        s = np.clip(np.rint((v * scale + side - 1) / 2), 0, side - 1).astype(np.int64)
        return s ^ (s >> 1)
    return (axis(z.real) << half) | axis(z.imag)


def sequence(m, nsym, seed=1):
    return np.random.default_rng(seed).integers(0, m, nsym)


def rrc(t, alpha):
    """Root raised cosine at `t` symbols, unit energy a symbol."""
    t = np.asarray(t, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        h = ((np.sin(np.pi * t * (1 - alpha))
              + 4 * alpha * t * np.cos(np.pi * t * (1 + alpha)))
             / (np.pi * t * (1 - (4 * alpha * t) ** 2)))
    h = np.where(np.abs(t) < 1e-9, 1 + alpha * (4 / np.pi - 1), h)
    edge = np.abs(np.abs(4 * alpha * t) - 1) < 1e-9
    return np.where(edge, alpha / np.sqrt(2) * (
        (1 + 2 / np.pi) * np.sin(np.pi / (4 * alpha))
        + (1 - 2 / np.pi) * np.cos(np.pi / (4 * alpha))), h)


class Plan:
    """What both ends agree on. `cycles` is carrier cycles a symbol."""

    def __init__(self, m, rc_dac, sps=10, cycles=0.625, alpha=0.15, nsym=8192):
        self.m, self.rc_dac, self.sps = m, rc_dac, sps
        self.alpha, self.nsym, self.cycles = alpha, nsym, cycles
        if abs(cycles * nsym - round(cycles * nsym)) > 1e-9:
            raise ValueError("the period must hold whole carrier cycles")
        self.seq = sequence(m, nsym)
        self.points = constellation(m)
        self.bits = int(np.log2(m))

    def wave(self, swing_codes):
        """One period as DAC codes about mid-scale, peak to peak `swing_codes`."""
        n = self.nsym * self.sps
        up = np.zeros(n, complex)
        up[::self.sps] = self.points[self.seq]
        t = (np.arange(n) + n // 2) % n - n // 2
        h = np.where(np.abs(t) <= 4 * SPAN * self.sps, rrc(t / self.sps, self.alpha), 0)
        s = np.fft.ifft(np.fft.fft(up) * np.fft.fft(h))
        x = (s * np.exp(2j * np.pi * self.cycles / self.sps * np.arange(n))).real
        x = x / np.abs(x).max()
        return np.rint(2048 + x * swing_codes / 2).astype(np.uint16), float(
            20 * np.log10(1 / np.sqrt(np.mean(x ** 2))))


class _Filter:
    """The matched filter at any instant, two outputs a symbol."""

    def __init__(self, plan):
        g = np.linspace(-SPAN - 1, SPAN + 1, (2 * SPAN + 2) * 1024 + 1)
        self.g0, self.dg = g[0], g[1] - g[0]
        self.h = np.where(np.abs(g) <= SPAN, rrc(g, plan.alpha), 0)
        self.p = plan

    def __call__(self, y, t0, r, half_first, count):
        """Outputs at half symbols `half_first`.., sample n being at t0 + r n."""
        p = self.p
        at = (half_first + np.arange(count)) * p.sps / 2
        reach = int(np.ceil(SPAN * p.sps / r)) + 1
        mid = np.rint((at - t0) / r).astype(np.int64)
        lo, hi = mid[0] - reach, mid[-1] + reach + 1
        if lo < 0 or hi > len(y):
            return None
        tn = t0 + r * np.arange(lo, hi)
        bb = y[lo:hi] * np.exp(-2j * np.pi * p.cycles / p.sps * tn)
        idx = mid[:, None] + np.arange(-reach, reach + 1)[None, :]
        u = ((t0 + r * idx - at[:, None]) / p.sps - self.g0) / self.dg
        j = np.clip(u.astype(np.int64), 0, len(self.h) - 2)
        f = u - j
        w = self.h[j] * (1 - f) + self.h[j + 1] * f
        return np.einsum("ij,ij->i", w, bb[idx - lo]) * r / p.sps


def _rows(z, n):
    """Equalizer input rows for `n` symbols from outputs starting EQ_HALF early."""
    i = np.arange(n)[:, None] * 2 + np.arange(2 * EQ_HALF + 1)[None, :]
    return z[i]


class LinkError(RuntimeError):
    pass


class _Equalizer:
    """Least squares onto the symbols, forgetting FORGET a block."""

    def __init__(self, n):
        self.cov = np.zeros((n, n), complex)
        self.xc = np.zeros(n, complex)
        self.w = None

    def fit(self, x, d):
        self.cov = FORGET * self.cov + x.conj().T @ x
        self.xc = FORGET * self.xc + x.conj().T @ d
        n = len(self.xc)
        load = 1e-7 if self.w is not None else 1e-3
        self.w = np.linalg.solve(
            self.cov + load * np.trace(self.cov).real / n * np.eye(n), self.xc)


def _step_edge(y, t, wave, sps):
    """Where a DAC step begins against the time base, in steps: the offset at
    which the settled samples best match the known wave. The base was set to
    the nearest half symbol, so the search covers a quarter symbol each way."""
    best = []
    tries = np.arange(-sps / 4 - 1, sps / 4 + 1, 1 / 64)
    for o in tries:
        s = np.floor(t - o)
        f = t - o - s
        ok = (f > 0.3) & (f < 0.95)
        ref = wave[s[ok].astype(np.int64) % len(wave)].astype(float)
        a = np.column_stack([ref, np.ones(len(ref))])
        e = y[ok] - a @ np.linalg.lstsq(a, y[ok], rcond=None)[0]
        best.append(np.mean(e ** 2))
    best = np.array(best)
    return float(tries[best < best.min() * 2 + 1].mean())


class _Steps:
    """One settled ADC sample for each DAC step, matched-filtered on the
    DAC's own grid.

    An ADC with no filter in front of it folds the staircase's images onto
    the band, and the clock slip turns them. A sample from a step's settled
    part is the DAC's code and has no image in it. The carrier loop's time
    base says which sample that is, so this needs at least 1.25 samples a
    step, as the PAM receiver does.
    """
    GUARD = 0.04        # steps kept clear of the next edge

    def __init__(self, plan, edge):
        self.p, self.edge = plan, edge
        self.reach = SPAN * plan.sps
        self.h = rrc(np.arange(-self.reach, self.reach + 1) / plan.sps,
                     plan.alpha) / plan.sps
        self.skip = plan.sps // 2 if plan.sps % 2 == 0 else 1
        self.half = EQ_HALF * self.skip

    def rows(self, y, t0, r, at, count):
        """Equalizer rows for `count` symbols, the first at DAC sample `at`."""
        p, pad = self.p, self.half + self.reach
        s = np.arange(at - pad, at + (count - 1) * p.sps + pad + 1)
        n = np.floor((s + self.edge + 1 - self.GUARD - t0) / r).astype(np.int64)
        if n[0] < 0 or n[-1] >= len(y):
            return None
        x = y[n] * np.exp(-2j * np.pi * p.cycles / p.sps * s)
        z = np.convolve(x, self.h, "valid")
        i = (np.arange(count)[:, None] * p.sps
             + np.arange(0, 2 * self.half + 1, self.skip)[None, :])
        return z[i]


def receive(y, rc_adc, plan, ppm0=0.0, hold_ppm=None, keep=20000, steps=None):
    """Decode a capture. `ppm0` is the loop's starting clock error; with
    `hold_ppm` the loop stops after training and the clock runs on that
    figure alone. `steps` picks the settled samples (`_Steps`); the default
    does wherever the ADC is fast enough."""
    p, m = plan, plan.m
    y = np.asarray(y, float)
    y = y - y.mean()
    nominal = rc_adc / p.rc_dac
    if steps is None:
        steps = nominal <= 0.8
    filt = _Filter(p)
    r, t0 = nominal * (1 + ppm0 * 1e-6), 0.0
    first = 2 * (2 * SPAN + EQ_HALF + 2)
    # which symbol of the period the capture starts on: one period against
    # the known one, at both half-symbol phases
    z = filt(y, t0, r, first, 2 * p.nsym)
    if z is None:
        raise LinkError("capture shorter than one period")
    ref = np.conj(np.fft.fft(p.points[p.seq]))
    c = [np.abs(np.fft.ifft(np.fft.fft(z[k::2]) * ref)) for k in (0, 1)]
    k = int(c[1].max() > c[0].max())
    lag = int(np.argmax(c[k]))
    share = float(c[k][lag] / np.sqrt(np.sum(np.abs(z[k::2]) ** 2) * p.nsym))
    if share < 0.5:
        raise LinkError(f"the sequence was not found (correlation {share:.2f})")
    # put the time base on the period's own zero: sample 0 of the wave is
    # symbol 0's centre, and the carrier is at phase 0 there
    t0 += ((-lag) % p.nsym) * p.sps - (first + k) * p.sps / 2
    begin = int(np.ceil((t0 + (2 * SPAN + EQ_HALF + 2) * p.sps) / p.sps))

    slow, fast = _Equalizer(2 * EQ_HALF + 1), _Equalizer(2 * EQ_HALF + 1)
    pick = None
    errs, evm, phase, rate, pts = [], [], [], [], []
    train_blocks = TRAIN // BLOCK
    nblk = 0
    while True:
        s0 = begin + nblk * BLOCK
        z = filt(y, t0, r, 2 * s0 - EQ_HALF, 2 * BLOCK + 2 * EQ_HALF)
        if z is None:
            break
        x = _rows(z, BLOCK)
        truth = p.seq[(s0 + np.arange(BLOCK)) % p.nsym]
        training = nblk < train_blocks
        if steps and pick is None and nblk == train_blocks // 2:
            lo = int((s0 * p.sps - t0) / r)
            n = np.arange(lo, lo + int(BLOCK * p.sps / r))
            pick = _Steps(p, _step_edge(y[n], t0 + r * n, p.wave(2000)[0], p.sps))
        xf = pick.rows(y, t0, r, s0 * p.sps, BLOCK) if pick else None
        if pick and xf is None:
            break
        if slow.w is None:
            slow.fit(x, p.points[truth])
        out = x @ slow.w
        best = xf @ fast.w if pick and fast.w is not None else out
        got = decide(best, m)
        d = p.points[truth if training else got]
        ph = float(np.angle(np.sum(out * np.conj(d))))
        if not training:
            errs.append(int(np.bitwise_count((got ^ truth).astype(np.uint64)).sum()))
            evm.append(float(np.mean(np.abs(best - p.points[truth]) ** 2)))
            if len(pts) * BLOCK < keep:
                pts.append(best.astype(np.complex64))
        phase.append(ph)
        if hold_ppm is None or training:
            # fitted to the turned symbols, so the turn stays the loop's to take out
            slow.fit(x, d * np.exp(1j * ph))
            if pick:
                fast.fit(xf, d)
        late = ph / (2 * np.pi * p.cycles / p.sps)          # DAC samples
        here = (s0 + BLOCK) * p.sps                         # where the base turns
        n_here = (here - t0) / r
        if hold_ppm is not None and not training:
            r, step = nominal * (1 + hold_ppm * 1e-6), 0.0
        else:
            r, step = r * (1 + KI * late / (BLOCK * p.sps)), KP * late
        t0 = here + step - r * n_here
        rate.append((r / nominal - 1) * 1e6)
        nblk += 1
    if not errs:
        raise LinkError("nothing left after training")
    bits = len(errs) * BLOCK * p.bits
    return {"bits": bits, "errors": int(sum(errs)), "ber": sum(errs) / bits,
            "evm_db": float(10 * np.log10(np.mean(evm))),
            "correlation": share, "steps": bool(steps),
            "step_edge": pick.edge if pick else None,
            "ppm_end": float(np.mean(rate[-max(1, len(rate) // 4):])),
            "block_errors": np.array(errs), "block_evm": np.array(evm),
            "phase": np.array(phase), "ppm": np.array(rate),
            "points": np.concatenate(pts)}


def simulate(wave, rc_dac, rc_adc, seconds, ppm=-3.1, noise=1.5, slew=160.0,
             start=1234.5, seed=1):
    """`wave` looped from a second board as this one's ADC reads it: held
    DAC samples joined by a ramp of `slew` codes a 22 ns tick, noise in codes."""
    n = int(seconds * 45e6 / rc_adc)
    t = start + np.arange(n) * (rc_adc / rc_dac) * (1 + ppm * 1e-6)
    s = np.floor(t).astype(np.int64)
    f = (t - s) * rc_dac
    v = 683 + wave.astype(float) * 2 / 3        # 0.55 to 2.75 V, read on 3.3 V
    cur, prev = v[s % len(v)], v[(s - 1) % len(v)]
    gap = cur - prev
    v = prev + np.sign(gap) * np.minimum(np.abs(gap), f * slew)
    v = v + np.random.default_rng(seed).normal(0, noise, n)
    return np.clip(np.rint(v), 0, 4095).astype(np.uint16)
