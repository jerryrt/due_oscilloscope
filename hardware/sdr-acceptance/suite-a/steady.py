"""Diagnostic periodic responses only. Never used for acceptance.

The short line comparison and phase probes cannot establish clipping or
sampled accuracy. See spur_proof.py for an independent transient witness.
"""
import os
from functools import lru_cache
from threading import RLock

import numpy as np

import pss
from check import lo
from core import instance, termination
from journal import cached
from signals import hold, rf_step

# Per-pin relative error.
TOLERANCE = .004
refused = {}
compared = []
_seen = set()
_lock = RLock()


class OracleMismatch(RuntimeError):
    pass


def source(d, c, g, f, amplitude):
    drive = d.drive('rx', c, g)
    return drive, (f'Vtone src 0 SIN(0 {2 * amplitude} {lo(drive) + f})\nRsrc src RF_RX 50\n'
                   f'{hold(drive)}\n' + termination(d, 'rx'))


class Receiver:
    def __init__(self, d, c, g):
        drive, src = source(d, c, g, 10000, 1.)
        self.circuit = pss.Circuit(d.simulate(d.corner, drive, src, 'listing e', ''), ['a1', 'a0'])
        self.lo = lo(drive)
        if abs(self.lo * self.circuit.period - 1) > 1e-6:
            raise pss.Unsupported('the clock period does not match lo_hz')
        fixed = {}
        for name, (kind, values) in self.circuit.sources.items():
            if name in self.circuit.clocks or name == 'vtone':
                continue
            if kind == 'sin' and values[1]:
                raise pss.Unsupported(f'second signal source {name}')
            fixed[name] = values[0]
        self.dc = self.circuit.solve(fixed, 0)
        self._tones = {}
        self.times = np.linspace(0, self.circuit.period, 64, endpoint=False)
        self.quiet = self.dc.at(self.times).real

    def tone(self, f):
        """Solution for unit level: the source is 2 sin at lo + f."""
        if f not in self._tones:
            self._tones[f] = self.circuit.solve({'vtone': -2j}, self.lo + f)
        return self._tones[f]

    def response(self, f, level):
        """Phasor at each pin per unit level, and whether a pin clips."""
        tone = self.tone(f)
        gain = tone.line(f) + tone.line(-f).conj()
        dc, swing = self.quiet, level * np.abs(tone.at(self.times))
        clipped = bool((dc - swing).min() < .05 or (dc + swing).max() > 3.15)
        return gain, clipped

    def sampled(self, f, peak, window=0, span=1):
        """What apertures() reads, less the free-running line at f."""
        ts = .001 + window * span * .0002 + np.arange(0, 200 * span, 2) * 1e-6
        tone = self.tone(f)
        skew = np.array([0, .95e-6])
        out = []
        for pin, delay in enumerate(skew):
            v = peak * tone.at(ts + delay)[pin].real + self.dc.at(ts + delay)[pin].real
            out.append(2 * np.mean(v * np.exp(-2j * np.pi * f * (ts + delay))))
        return np.array(out) - (self.dc.line(f) + self.dc.line(-f).conj())


@lru_cache(512)
def _receiver(base, c, g, supply, temp, params):
    d = instance(base, c, supply, temp, params, params, 1)
    try:
        return Receiver(d, c, g)
    except (pss.Unsupported, np.linalg.LinAlgError) as e:
        refused[(c, g)] = str(e)
        return None


def receiver(d, c, g):
    if os.getenv('SDR_ENGINE') == 'transient':
        return None
    x = d.corner
    with _lock:
        found = _receiver(d.base, c, g, x['supply'], x['temp'], tuple(x['params'].items()))
        key = (d.base, c, g)
        if found is not None and key not in _seen:
            # The first circuit of each carrier and gain is the nominal one.
            check(d, c, g, 100000, found)
            _seen.add(key)
    return found


def transient_line(d, c, g, f, amplitude, finer=1):
    """Line at f on each pin by stepping the carrier, settled by doubling."""
    drive, src = source(d, c, g, f, amplitude)
    # Switch instants are only as good as the step: 1 ns was 0.15 dB out at
    # 29.7 MHz, 128 steps in each carrier period within 0.02 dB.
    step = min(1., 1e9 / (128 * c)) / finer
    # Whole cycles of the line, at least one, in at least 20 us.
    window = max(1, round(2e-5 * abs(f))) / abs(f)
    settle = 1e-4
    while settle <= 1.6e-3:
        stop = settle + 2 * window
        data = d.simulate(d.corner, drive, src,
                          f'save v(a1) v(a0)\ntran {step}n {stop}s {settle}s {step}n', 'v(a1) v(a0)')
        lines = []
        for k in range(2):
            grid = settle + k * window + np.arange(round(window * 1e9)) * 1e-9
            pins = np.array([np.interp(grid, data[0], row) for row in data[1:]])
            angle = 2 * np.pi * f * grid
            basis = np.column_stack((np.ones_like(grid), np.cos(angle), np.sin(angle)))
            fit = np.linalg.lstsq(basis, pins.T, rcond=None)[0]
            lines.append((fit[1] - 1j * fit[2]) / amplitude)
        if np.abs(lines[1] - lines[0]).max() <= TOLERANCE / 2 * np.abs(lines[1]).max():
            return lines[1]
        settle *= 2
    raise OracleMismatch(f'the transient oracle did not settle at {c}, {g}, {f}')


def check(d, c, g, f, found=None):
    """Compare one response with ngspice. Returns the difference, or raises."""
    x = d.corner
    found = found or _receiver(d.base, c, g, x['supply'], x['temp'], tuple(x['params'].items()))
    if found is None:
        return None
    amplitude = .16 / 10 ** (1.5 if g == 'low' else 3)
    steady = found.response(f, amplitude)[0]
    stepped = np.asarray(cached(d, 'oracle', [c, g, f, x],
                                lambda: transient_line(d, c, g, f, amplitude)))
    error = float(np.max(np.abs(stepped - steady) / np.abs(stepped)))
    if error > TOLERANCE:
        # The oracle's own step error falls with the step; try that first.
        stepped = np.asarray(cached(d, 'oracle half step', [c, g, f, x],
                                    lambda: transient_line(d, c, g, f, amplitude, 2)))
        error = float(np.max(np.abs(stepped - steady) / np.abs(stepped)))
    decibel = float(np.abs(20 * np.log10(np.abs(stepped / steady))).max())
    compared.append(dict(carrier=c, gain=g, offset=f, relative=error, db=decibel))
    if not error <= TOLERANCE:
        raise OracleMismatch(f'steady state and transient disagree by {decibel:.3f} dB '
                             f'({error:.2%}) at carrier {c}, {g} gain, {f} Hz')
    return error
