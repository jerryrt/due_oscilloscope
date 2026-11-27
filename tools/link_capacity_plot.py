#!/usr/bin/env python3
"""Draw the signal-integrity sheet of each test of link_capacity.py.

    QT_QPA_PLATFORM=offscreen .venv-gui/bin/python tools/link_capacity_plot.py DIR/*.npz

Writes <name>.png beside each .npz.
"""
import json
import sys

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QPainter,
                           QPen, QPolygonF)

W = 1400
INK, GRID, BLUE, RED = "#111111", "#dddddd", "#1f5fbf", "#c0392b"
GREEN = "#1e8449"


def sheet(height):
    img = QImage(W, height, QImage.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setFont(QFont("DejaVu Sans", 11))
    return img, p


def text(p, x, y, s, color=INK, size=11, bold=False):
    f = QFont("DejaVu Sans", size)
    f.setBold(bold)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QPointF(x, y), s)


class Axes:
    def __init__(self, p, rect, xr, yr):
        self.p, self.r, self.xr, self.yr = p, QRectF(*rect), xr, yr

    def x(self, v):
        return self.r.left() + (v - self.xr[0]) / (self.xr[1] - self.xr[0]) * self.r.width()

    def y(self, v):
        return self.r.bottom() - (v - self.yr[0]) / (self.yr[1] - self.yr[0]) * self.r.height()

    def frame(self, xticks, yticks, xfmt="{:g}", yfmt="{:g}"):
        p = self.p
        for v in xticks:
            p.setPen(QPen(QColor(GRID), 1))
            p.drawLine(QPointF(self.x(v), self.r.top()), QPointF(self.x(v), self.r.bottom()))
            text(p, self.x(v) - 12, self.r.bottom() + 16, xfmt.format(v), size=9)
        for v in yticks:
            p.setPen(QPen(QColor(GRID), 1))
            p.drawLine(QPointF(self.r.left(), self.y(v)), QPointF(self.r.right(), self.y(v)))
            text(p, self.r.left() - 52, self.y(v) + 4, yfmt.format(v), size=9)
        p.setPen(QPen(QColor(INK), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(self.r)

    def line(self, xs, ys, color, width=1.5):
        ys = np.clip(ys, *self.yr)
        pts = QPolygonF([QPointF(self.x(a), self.y(b)) for a, b in zip(xs, ys)])
        self.p.setPen(QPen(QColor(color), width))
        self.p.drawPolyline(pts)


def traces(z):
    tick, code = z["eye_tick"].astype(float), z["eye_code"].astype(float)
    cut = np.flatnonzero(np.diff(z["eye_trace"])) + 1
    return [(t, c * 3.3 / 4095) for t, c in
            zip(np.split(tick, cut), np.split(code, cut))]


def draw_traces(p, ax, trs, shift_ns, alpha):
    p.save()
    p.setClipRect(ax.r)
    for t, v in trs:
        step = v[-1] - v[0]
        color = QColor(BLUE if step > 0.02 else RED if step < -0.02 else "#555555")
        color.setAlphaF(alpha)
        p.setPen(QPen(color, 1.1))
        ns = t * 1000 / 45 + shift_ns
        p.drawPolyline(QPolygonF([QPointF(ax.x(a), ax.y(b)) for a, b in zip(ns, v)]))
    p.restore()


def draw_point(z, row):
    img, p = sheet(1180)
    res = row["results"]
    link = row.get("link", "DAC0 -> A0")
    text(p, 20, 28, f"PAM{row['pam']}  {row['symbol_hz'] / 1e3:.0f} k symbols/s  "
         f"{row['swing_mv'] / 1000:g} V swing  {link}   probe: {row['probe']}",
         size=15, bold=True)
    adc = 45e6 / row.get("rc_adc", 45) / 1e6
    if row["what"] == "cross":
        clock = [c for c in row.get("clock", []) if c.get("role") != "eye"]
        ppm = ", ".join(f"{c['delta_ppm']:+.2f}" for c in clock)
        how = (f"{adc:.3f} MSa/s on the receiver's clock, put on the source's at "
               f"{row['sps']} points per symbol (source clock {ppm} ppm)")
    else:
        how = f"{row['sps']} real-time samples per symbol at {adc:.3f} MSa/s"
    mlse = ""
    if "mlse" in res:
        r = res["mlse"]
        mlse = ("; sequence detector " + (f"BER {r['ber']:.2e}" if r["bit_errors"]
                else f"no errors in {r['bits']:.2e} bits"))
    text(p, 20, 50, f"{how}; {row['runs']} runs of {row['seconds']:g} s kept; "
         f"raw rate {res['none']['raw_bps'] / 1e6:.2f} Mbit/s{mlse}")
    levels = z["levels"]
    top = 75
    if "eye_tick" in z.files:
        trs = traces(z)
        v = z["eye_code"] * 3.3 / 4095
        pad = (v.max() - v.min()) * 0.04
        yr = (v.min() - pad, v.max() + pad)
        ui = row["rc_dac"] * 1000 / 45
        alpha = min(1.0, max(0.18, 40 / len(trs)))
        text(p, 80, top + 14, "Eye, raw signal: equivalent time, real samples "
             "joined per level change, no averaging, no equalizer  "
             "(blue rising, red falling; volts against ns)", bold=True)
        ax = Axes(p, (80, top + 24, 800, 470), (0, 2 * ui), yr)
        ax.frame(np.linspace(0, 2 * ui, 5), np.linspace(*yr, 7), "{:.0f}", "{:.2f}")
        for shift in (0.5 * ui, 1.5 * ui, -0.5 * ui, 2.5 * ui):
            draw_traces(p, ax, trs, shift, alpha)
        zx = (-ui / 2 if ui < 1500 else -250, ui / 2 if ui < 1500 else 750)
        text(p, 950, top + 40, "Edge zoom (0 = symbol change)", bold=True)
        az = Axes(p, (950, top + 50, W - 980, 444), zx, yr)
        az.frame(np.linspace(*zx, 5), np.linspace(*yr, 7), "{:.0f}", "{:.2f}")
        draw_traces(p, az, trs, 0, alpha)
        top += 540
    edges = z["edges"]
    mid = (edges[:-1] + edges[1:]) / 2
    titles = {"none": "No equalizer: best single sample",
              "linear": "Linear equalizer",
              "nonlinear": "Linear + quadratic and cubic terms"}
    for i, m in enumerate(("none", "linear", "nonlinear")):
        r = res[m]
        y0 = top + i * 185
        h = z["hist_" + m].astype(float)
        ymax = np.log10(max(h.max(), 10)) * 1.05
        ax = Axes(p, (80, y0 + 20, W - 110, 135), (edges[0], edges[-1]), (0, ymax))
        ber = (f"BER {r['ber']:.2e} ({r['bit_errors']} of {r['bits']:.2e} bits)"
               if r["bit_errors"] else f"no errors in {r['bits']:.2e} bits")
        ok = r["ber"] < 1e-3
        text(p, 80, y0 + 13, f"{titles[m]}  (real-time samples, slicer input)",
             bold=True)
        text(p, 780, y0 + 13, f"{ber};  noise {r['error_rms_steps']:.3f} of a "
             "level step rms", GREEN if ok else RED, bold=True)
        ax.frame([], range(0, int(ymax) + 1, 2), yfmt="1e{:g}")
        p.setPen(QPen(QColor(RED), 1, Qt.DotLine))
        for t in (levels[:-1] + levels[1:]) / 2:
            if len(levels) <= 64:
                p.drawLine(QPointF(ax.x(t), ax.r.top()), QPointF(ax.x(t), ax.r.bottom()))
        p.setPen(QPen(QColor(BLUE), 1.2))
        for c, n in zip(mid, h):
            if n > 0:
                p.drawLine(QPointF(ax.x(c), ax.r.bottom()),
                           QPointF(ax.x(c), ax.y(np.log10(n) + 0.15)))
    text(p, 80, top + 3 * 185 + 8, "Horizontal axis: ADC codes. Red dotted: "
         "decision thresholds (omitted above 64 levels). Vertical: count, log.",
         size=9)
    p.end()
    return img


def draw_channel(z, row):
    img, p = sheet(900)
    text(p, 20, 28, f"Channel DAC0 -> A0 at 1 MSa/s, {row['swing_mv'] / 1000:g} V "
         f"random drive   probe: {row['probe']}", size=15, bold=True)
    text(p, 20, 52, f"capacity estimate {row['capacity_total_bps'] / 1e6:.2f} Mbit/s "
         f"counting distortion as noise, {row['capacity_noise_bps'] / 1e6:.2f} Mbit/s "
         f"noise only;  noise {row['noise_rms_codes']:.2f} codes rms, distortion "
         f"{row['dist_rms_codes']:.2f} codes rms; {row['repeats']} repeats")
    f = z["f_hz"][1:] / 1e3
    pick = slice(0, None, 40)
    for y0, title, series, yr in (
            (80, "Gain, dB re low frequency",
             [(z["gain_db"], BLUE, "gain")], (-30, 6)),
            (440, "Signal to noise per frequency, dB",
             [(z["snr_noise_db"], BLUE, "noise only"),
              (z["snr_total_db"], RED, "noise + distortion")], (0, 80))):
        ax = Axes(p, (80, y0 + 20, W - 110, 300), (0, 500), yr)
        text(p, 80, y0 + 12, title, bold=True)
        ax.frame(range(0, 501, 50), np.linspace(*yr, 7), "{:.0f}", "{:.0f}")
        for k, (s, color, name) in enumerate(series):
            ax.line(f[pick], s[1:][pick], color)
            text(p, W - 230, y0 + 40 + 18 * k, name, color)
    text(p, 80, 790, "frequency, kHz")
    taps, t0 = z["taps"], 32
    text(p, 20, 830, "Response to one symbol (share of the main sample), samples "
         "-2..+6: " + "  ".join(f"{taps[t0 + k] / taps[t0]:+.3f}"
                                for k in range(-2, 7)))
    p.end()
    return img


def draw_phase(z, row):
    img, p = sheet(520)
    text(p, 20, 28, f"Where the ADC samples within a symbol, {row['starts']} "
         f"starts, 1 sample per symbol   probe: {row['probe']}", size=15, bold=True)
    taps = z["taps"]
    ax = Axes(p, (80, 60, W - 110, 380), (-3, 4), (-0.25, 1.1))
    ax.frame(range(-3, 5), np.arange(-0.25, 1.11, 0.25), "{:.0f}", "{:.2f}")
    for h in taps:
        ax.line(np.arange(-3, 5), h, BLUE, 1.2)
    share = row["main_tap_share"]
    text(p, 80, 475, f"Sample offset from the symbol. Main sample's share of the "
         f"response: {min(share):.3f} to {max(share):.3f} (1.000 = no smearing).")
    p.end()
    return img


def draw(path):
    z = np.load(path)
    row = json.loads(str(z["row"]))
    fn = {"point": draw_point, "cross": draw_point, "channel": draw_channel,
          "phase": draw_phase}
    out = path[:-4] + ".png"
    fn[row["what"]](z, row).save(out)
    return out


if __name__ == "__main__":
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    for name in sys.argv[1:]:
        print(draw(name))
