"""One-time receive calibration of design A: the trim search, used by the host, drive.py and sim/trim.py.

read(code) returns the signed I/Q amplitude ratio in dB (A1 over A0) of one accepted reading at a CLK1 code.
The legal codes are N-9..N+9 (19..37 at 29.7 MHz, N = 28), never above 127.
"""
SPAN, TIE_DB, STEP_DB = 9, 0.1, (0.3, 0.9)

def hold(code, n):
    return max(n - SPAN, min(n + SPAN, 127, code))

def search(read, n=28):
    """returns (code, reading at n, reading at code, writes_seen)"""
    seen = {}
    def r(c):
        if c not in seen: seen[c] = read(c)
        return seen[c]
    r0 = r(n)
    c = hold(n - round(1.6 * r0), n)
    while True:
        near = [k for k in (c - 1, c + 1) if hold(k, n) == k]     # at an end of the range: the inward code only
        better = [k for k in near if abs(r(k)) < abs(r(c))]
        if not better: break
        c = min(better, key=lambda k: abs(seen[k]))
    least = min(abs(v) for v in seen.values())
    best = min((k for k, v in seen.items() if abs(v) <= least + TIE_DB), key=lambda k: (abs(k - n), abs(seen[k])))
    near = [k for k in (best - 1, best + 1) if hold(k, n) == k]
    ok = all(STEP_DB[0] <= abs(r(k) - r(best)) <= STEP_DB[1] for k in near)     # the writes arrive
    return best, r0, seen[best], ok
