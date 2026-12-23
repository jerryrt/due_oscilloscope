"""One-time calibration of design A (receive I/Q, crystal frequency), and the per-tune step that applies it. Used by the host, drive.py
and sim/trim.py.

The host supplies four functions, which talk to the Due and the bench (no firmware is written):
  write(code)  set CLK1's phase register (Si5351A 166) to code, reset PLLA (register 177 bit 5), wait 1 ms
  tone(on)     CLK2 (LO + 10 kHz, programmed with ppm = 0, see clk2_hz) on or off
  capture()    (a1, a0): volts at A1 and A0, FS samples a second each, NSAMP samples each
  measure()    CLK2's frequency in Hz, read with the tone on by the independent receiver (good to 1 ppm)
Set-up (carrier 29.7 MHz, receive, low gain, HIGH jumpers, antenna port open) is in architecture.md.

Readings are the signed I/Q amplitude ratio in dB, A1 over A0. A later code delays CLK1 and RAISES the ratio.
Every capture, tone on or off, must be two plain numpy vectors of NSAMP real, finite samples inside CLIP_V. Rejected captures are
counted over the whole calibration: the board fails at the third.
Rejection: any sample outside CLIP_V (clipped), or a 10 kHz line under FLOOR_V peak at either pin (no tone; 45
to 101 mV expected). Control: with the tone off each line must be under OFF_V, or the floor proves nothing.
Frequency: the crystal is trimmed once per board, and again each year (retrim, which keeps the code). With ppm = 0
CLK2 is programmed for clk2_hz() (29.710 MHz, the synthesiser's own value, not the 29.71 MHz asked), measure() reads it,
and calibrate() puts ppm = crystal_ppm(clk2_hz(), measured) into the record it returns, so the record is whole
before it is stored. Every later tune passes ppm to the synthesis (drive.py). A record without it is refused.
The legal codes are N-9..N+9 (19..37 at 29.7 MHz, N = 28), never above 127.
"""
import json
import math
import os
import numpy as np

XTAL, DEN, PLL_HZ, TONE_DIV = 25e6, 1048575, 831.6e6, 28
CARRIER_HZ = (6.765e6, 29.7e6)                      # the three filter bands are 6.765, 13.56 and 29.7 MHz: the range this board tunes
SPAN, TIE_DB, STEP_DB = 9, 0.1, (0.3, 0.9)
N_CAL, F_VCO = 28, 831.6e6
T_STEP = 1 / (4 * F_VCO)                            # seconds of CLK1 delay in one code
FS, NSAMP, F_BEAT = 500e3, 10000, 10e3              # 200 cycles; give F_BEAT from the register values if not exact
CLIP_V, FLOOR_V, OFF_V = (0.05, 2.75), 0.020, 0.005
AGREE_DB, MAX_READINGS, MAX_REJECTS = 0.1, 10, 3
TX_BANDS, TX_GUARD_HZ = ((6.765e6, 6.795e6), (13.553e6, 13.567e6), (26.957e6, 27.283e6)), 500.0
# the crystal's error at 25 C: +-10 ppm tolerance, a load error of the board, two years of +-2 ppm aging
PPM_MAX = 30.0
DB_MAX, DB_AT_N_MAX = 6.0, 10.0                     # a ratio outside these is not a calibration of this circuit


