"""The PRBS, its checker and the live PAM receiver, against streams
built here: a source with its own drifting clock and a known sequence."""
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


def test_pam8_symbols_are_gray_triples_of_the_bits():
    lev = prbs.symbols(15, 8)
    assert len(lev) == (1 << 15) - 1
    assert np.array_equal(prbs.to_bits(lev, 8), prbs.bits(15, 3 * len(lev)))
    assert np.array_equal(prbs.from_bits(prbs.to_bits(lev, 8), 8), lev)
    w, _ = prbs.gray(8)
    assert all(bin(w[i] ^ w[i + 1]).count("1") == 1 for i in range(7))


def _run(rc_dac, samples=1_500_000, n=15, rx_n=None, ppm=-3.6, pam=4, slew=None,
         gain=0.0, hole=None, watch=None):
    """A synthetic stream of `samples` receiver samples, decoded in reads
    of eight frames, the way they arrive from the board. `gain` drifts
    the swing by that share over the run; `hole` (start, length) drops
    samples as lost frames do; `watch(sess)` is called after every read."""
    rc_adc = pam_link.pick_rc_adc(rc_dac)
    y = pam_link.synthetic(rc_dac, rc_adc, samples * rc_adc / pam_link.TC_HZ, n,
                           ppm=ppm, pam=pam, slew=slew)
    k = np.arange(len(y))
    if gain:
        mid = 2048.0
        u = k / len(y)
        y = np.clip(np.rint(mid + (y - mid) * (1 + gain * u)), 0, 4095).astype(np.uint16)
    if hole:
        keep = (k < hole[0]) | (k >= hole[0] + hole[1])
        y, k = y[keep], k[keep]
    sess = pam_link.Session(rc_dac, rc_adc, rx_n or n, pam)
    step = 2032 * 8
    for i in range(0, len(y), step):
        sess.feed(y[i:i + step], k[i:i + step])
        if watch:
            watch(sess)
    sess.finish()
    return sess


def test_the_receiver_decodes_a_drifting_clock_it_was_not_told():
    """789 ksym/s on a 1.02 Msps receiver, 1.3 samples a symbol. The
    source runs 3.6 ppm slow and bows 40 ticks over the run; the receiver
    knows neither, nor the levels, the delay or where the PRBS starts."""
    s = _run(57, samples=2_000_000, slew=160)
    assert s.rx.stage == "run"
    assert s.chk.losses == 0
    assert s.chk.checked > 2_000_000
    assert s.chk.errors == 0
    # the source tick a receiver sample spans at the end of the run: 3.6
    # ppm, plus the bow's slope there, -160 ticks over the run
    n = 2_000_000
    truth = 3.6 - 160 / (n * 44.0) * 1e6
    assert s.status()["clock_ppm"] == pytest.approx(truth, abs=0.4)


@pytest.mark.parametrize("pam, rc, ber", [(8, 63, 0.0), (16, 71, 0.0),
                                          (64, 87, 1e-5)])
def test_the_receiver_decodes_every_pam_on_the_boards_edge(pam, rc, ber):
    """The board's edge, a ramp of 160 codes a tick: every PAM at 1.3 to 2
    samples a symbol, levels learned from the stream."""
    s = _run(rc, pam=pam, slew=160)
    assert s.chk.losses == 0
    assert s.chk.checked > 1_000_000 * prbs.bits_per_symbol(pam) // 2
    assert s.chk.ber <= ber


def test_a_rate_outside_the_samples_a_symbol_rule_is_refused():
    """Below 1.25 samples a symbol a symbol can miss every settled sample,
    and the detector has no sequence search to fall back on."""
    for rc_dac in (45, 54):
        with pytest.raises(pamlive.LinkError, match="samples a symbol"):
            pamlive.Receiver(rc_dac, 44, 15)
    with pytest.raises(pamlive.LinkError):
        pamlive.Receiver(89, 44, 15)
    with pytest.raises(SystemExit):
        pam_link.pick_rc_adc(45)
    assert pam_link.pick_rc_adc(55) == 44
    assert pam_link.pick_rc_adc(88) == 46            # 44 shares 44 with it


def test_a_symbol_is_decided_in_the_read_that_completes_it():
    """No block to wait for: once deciding, all the receiver holds after
    a read is the symbol the read ended inside, at most SPS_MAX samples
    and one more where the clocks' ratio rounds up."""
    held = []
    s = _run(61, pam=16, slew=160, watch=lambda x: held.append(x.rx.held)
             if x.rx.stage == "run" else None)
    assert s.chk.errors == 0
    assert len(held) > 50
    assert max(held) <= pamlive.SPS_MAX + 1


def test_the_table_follows_a_drifting_swing(monkeypatch):
    """A swing growing by 7% over the run moves PAM16's outer levels by
    about 95 codes, past half their 182-code spacing; the table must learn
    it from its own decisions as it goes. The memory is shortened to under
    a second so a short run can show it: with no learning at all this
    stream decodes 13 bits wrong."""
    monkeypatch.setattr(pamlive, "FORGET", 0.3)
    s = _run(71, pam=16, slew=160, gain=0.07, samples=2_000_000)
    assert s.chk.losses == 0
    assert s.chk.errors == 0


def test_lost_frames_cost_their_own_symbols_and_no_more():
    """Three frames lost mid-run: the time base runs on the sample number,
    so the symbols after the hole land where they should."""
    s = _run(57, samples=2_000_000, hole=(1_200_000, 3 * 2032))
    assert s.chk.losses <= 1
    assert s.chk.checked > 2_000_000
    assert s.chk.errors < 3 * 2032 * 2


def test_the_wrong_prbs_is_never_trained_on():
    """Told PRBS-13 while the source plays PRBS-15, the receiver must
    refuse to train rather than learn a table from the wrong truth."""
    with pytest.raises(pamlive.LinkError):
        _run(87, n=15, rx_n=13)


def test_the_receiver_keeps_up_with_its_own_cost():
    """Once deciding, the cost per sample stays inside a 1.02 Msps budget
    (a slow CI host gets 3x headroom)."""
    s = _run(57, pam=64, slew=160, samples=2_000_000)
    assert s.status()["us_per_sample_live"] < 3 * 44 / 45


def test_a_seed_that_does_not_predict_is_refused():
    """A short stretch that obeys the recurrence by accident - here 40
    symbols of real PRBS-15 among random ones - is a candidate seed, and
    must be refused when what it predicts disagrees with what follows."""
    rng = np.random.default_rng(9)
    lev = rng.integers(0, 4, 100_000)
    lev[50_000:50_040] = prbs.pam4(15)[:40]
    rx = pamlive.Receiver(87, 44, 15)
    with pytest.raises(pamlive.LinkError, match="agrees on 0.5"):
        rx._sync(0, lev)
