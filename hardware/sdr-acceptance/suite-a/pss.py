"""Periodic steady state of a clocked, piecewise linear circuit.

The circuit is ngspice's own expanded listing. Between two switch instants it
is linear and time invariant, so its state after an interval follows from a
matrix exponential, and the steady state from one linear solve over one clock
period. No carrier cycle is stepped.

Accepted: R, C, L, K, E, G, DC and SIN and PULSE independent sources, and SW
switches whose control nodes hang on DC or PULSE sources alone. Everything
else raises Unsupported, and the caller uses the transient instrument. SPICE
edges are taken as instantaneous at the switch threshold.
"""
import re

import numpy as np

from frequency import number


class Unsupported(Exception):
    """This circuit or stimulus is outside what the method can compute."""


def value(token):
    match = re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)(meg|[tgkmunpf])?[a-z]*', token)
    if not match:
        raise Unsupported(f'unresolved number {token}')
    return number(token)


def checked_solve(a, rhs):
    """Equilibrate both equations and unknowns before checking conditioning."""
    if not a.size:
        return rhs.copy()
    row = np.max(abs(a), axis=1)
    if not np.all(np.isfinite(row) & (row > 0)):
        raise Unsupported('singular equations')
    scaled = a / row[:, None]
    col = np.max(abs(scaled), axis=0)
    if not col.all():
        raise Unsupported('undetermined unknown')
    scaled /= col
    if not np.linalg.cond(scaled) < 1e10:
        raise Unsupported('ill-conditioned equations')
    factor = (slice(None),) if rhs.ndim == 1 else (slice(None), None)
    answer = np.linalg.solve(scaled, rhs / row[factor]) / col[factor]
    if not np.isfinite(answer).all():
        raise Unsupported('nonfinite solution')
    return answer


def expm(a):
    """Scaling and squaring with the order 13 Pade approximant."""
    b = (64764752532480000., 32382376266240000., 7771770303897600., 1187353796428800.,
         129060195264000., 10559470521600., 670442572800., 33522128640., 1323241920.,
         40840800., 960960., 16380., 182., 1.)
    norm = np.abs(a).sum(axis=0).max()
    if not np.isfinite(norm):
        raise Unsupported('nonfinite state matrix')
    s = max(0, int(np.ceil(np.log2(norm / 5.37))) if norm > 0 else 0)
    if s > 40:
        raise Unsupported('state matrix too stiff')
    a = a / 2. ** s
    one = np.eye(len(a))
    a2 = a @ a
    a4 = a2 @ a2
    a6 = a2 @ a4
    u = a @ (a6 @ (b[13] * a6 + b[11] * a4 + b[9] * a2) + b[7] * a6 + b[5] * a4 + b[3] * a2 + b[1] * one)
    v = a6 @ (b[12] * a6 + b[10] * a4 + b[8] * a2) + b[6] * a6 + b[4] * a4 + b[2] * a2 + b[0] * one
    x = checked_solve(v - u, v + u)
    for _ in range(s):
        x = x @ x
    return x


