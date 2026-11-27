"""PRBS bit sequences, their PAM form, and a checker that locks to one.

A PRBS-n is the output of an n-bit linear feedback shift register: every
n-bit word but zero once per period of 2^n - 1 bits. The recurrence is
b[k] = XOR of b[k - t] over the taps t of its polynomial.

PAM-N takes the bits log2(N) at a time, first bit the most significant,
and Gray-maps the word to a level (for PAM4 00, 01, 11, 10 for levels 0
to 3, as IEEE 802.3's PRBS13Q does). A one-level slip then costs one
bit. When log2(N) and the bit period are coprime the symbol period is
2^n - 1 symbols (log2(N) bit periods): PRBS-15 serves PAM4 and PAM8.

`Checker` is a bit-error-rate tester: it is told the polynomial and
nothing else. It seeds its own register from n received bits that agree
with the recurrence, then counts every received bit that differs from
the register's, and resynchronises when the rate says it has lost the
pattern (a symbol slip, or garbage).

Generation is numpy: the sequence also satisfies the recurrence of its
polynomial squared j times, p(x)^(2^j) = p(x^(2^j)) over GF(2), so
b[k] = XOR of b[k - t 2^j], and a block of (smallest tap) 2^j bits comes
from one vectorised XOR. The block doubles as the sequence grows.
"""
import numpy as np

#: Feedback taps, the exponents of the polynomial but the constant term.
TAPS = {7: (7, 6), 9: (9, 5), 11: (11, 9), 13: (13, 12, 2, 1),
        15: (15, 14), 20: (20, 3), 23: (23, 18), 31: (31, 28)}


def extend(bits, taps, total):
    """`bits` (at least max(taps) of them) carried on to `total` bits."""
    out = np.empty(total, np.uint8)
    have = len(bits)
    out[:have] = bits
    big, small = max(taps), min(taps)
    while have < total:
        j = 0
        while big << (j + 1) <= have:
            j += 1
        if big << j > have:
            raise ValueError(f"need {big} bits to start, have {have}")
        blk = min(small << j, total - have)
        acc = np.zeros(blk, np.uint8)
        for t in taps:
            a = have - (t << j)
            acc ^= out[a:a + blk]
        out[have:have + blk] = acc
        have += blk
    return out


def bits(n, count=None, seed=None):
    """`count` bits of PRBS-n (one period by default), from an all-ones
    register unless `seed` gives its first n bits."""
    taps = TAPS[n]
    period = (1 << n) - 1
    s = np.ones(n, np.uint8) if seed is None else np.asarray(seed, np.uint8)
    return extend(s, taps, period if count is None else count)


def bits_per_symbol(pam):
    k = int(pam).bit_length() - 1
    if pam < 2 or 1 << k != pam:
        raise ValueError(f"PAM{pam}: the levels must be a power of two")
    return k


def gray(pam):
    """(bit word of each level, level of each bit word): level i is the
    word i ^ (i >> 1), so neighbouring levels differ in one bit."""
    v = np.arange(pam)
    word = v ^ (v >> 1)
    level = np.empty(pam, np.int64)
    level[word] = v
    return word, level


def symbols(n, pam):
    """One period of PRBS-n as PAM levels, 0 to pam - 1: the bits taken
    log2(pam) at a time, the first the most significant, Gray-mapped.
    2^n - 1 symbols, which needs the bit period and log2(pam) coprime."""
    k = bits_per_symbol(pam)
    period = (1 << n) - 1
    if np.gcd(k, period) != 1:
        raise ValueError(f"PRBS-{n} has a period that {k} bits a symbol divide")
    b = bits(n, k * period).reshape(period, k).astype(np.int64)
    words = b @ (1 << np.arange(k - 1, -1, -1))
    return gray(pam)[1][words]


def pam4(n):
    """One period of PRBS-nQ: 2^n - 1 levels, 0 to 3."""
    return symbols(n, 4)