def divider(carrier):
    """Even output divider, 118 at most: N + the calibration's 9 steps must fit the 7-bit phase register."""
    n = int(870e6 // carrier)
    return min(n - n % 2, 118)


def synth(carrier, ppm=0.0):
    """Si5351A: CLK0/CLK1 from PLLA, even integer divider N, CLK1 phase offset N quarter VCO periods."""
    n = divider(carrier)
    xtal = XTAL * (1 + ppm * 1e-6)          # this board's crystal, as measured (crystal_ppm)
    ratio = n * carrier / xtal
    a = int(ratio)
    b = round((ratio - a) * DEN)
    return xtal * (a + b / DEN) / n


TONE_DIVS = {6.765e6: 118, 6.78e6: 118, 13.56e6: 60, 27.12e6: 28, 29.7e6: 28}     # CLK2's output divider per receive carrier: PLLB = (carrier + offset) x divider stays inside 600-900 MHz
PLLB_RANGE = (600e6, 900e6)


def tone_div(carrier, offset_hz=0.0):
    """the even output divider that puts PLLB for the tone at (carrier + offset) inside the VCO's 600 to 900 MHz (the fixed /28 gives 191 and 381 MHz at 6.765 and 13.56 MHz)"""
    d = TONE_DIVS.get(carrier)
    if d is None or not PLLB_RANGE[0] <= (carrier + offset_hz) * d <= PLLB_RANGE[1]: raise ValueError(f"no CLK2 divider for carrier {carrier} offset {offset_hz}")
    return d


def tune_offset(counter):
    """the tune check's line offset: 31 kHz plus 1 kHz times a counter that runs 0 to 6 and wraps (37 kHz at most). It is never the start-up check's 30 kHz, so the
    first tune after the start-up tone cannot be satisfied by the start-up tone's line, and no two consecutive tunes use one offset (the wrap goes from 37 to 31 kHz)"""
    return 31e3 + 1e3 * (int(counter) % 7)


def clk2_hz(ppm=0.0, carrier=29.7e6, offset_hz=10e3):
    """CLK2 as the synthesiser makes it: PLLB for (carrier + offset) x the carrier's divider (28 at 29.7 MHz, see tone_div), divided by it, from a crystal ppm off.
    ppm = 0, offset 10 kHz: 29.710 MHz less the synthesis step, the value crystal_ppm() is given. offset 30 kHz is the
    start-up check's tone."""
    xtal = XTAL * (1 + ppm * 1e-6)
    div = tone_div(carrier, offset_hz)
    mult = (carrier + offset_hz) * div / xtal
    return xtal * (int(mult) + round((mult - int(mult)) * DEN) / DEN) / div


def show(x):
    """repr that cannot raise (a huge int has no repr under Python's digit limit) and cannot flood a message"""
    try:
        return repr(x)[:200]
    except (ValueError, RecursionError):
        return f"<{type(x).__name__}, unprintable>"


def crystal_ppm(asked_hz, measured_hz):
    """the crystal's error from one LO or CLK2 line: programmed for asked_hz with ppm = 0, measured at measured_hz"""
    # the range first: math.isfinite() of a huge int overflows
    if not all(type(v) in (int, float) and 1e6 < v < 40e6 and math.isfinite(v) for v in (asked_hz, measured_hz)):
        raise CalError(f"not two frequencies: {show(asked_hz)}, {show(measured_hz)}")
    ppm = (measured_hz / asked_hz - 1) * 1e6
    if not abs(ppm) <= PPM_MAX:
        raise CalError(f"crystal {ppm:.1f} ppm off: beyond +-{PPM_MAX:g}, wrong line or bad part")
    return float(ppm)


def tx_allowed(carrier):
    """TX-9: the host transmits only inside an ISM band, kept TX_GUARD_HZ from each edge (RX-9's LO error)"""
    return any(lo + TX_GUARD_HZ <= carrier <= hi - TX_GUARD_HZ for lo, hi in TX_BANDS)


class CalError(Exception):
    """the board fails calibration"""


def hold(code, n):
    return max(n - SPAN, min(n + SPAN, 127, code))


def line(v, f=F_BEAT, fs=FS):
    """peak amplitude of the line at f: least squares fit of sine, cosine and DC"""
    w = 2 * np.pi * f / fs * np.arange(len(v))
    basis = np.column_stack((np.cos(w), np.sin(w), np.ones(len(v))))
    c = np.linalg.lstsq(basis, np.asarray(v, float), rcond=None)[0]
    return float(np.hypot(c[0], c[1]))


def valid(captured):
    """the two vectors as an array, or None. Exactly two plain numpy arrays (no masked array, list or other type)
    of real numbers, NSAMP each, all finite, none clipped"""
    if not (type(captured) in (tuple, list) and len(captured) == 2):
        return None
    if not all(type(v) is np.ndarray and v.dtype.kind in "fiu" and v.shape == (NSAMP,) for v in captured):
        return None
    pins = np.array(captured, float)
    if not np.isfinite(pins).all() or pins.min() < CLIP_V[0] or pins.max() > CLIP_V[1]:
        return None
    return pins


def reading(a1, a0, f=F_BEAT):
    """signed I/Q in dB of one capture, or None if it is rejected"""
    pins = valid((a1, a0))
    if pins is None:
        return None
    i, q = line(pins[0], f), line(pins[1], f)
    if not (math.isfinite(i) and math.isfinite(q) and min(i, q) >= FLOOR_V):
        return None
    return float(20 * np.log10(i / q))


class Rejects:
    """rejected captures of one whole calibration: the board fails at MAX_REJECTS"""

    def __init__(self):
        self.count = 0

    def add(self, where):
        self.count += 1
        if self.count >= MAX_REJECTS:
            raise CalError(f"{where}: {self.count} captures rejected on this board (clipped, weak or malformed)")


def settled(write, capture, code, f=F_BEAT, rejects=None):
    """write the code, then read until two accepted readings in a row agree"""
    rejects = rejects or Rejects()
    write(code)
    last = None
    for _ in range(MAX_READINGS):
        pins = valid(capture())
        v = None if pins is None else reading(pins[0], pins[1], f)
        if v is None:
            rejects.add(f"code {code}")
        elif last is not None and abs(v - last) <= AGREE_DB:
            return v
        last = v
    raise CalError(f"code {code}: readings do not settle")


def off_control(capture, f, rejects):
    """tone off: two well-formed captures, each line under OFF_V, or the floor proves nothing"""
    while True:
        pins = valid(capture())
        if pins is not None:
            break
        rejects.add("tone off")
    off = [line(v, f) for v in pins]
    if not all(math.isfinite(v) and v < OFF_V for v in off):
        raise CalError("10 kHz line with the tone off: " + " and ".join(f"{v * 1e3:.1f} mV" for v in off))


def search(read, n=N_CAL):
    """returns (code, reading at n, reading at code, checks_ok)

    Walk from the estimate while |I/Q| falls. Tie rule: of the codes whose |dB| is within TIE_DB of the smallest
    |dB| read, take the one nearest n (toward 28). checks_ok: each legal neighbour of the result differs from it
    by STEP_DB, taken as a signed difference and in the right direction (up in code, up in dB). Writes that do
    not arrive give a step near 0, a reversed or wrapped phase a negative one."""
    seen = {}

    def r(c):
        if c not in seen:
            seen[c] = read(c)
        return seen[c]

    def neighbours(c):                              # at an end of the range: the inward code only
        return [k for k in (c - 1, c + 1) if hold(k, n) == k]

    r0 = r(n)
    c = hold(n - round(1.6 * r0), n)
    while True:
        better = [k for k in neighbours(c) if abs(r(k)) < abs(r(c))]
        if not better:
            break
        c = min(better, key=lambda k: abs(seen[k]))
    least = min(abs(v) for v in seen.values())
    best = min((k for k, v in seen.items() if abs(v) <= least + TIE_DB), key=lambda k: (abs(k - n), abs(seen[k])))
    ok = all(STEP_DB[0] <= (r(k) - r(best)) * (k - best) <= STEP_DB[1] for k in neighbours(best))
    return best, r0, seen[best], ok


def calibrate(write, tone, capture, measure, f=F_BEAT):
    """the whole procedure; returns the whole record to store for this board (code and crystal), or raises CalError.
    measure() is called once, with the tone on, before the search"""
    rejects = Rejects()                              # one count for the whole board
    try:
        tone(False)
        write(N_CAL)
        off_control(capture, f, rejects)
        tone(True)
        ppm = crystal_ppm(clk2_hz(), measure())
        code, r0, r1, ok = search(lambda k: settled(write, capture, k, f, rejects))
        if not ok:
            raise CalError(f"code {code}: step to a neighbour outside {STEP_DB} dB or reversed")
        # the search ends on a neighbour: put the winner back, and read it afresh
        final = settled(write, capture, code, f, rejects)
        if abs(final - r1) > AGREE_DB:
            raise CalError(f"code {code} read {r1:+.2f} dB, then {final:+.2f} dB after writing it again")
    finally:
        tone(False)
    return {"n": N_CAL, "code": code, "t_s": (code - N_CAL) * T_STEP, "iq_db": final, "iq_db_at_n": r0, "ppm": ppm}


def retrim(record, measured_hz):
    """the yearly step: a new ppm from one CLK2 reading (tone on, programmed for clk2_hz(), the record's own ppm not
    applied), the phase code kept. The old record is not changed"""
    check(record)
    return check(dict(record, ppm=crystal_ppm(clk2_hz(), measured_hz)))


def store(path, board, record):
    """keep one record per board in a JSON file; only a record check() accepts is written, and the file is replaced
    whole (written beside it, flushed, renamed), so a failure leaves the old file"""
    check(record)
    if not (type(board) is str and board):
        raise CalError(f"not a board name: {show(board)}")
    try:
        with open(path) as fh:
            records = json.load(fh)
    except FileNotFoundError:
        records = {}
    except (ValueError, OSError) as e:
        raise CalError(f"{path}: not a calibration file ({type(e).__name__})") from None
    if type(records) is not dict or not all(type(k) is str and k for k in records):      # an empty board name is refused as load() refuses it
        raise CalError(f"{path}: not a calibration file (not a table of boards)")
    for k, v in records.items():                                   # a malformed sibling is not carried into the new file
        if k != board:
            try:
                check(v)
            except CalError:
                raise CalError(f"{path}: the record of board {k!r} is not valid; repair or remove it first (nothing was written)") from None
    records[board] = record
    data = json.dumps(records, indent=1, allow_nan=False)           # whole text first: nothing is touched if it fails
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


KEYS = ("n", "code", "t_s", "iq_db", "iq_db_at_n", "ppm")


def _feasible(db, at_n, code, n):
    """could one calibrate() run have stored (db at code, at_n at N)? The two readings each carry up to AGREE_DB of error (the walk re-reads and demands agreement),
    the mean step from N to code is one value in STEP_DB, and the neighbour of code towards zero, one step of STEP_DB away, must not have read smaller by more than the tie
    rule allows (else the walk would have gone there). One joint search over the true values, so a record cannot satisfy each rule with a different step"""
    step = lambda x: round(x * 100) / 100
    towards = code + (1 if db < 0 else -1)
    ends = hold(towards, n) != towards                  # at an end of the range there is no neighbour to lose to
    for i in range(-10, 11):                            # true reading at code: stored value +- AGREE_DB
        dt = db + i * AGREE_DB / 10
        for j in range(-10, 11):                        # true reading at N
            nt = at_n + j * AGREE_DB / 10
            if code == n:
                if abs(dt - nt) > 1e-9 and not (j == 0 and abs(at_n - dt) <= AGREE_DB + 1e-9): continue
                nt = dt
            else:
                m = (dt - nt) / (code - n)             # mean step per code
                if not STEP_DB[0] - 1e-9 <= m <= STEP_DB[1] + 1e-9: continue
            if ends: return True
            for k in range(30, 91):                     # the neighbour's step, one value in STEP_DB
                sn = k / 100
                nb = dt + (sn if dt < 0 else -sn)       # the reading rises with the code
                if abs(nb) > abs(dt) - TIE_DB + 1e-9: return True      # strictly: a neighbour better by the whole tie or more wins
    return False


def check(record):
    """the record, if it is one calibrate() and crystal_ppm() could have written; else CalError"""
    try:
        n, code, t_s, db, at_n, ppm = (record[k] for k in KEYS)
        good = (type(record) is dict and set(record) == set(KEYS) and type(n) is int and type(code) is int and all(type(v) is float for v in (t_s, db, at_n, ppm))
                and all(map(math.isfinite, (t_s, db, at_n, ppm))) and n == N_CAL and hold(code, n) == code
                and abs(t_s - (code - n) * T_STEP) < 1e-15 and abs(ppm) <= PPM_MAX
                and abs(db) <= DB_MAX and abs(at_n) <= DB_AT_N_MAX)
        if good and code != n:                      # the two ratios are (code - n) steps apart
            good = (STEP_DB[0] - AGREE_DB <= (db - at_n) / (code - n) <= STEP_DB[1] + AGREE_DB
                    and abs(db) < abs(at_n))                   # calibrate() keeps a code other than N only if it reads strictly better
            if good and all(hold(k, n) == k for k in (code - 1, code + 1)):
                # an interior winner: the walk stops only where neither neighbour reads smaller, which puts the reading within half of the largest
                # step (0.45 dB) of zero; the tie rule adds TIE_DB and the second reading AGREE_DB. code 27 at +4.0 dB had code 26 reading 3.7
                good = abs(db) <= STEP_DB[1] / 2 + TIE_DB + AGREE_DB
            if good:                                    # one joint search: neighbour, tie, re-read and step (step 29: n=28 code=27 +0.53/+1.52 has no such solution)
                good = _feasible(db, at_n, code, n)
        elif good:
            # N wins only if neither neighbour (reading -+ one step of 0.3..0.9 dB) reads better by more than the tie: the first reading |at_n| <= (0.9 + 0.1) / 2
            good = (abs(db - at_n) <= AGREE_DB and abs(at_n) <= (STEP_DB[1] + TIE_DB) / 2
                    and _feasible(db, at_n, code, n))
    except (KeyError, TypeError, IndexError, OverflowError, ValueError):
        good = False
    if not good:
        raise CalError(f"not a calibration record: {show(record)}")
    return record


def load(path, board):
    """this board's record, from a file that is a table of boards (a JSON object with text keys) and a non-empty text name"""
    if not (type(board) is str and board):
        raise CalError(f"not a board name: {show(board)}")
    with open(path) as fh:
        table = json.load(fh)
    if type(table) is not dict or not all(type(k) is str and k for k in table):
        raise CalError(f"{path}: not a calibration file (not a table of boards)")
    return check(table[board])                      # KeyError: this board is not calibrated


def tune(path, board, carrier, mode, n):
    """(ppm, CLK1 code) for one tune of a real board: the operating host's only way. Refuses a board without a
    record, a board name that is not non-empty text, a calibration file that is not a table of boards, a mode, a carrier outside 6.765 to 29.7 MHz
    or a divider that is not one this board runs, and a transmit carrier outside the guarded
    ISM bands"""
    if mode not in ("rx", "tx", "idle", "reset"):
        raise CalError(f"not a mode: {show(mode)}")
    if not (type(carrier) in (int, float) and CARRIER_HZ[0] <= carrier <= CARRIER_HZ[1] and math.isfinite(carrier)):
        raise CalError(f"not a carrier this board tunes: {show(carrier)}")
    if not (type(n) is int and n == divider(carrier)):
        raise CalError(f"divider {show(n)} is not the one for {carrier:g} Hz ({divider(carrier)})")
    try:
        record = load(path, board)
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise CalError(f"board {show(board)}: no usable calibration record ({type(e).__name__})") from None
    if mode == "tx" and not tx_allowed(carrier):
        raise CalError(f"no transmission at {carrier:g} Hz: outside the ISM bands less {TX_GUARD_HZ:g} Hz")
    return record["ppm"], tune_code(record, carrier, n) if mode == "rx" else n


def tune_code(record, lo, n):
    """the CLK1 code the host sends at every receive tune (transmit uses n itself)"""
    check(record)
    return hold(n + round(record["t_s"] * 4 * n * lo), n)
