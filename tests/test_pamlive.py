"""The PRBS, its checker and the live PAM4 receiver, against streams
built here: a source with its own drifting clock and a known sequence."""
import functools
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("host", "tools"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import pam_link  # noqa: E402
import pamlive  # noqa: E402
import prbs  # noqa: E402


@pytest.mark.parametrize("n", [7, 13, 15])
def test_the_fast_generator_is_the_shift_register(n):
    taps = prbs.TAPS[n]
    b = [1] * n
    for k in range(n, 3 << n):
        v = 0
        for t in taps:
            v ^= b[k - t]
        b.append(v)
    fast = prbs.bits(n, 3 << n)
    assert np.array_equal(fast, np.array(b, np.uint8))
    p = (1 << n) - 1
    assert np.array_equal(fast[:p], fast[p:2 * p])
    assert fast[:p].sum() == 1 << (n - 1)          # 2^(n-1) ones a period


def test_pam4_symbols_are_gray_pairs_of_the_bits():
    lev = prbs.pam4(7)
    assert len(lev) == 127
    b = prbs.bits(7, 254)
    assert np.array_equal(prbs.to_bits(lev), b)


def test_the_checker_counts_injected_errors_from_any_start():
    b = prbs.bits(15, 600_000)[4321:].copy()
    b[::997] ^= 1
    c = prbs.Checker(15)
    c.feed(b[:12345])
    c.feed(b[12345:])
    c.flush()
    assert c.losses == 0
    assert c.checked > 590_000
    assert c.errors / c.checked == pytest.approx(1 / 997, rel=0.03)


def test_the_checker_resynchronises_after_a_slip():
    """A slip costs the window it lands in: counted if under LOSS_SHARE of
    it is wrong, dropped as a lost lock otherwise, never more."""
    b = prbs.bits(15, 400_000)
    slipped = np.concatenate([b[:200_000], b[200_011:]])   # 11 bits lost
    c = prbs.Checker(15)
    c.feed(slipped)
    c.flush()
    assert c.losses == 1
    assert c.errors <= prbs.Checker.LOSS_SHARE * prbs.Checker.LOSS_WINDOW
    assert c.checked > 380_000


def _run(rc_dac, blocks=24, n=15, rx_n=None, ppm=-3.6, pam=4, slew=None,
         keep=None):
    """A synthetic stream of `blocks` loop blocks (2^16 samples each),
    decoded in reads smaller than a block; `keep` collects the decisions."""
    rc_adc = pam_link.pick_rc_adc(rc_dac)
    span = blocks * pamlive.TRACK_SAMPLES * rc_adc / pam_link.TC_HZ
    y = pam_link.synthetic(rc_dac, rc_adc, span, n, ppm=ppm, pam=pam, slew=slew)
    sess = pam_link.Session(rc_dac, rc_adc, rx_n or n, pam)
    step = 2032 * 8                        # reads smaller than a loop block
    for i in range(0, len(y), step):
        r = sess.feed(y[i:i + step], np.arange(i, min(i + step, len(y))))
        if keep is not None and r is not None:
            keep.append(r)
    sess.finish()
    return sess


@functools.lru_cache(maxsize=None)
def _shared(rc_dac, blocks=24, pam=4, slew=None, jit=True, trellis=False):
    """One run, decoded once and shared by the tests that read it:
    (session, every decision in order). `jit` chooses the compiled search
    or the numpy one; `trellis` forces the full trellis on every batch."""
    keep = []
    saved = pamlive.USE_JIT, pamlive.MAX_RUN
    try:
        pamlive.USE_JIT = jit
        if trellis:
            pamlive.MAX_RUN = -1
        s = _run(rc_dac, blocks=blocks, pam=pam, slew=slew, keep=keep)
    finally:
        pamlive.USE_JIT, pamlive.MAX_RUN = saved
    return s, np.concatenate([r[1] for r in keep])


def test_the_receiver_decodes_a_drifting_clock_it_was_not_told():
    """1 Msym/s on a 1.02 Msps receiver: about one sample a symbol. The
    source runs 3.6 ppm slow and bows 40 ticks over the run; the receiver
    knows neither, nor the levels, the delay or where the PRBS starts."""
    s, _ = _shared(45)
    assert s.rx.stage == "run"
    assert s.chk.losses == 0
    assert s.chk.checked > 2_000_000
    assert s.chk.errors == 0
    # the source tick a receiver sample spans: 3.6 ppm, plus the bow's
    # slope at the end of the run, -160 ticks over the run
    n = 24 * pamlive.TRACK_SAMPLES
    truth = 3.6 - 160 / (n * 44.0) * 1e6
    assert s.status()["clock_ppm"] == pytest.approx(truth, abs=0.4)


def test_the_receiver_decodes_with_fewer_samples_than_symbols():
    """1.25 Msym/s on a 0.98 Msps receiver: a fifth of the symbols have
    no sample, and the blind bootstrap must still find the PRBS."""
    s = _run(36, blocks=16)
    assert s.chk.losses == 0
    assert s.chk.checked > 1_600_000
    assert s.chk.ber < 1e-4


def test_the_wrong_prbs_is_never_trained_on():
    """Told PRBS-13 while the source plays PRBS-15, the receiver must
    refuse to train rather than learn a table from the wrong truth."""
    with pytest.raises(pamlive.LinkError):
        _run(90, blocks=16, n=15, rx_n=13)


def test_the_receiver_keeps_up_with_its_own_cost():
    """The per-sample cost stays well inside a 1.02 Msps budget once the
    one-time bootstrap is behind it (a slow CI host gets 3x headroom)."""
    s, _ = _shared(45)
    assert s.status()["us_per_sample"] < 3 * 44 / 45


def test_a_seed_that_does_not_predict_is_refused():
    """A short stretch that obeys the recurrence by accident - here 40
    symbols of real PRBS-15 among random ones - is a candidate seed, and
    must be refused when what it predicts disagrees with what follows."""
    rng = np.random.default_rng(9)
    lev = rng.integers(0, 4, 100_000)
    lev[50_000:50_040] = prbs.pam4(15)[:40]
    rx = pamlive.Receiver(90, 44, 15)
    with pytest.raises(pamlive.LinkError, match="agrees on 0.5"):
        rx._sync(0, lev)


def test_the_bootstrap_refits_lift_the_first_decisions():
    """At 1.36 Msym/s on 0.98 Msps, 28% of symbols have no sample. The
    blind table refitted to its own decisions predicts the PRBS from its
    seed on 0.89 of the bits; the blind ramp alone, unrefitted, on 0.79.
    On the board the unrefitted kind of start found no seed at all above
    1.1 Msym/s."""
    s = _run(33, blocks=12)
    assert s.rx.report["sync"]["agree"] >= 0.85


def test_pam8_symbols_are_gray_triples_of_the_bits():
    lev = prbs.symbols(15, 8)
    assert len(lev) == (1 << 15) - 1
    assert np.array_equal(prbs.to_bits(lev, 8), prbs.bits(15, 3 * len(lev)))
    assert np.array_equal(prbs.from_bits(prbs.to_bits(lev, 8), 8), lev)
    w, _ = prbs.gray(8)
    assert all(bin(w[i] ^ w[i + 1]).count("1") == 1 for i in range(7))


def test_the_receiver_decodes_pam8_on_a_drifting_clock():
    """750 ksym/s PAM8 on a 0.98 Msps receiver, the same blind clock and
    training as PAM4, eight levels learned from the stream."""
    s = _run(60, blocks=16, pam=8)
    assert s.chk.losses == 0
    assert s.chk.checked > 1_500_000
    assert s.chk.ber < 1e-5                # 1 bit in 1.8 M on this stream


def test_the_anchored_search_is_the_full_trellis_or_better():
    """Fixing the symbols a sample decides by itself and searching only
    between them gives the full Viterbi's decisions on a stream where
    many symbols have only edge samples - except where the trellis, run in
    blocks each started with nothing known, is itself wrong. On this
    stream they differ in 1 symbol of 446 k, and the anchored one is
    right there; so: agreement, and no more errors."""
    sa, da = _shared(45, blocks=8, pam=8, slew=240)
    sb, db = _shared(45, blocks=8, pam=8, slew=240, jit=False, trellis=True)
    assert len(da) > 250_000
    assert np.mean(da == db) > 0.9999
    assert sa.chk.errors <= sb.chk.errors


def test_pam64_decodes_with_candidate_levels_only():
    """PAM64: a full row is 4096 combinations a sample, so a symbol whose
    samples all lie in edges is searched over CANDIDATES levels centred by
    inverting the table, never all 64. It must decode as cleanly as the
    exact search at 16 levels does, here at 703 ksym/s."""
    s = _run(64, blocks=16, pam=64, slew=240)
    assert s.chk.losses == 0
    assert s.chk.checked > 2_500_000
    assert s.chk.ber < 1e-5


def test_candidates_are_centred_by_the_table_not_the_slicer():
    """At 804 ksym/s about one symbol in ten has only edge samples. With
    their candidates centred on a slice of their last sample - between
    the old level and the new - PAM16 decoded 8.5% of its training window
    wrongly; centred by the table it matches the full search."""
    s = _run(56, pam=16, slew=240)
    assert s.rx.report["train_ser"] < 1e-3
    assert s.chk.ber < 1e-4


@pytest.mark.parametrize("pam, rc", [(8, 45), (64, 45)])
def test_the_compiled_search_decides_as_the_numpy_one(pam, rc):
    """host/pamlive_jit.py is the numpy search compiled: float32, costs in
    sample order, the first minimum on a tie. On a stream where many
    symbols have only edge samples it must decide every symbol as the
    numpy search does; numpy is the oracle."""
    if pamlive._jit is None:
        pytest.fail("numba is required (requirements-dsp.txt)")
    _, da = _shared(rc, blocks=8, pam=pam, slew=240, jit=False)
    _, db = _shared(rc, blocks=8, pam=pam, slew=240)
    assert len(da) > 250_000
    assert np.array_equal(da, db)


def test_the_compiled_search_lets_the_reader_run():
    """The live receiver drains the port on its own thread. A compiled
    function holds the interpreter lock for its whole run unless built
    with nogil, and without it the receiving board overran its ADC ring
    once a batch on linux-x1 (54-59 overrun frames in 15 s)."""
    if pamlive._jit is None:
        pytest.fail("numba is required (requirements-dsp.txt)")
    assert pamlive._jit.search.targetoptions.get("nogil") is True