class Circuit:
    def __init__(self, lines, outputs):
        models, rows = {}, []
        for line in (x.strip().lower() for x in lines):
            if line.startswith('.model'):
                head = re.match(r'\.model\s+(\S+)\s+(\w+)', line)
                models[head[1]] = (head[2], {k: value(v) for k, v in
                                             re.findall(r'(\w+)\s*=\s*([^\s()]+)', line)})
            elif line and line[0] not in '*.':
                rows.append(re.sub(r'\b(r|c|l)\s*=\s*', '', line).split())
        self.sources = {}
        for r in rows:
            kind = r[0][0]
            if kind not in 'rclkviegs':
                raise Unsupported(f'element {r[0]} is not piecewise linear R, L, C, E, G or SW')
            if kind in 'rcl' and len(r) != 4 or kind in 'eg' and len(r) != 6 or kind == 's' and len(r) != 6:
                raise Unsupported(f'unrecognised form of {r[0]}')
            if kind in 'vi':
                text = ' '.join(r[3:])
                call = re.fullmatch(r'(sin|pulse)\s*\((.*)\)', text)
                if call:
                    self.sources[r[0]] = (call[1], [value(x) for x in call[2].replace(',', ' ').split()])
                else:
                    self.sources[r[0]] = ('dc', [value(text.removeprefix('dc '))])
        self._switches(rows, models)
        self._stamp(rows, outputs)

    def _switches(self, rows, models):
        held = {r[1]: r[0] for r in rows if r[0][0] == 'v' and r[2] == '0'}
        controls, found = set(), []
        for r in rows:
            if r[0][0] != 's':
                continue
            kind, p = models.get(r[5], ('', {}))
            if kind != 'sw':
                raise Unsupported(f'{r[0]} has no voltage switch model')
            node, other = r[3], r[4]
            if other != '0' or node != '0' and node not in held:
                raise Unsupported(f'{r[0]} is not controlled by a grounded source')
            controls.add(node)
            found.append((r, p, held.get(node)))
        # A clock which also feeds the circuit would couple through it.
        for r in rows:
            terminals = r[1:5] if r[0][0] in 'eg' else r[1:3]
            if r[0][0] != 'k' and set(terminals) & controls - {'0'} and r[0] not in held.values():
                raise Unsupported(f'switch control node also feeds {r[0]}')
        self.clocks = {held[n] for n in controls - {'0'}}
        for name, (kind, _) in self.sources.items():
            if kind == 'pulse' and name not in self.clocks:
                raise Unsupported(f'pulse source {name} drives the circuit, not only a switch')
            if kind == 'sin' and name in self.clocks:
                raise Unsupported('sine switch control')
        periods = []
        for name in self.clocks:
            kind, a = self.sources[name]
            if kind == 'pulse':
                if len(a) != 7 or a[6] <= 0:
                    raise Unsupported(f'incomplete pulse {name}')
                periods.append(a[6])
        self.period = max(periods, default=1e-6)
        for t in periods:
            ratio = self.period / t
            if abs(ratio - round(ratio)) > 1e-9 * ratio:
                raise Unsupported('clock periods are not harmonically related')
        self.switches = []
        edges = {0., self.period}
        for r, p, source in found:
            on, off = p.get('vt', 0) + abs(p.get('vh', 0)), p.get('vt', 0) - abs(p.get('vh', 0))
            kind, a = self.sources.get(source, ('dc', [0.]))
            g = (1 / p.get('ron', 1.), 1 / p.get('roff', 1e12))
            if kind == 'dc' or a[0] == a[1]:
                if off <= a[0] <= on and on != off:
                    raise Unsupported(f'{r[0]} sits inside its hysteresis')
                self.switches.append((r, g, a[0] > on, None))
                continue
            v1, v2, delay, rise, fall, width, period = a
            if not (min(v1, v2) < off <= on < max(v1, v2)):
                raise Unsupported(f'{r[0]} clock does not cross both thresholds')
            if v2 > v1:
                start = delay + rise * (on - v1) / (v2 - v1)
                stop = delay + rise + width + fall * (v2 - off) / (v2 - v1)
            else:
                start = delay + rise + width + fall * (on - v2) / (v1 - v2)
                stop = delay + rise * (v1 - off) / (v1 - v2) + period
            spans = [((start + k * period) % self.period, stop - start)
                     for k in range(round(self.period / period))]
            for a0, length in spans:
                edges |= {a0, (a0 + length) % self.period}
            self.switches.append((r, g, None, spans))
        edges = np.array(sorted(edges))
        self.edges = edges[np.r_[True, np.diff(edges) > 1e-6 * self.period]]
        self.edges[-1] = self.period

    def _stamp(self, rows, outputs):
        nodes = {}

        def index(name):
            return -1 if name == '0' else nodes.setdefault(name, len(nodes))

        for r in rows:
            if r[0][0] == 'k':
                continue
            for n in r[1:5 if r[0][0] in 'egs' else 3]:
                index(n)
            if r[0][0] in 'vel':
                index('#' + r[0])
        size = len(nodes)
        g, c = np.zeros((size + 1, size + 1)), np.zeros((size + 1, size + 1))
        self.names = [n for n in self.sources if n not in self.clocks]
        b = np.zeros((size + 1, len(self.names)))
        inductors = {}
        # A positive capacitor graph has one independent voltage per
        # spanning forest edge, counting ground as a vertex.
        components = np.arange(size + 1)
        cap_rank = 0

        def vec(p, n):
            out = np.zeros(size + 1)
            out[index(p)] += 1
            out[index(n)] -= 1
            return out

        for r in rows:
            k = r[0][0]
            if k in 'ks':
                continue
            a = vec(r[1], r[2])
            if k == 'r':
                g += np.outer(a, a) / value(r[3])
            elif k == 'c':
                if not value(r[3]) > 0:
                    raise Unsupported('nonpositive capacitance')
                i, j = components[index(r[1])], components[index(r[2])]
                if i != j:
                    cap_rank += 1
                    components[components == j] = i
                c += np.outer(a, a) * value(r[3])
            elif k in 'vel':
                row = index('#' + r[0])
                g[:, row] += a
                g[row] += a
                if k == 'e':
                    g[row] -= vec(r[3], r[4]) * value(r[5])
                if k == 'l':
                    if not value(r[3]) > 0:
                        raise Unsupported('nonpositive inductance')
                    c[row, row] -= value(r[3])
                    inductors[r[0]] = row, value(r[3])
                if r[0] in self.names:
                    b[row, self.names.index(r[0])] = 1
            elif k == 'g':
                g += np.outer(a, vec(r[3], r[4])) * value(r[5])
            elif k == 'i':
                b[:, self.names.index(r[0])] -= a
        for r in rows:
            if r[0][0] == 'k':
                (i, x), (j, y) = inductors[r[1]], inductors[r[2]]
                c[i, j] -= value(r[3]) * np.sqrt(x * y)
                c[j, i] = c[i, j]
        self.g, c, self.b = g[:size, :size], c[:size, :size], b[:size]
        self.switch_vectors = [vec(r[1], r[2])[:size] for r, *_ in self.switches]
        missing = [o for o in outputs if o not in nodes]
        if missing:
            raise Unsupported(f'no node {missing}')
        self.out = np.eye(size)[[nodes[o] for o in outputs]]
        # Congruence D C D normalizes each storage diagonal separately.
        # Fold D back into both bases for G, sources and physical outputs.
        diag = abs(c.diagonal())
        scale = 1 / np.sqrt(np.where(diag, diag, 1.))
        storage = scale[:, None] * c * scale
        if not np.isfinite(storage).all():
            raise Unsupported('invalid storage scale')
        eig, basis = np.linalg.eigh(storage)
        order = np.argsort(-abs(eig))
        eig, basis = eig[order], basis[:, order]
        r = self.rank = cap_rank + len(inductors)
        if (not r or abs(eig[r-1]) < 1e-10 * abs(eig[0])
                or np.any(abs(eig[r:]) > 1e-13 * abs(eig[0]))
                or np.count_nonzero(eig[:r] < 0) != len(inductors)):
            raise Unsupported('ambiguous or ill-conditioned storage rank')
        self.v = scale[:, None] * basis
        self.u = self.v * np.where(eig < 0, -1., 1.)
        self.s = abs(eig)
        self.intervals = [self._interval(a, b) for a, b in zip(self.edges[:-1], self.edges[1:])]

    def _interval(self, start, stop):
        g = self.g.copy()
        middle = (start + stop) / 2
        for (_, (gon, goff), static, spans), a in zip(self.switches, self.switch_vectors):
            on = static if spans is None else any((middle - t) % self.period < n for t, n in spans)
            g += np.outer(a, a) * (gon if on else goff)
        gg = self.u.T @ g @ self.v
        bb = self.u.T @ self.b
        r = self.rank
        g22 = gg[r:, r:]
        scale = np.abs(g22).max(axis=1) if g22.size else np.ones(0)
        if g22.size and (not scale.all() or np.linalg.cond(g22 / scale[:, None]) > 1e14):
            raise Unsupported('algebraic part is singular (a node floats, or an index 2 loop)')
        solved = checked_solve(g22, np.hstack((gg[r:, :r], bb[r:])))
        x, y = solved[:, :r], solved[:, r:]
        a = (gg[:r, r:] @ x - gg[:r, :r]) / self.s[:r, None]
        bz = (bb[:r] - gg[:r, r:] @ y) / self.s[:r, None]
        cz = self.out @ (self.v[:, :r] - self.v[:, r:] @ x)
        dz = self.out @ self.v[:, r:] @ y
        return start, stop - start, a, bz, cz, dz

    def solve(self, drive, hz):
        """Steady state for the complex source phasors `drive` at `hz`."""
        return Solution(self, drive, 2 * np.pi * hz)