def to_bits(levels, pam=4):
    """The Gray bits of PAM levels, the first the most significant, flattened."""
    k = bits_per_symbol(pam)
    w = gray(pam)[0][np.asarray(levels)]
    return ((w[:, None] >> np.arange(k - 1, -1, -1)) & 1).astype(np.uint8).ravel()


def from_bits(b, pam=4):
    """PAM levels of Gray bits, log2(pam) to a symbol."""
    k = bits_per_symbol(pam)
    b = np.asarray(b, np.int64)[:len(b) // k * k].reshape(-1, k)
    return gray(pam)[1][b @ (1 << np.arange(k - 1, -1, -1))]


def recurrence_misses(b, taps):
    """b[k] ^ (XOR of b[k - t]) for k >= max(taps): zero on a clean PRBS."""
    b = np.asarray(b, np.uint8)
    big = max(taps)
    e = b[big:].copy()
    for t in taps:
        e ^= b[big - t:len(b) - t]
    return e


class Checker:
    """Counts bit errors in a received PRBS-n, synchronising itself.

    `feed(bits)` takes received bits in order. Until locked, it looks for
    SYNC_BITS consecutive bits obeying the recurrence and seeds its
    register from the last n of them. Locked, a bit counts as checked and
    as an error when it differs from the register. When a window of
    LOSS_WINDOW bits holds more than LOSS_SHARE errors the lock is called
    lost: those bits are not counted, `losses` goes up, and it hunts
    again.
    """

    SYNC_BITS = 64
    LOSS_WINDOW = 4096
    LOSS_SHARE = 0.2

    def __init__(self, n):
        self.n = n
        self.taps = TAPS[n]
        self.locked = False
        self.state = None          # the register: the last n expected bits
        self.tail = np.zeros(0, np.uint8)   # unlocked: bits kept for sync
        self.checked = 0
        self.errors = 0
        self.losses = 0
        self.pending = np.zeros(0, np.uint8)  # locked: a window in progress

    def feed(self, b):
        b = np.asarray(b, np.uint8)
        while len(b):
            if not self.locked:
                b = self._hunt(b)
            else:
                b = self._check(b)

    def _hunt(self, b):
        buf = np.concatenate([self.tail, b])
        big = max(self.taps)
        if len(buf) < big + self.SYNC_BITS:
            self.tail = buf
            return b[:0]
        e = recurrence_misses(buf, self.taps)
        # first run of SYNC_BITS zero misses
        bad = np.flatnonzero(e)
        edges = np.concatenate([[-1], bad, [len(e)]])
        runs = np.diff(edges) - 1
        ok = np.flatnonzero(runs >= self.SYNC_BITS)
        if not len(ok):
            self.tail = buf[-(big + self.SYNC_BITS):]
            return b[:0]
        start = edges[ok[0]] + 1                 # index into e
        end = start + self.SYNC_BITS              # e[end-1] is clean
        last = big + end                          # buf[:last] trusted
        self.state = buf[last - self.n:last].copy()
        self.locked = True
        self.tail = np.zeros(0, np.uint8)
        return buf[last:]

    def _check(self, b):
        room = self.LOSS_WINDOW - len(self.pending)
        take, rest = b[:room], b[room:]
        ref = extend(self.state, self.taps, self.n + len(take))[self.n:]
        self.state = np.concatenate([self.state, ref])[-self.n:]
        self.pending = np.concatenate([self.pending, take ^ ref])
        if len(self.pending) >= self.LOSS_WINDOW:
            self._close_window()
        return rest

    def _close_window(self):
        w = self.pending
        self.pending = np.zeros(0, np.uint8)
        if w.mean() > self.LOSS_SHARE:
            self.locked = False
            self.losses += 1
            return
        self.checked += len(w)
        self.errors += int(w.sum())

    def flush(self):
        """Count a part window at the end, if it is not a loss."""
        if self.locked and len(self.pending):
            self._close_window()

    @property
    def ber(self):
        return self.errors / self.checked if self.checked else None