class Solution:
    def __init__(self, circuit, drive, w):
        self.circuit, self.w = circuit, w
        r = circuit.rank
        total = np.eye(r + 1, dtype=complex)
        self.parts, steps, self.steps = [], [], {}
        for start, h, a, b, c, d in circuit.intervals:
            u = np.array([drive.get(n, 0) for n in circuit.names], complex)
            m = np.zeros((r + 1, r + 1), complex)
            m[:r, :r] = a
            m[:r, r] = b @ u
            m[r, r] = 1j * w
            cd = np.hstack((c, (d @ u)[:, None]))
            self.parts.append((start, h, m, cd))
            steps.append(expm(m * h))
            total = steps[-1] @ total
        monodromy = total[:r, :r]
        if np.abs(np.linalg.eigvals(monodromy)).max() >= 1 - 1e-10:
            raise Unsupported('the circuit is unstable')
        turn = total[r, r]
        z = checked_solve(turn * np.eye(r) - monodromy, total[:r, r])
        state = np.r_[z, 1]
        self.starts = []
        for step in steps:
            self.starts.append(state)
            state = step @ state
        self.last = state

    def line(self, hz):
        """Complex Fourier coefficient of each output at signed frequency hz."""
        nu = 2 * np.pi * hz
        period = self.circuit.period
        order = (nu - self.w) * period / (2 * np.pi)
        if abs(order - round(order)) > 1e-6:
            return np.zeros(len(self.circuit.out), complex)
        # z' = A z + b exp(jwt) integrates by parts into one linear solve
        # per interval; the drive's own integral is known in closed form.
        total = 0
        ends = self.starts[1:] + [self.last]
        for (start, h, m, cd), v, end in zip(self.parts, self.starts, ends):
            r = len(m) - 1
            turn = 1j * (self.w - nu) * h
            drive = np.exp(1j * (self.w - nu) * start) * (h if not turn else h * np.expm1(turn) / turn)
            change = end[:r] * np.exp(-1j * nu * (start + h)) - v[:r] * np.exp(-1j * nu * start)
            # end and v carry the drive's phase in their last entry.
            z = checked_solve(m[:r, :r] - 1j * nu * np.eye(r), change - m[:r, r] * drive)
            total = total + cd[:, :r] @ z + cd[:, r] * drive
        return total / period

    def at(self, times):
        """Complex outputs at the given times, one column for each."""
        period = self.circuit.period
        times = np.asarray(times)
        phase = np.mod(times, period)
        # Round equal phases together so each exponential is made once.
        keys, inverse = np.unique(np.round(phase / period, 9), return_inverse=True)
        # Sampling instants fall on a few evenly spaced phases, so walk
        # through them in order and reuse the exponential of each step.
        values, steps, last = [], self.steps, None
        starts = self.circuit.edges[:-1]
        for p in keys * period:
            k = max(0, int(np.searchsorted(starts, p, side='right')) - 1)
            start, h, m, cd = self.parts[k]
            if k != last:
                state, here, last = self.starts[k], start, k
            step = round((p - here) / period, 8)
            if step not in steps.setdefault(k, {}):
                steps[k][step] = expm(m * (step * period))
            state, here = steps[k][step] @ state, here + step * period
            values.append(cd @ state)
        turns = np.round((times - phase) / period)
        return np.array(values).T[:, inverse] * np.exp(1j * self.w * turns * period)
