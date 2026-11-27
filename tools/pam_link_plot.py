#!/usr/bin/env python3
"""The eye of every rate of a live PAM ladder, on one sheet.

    QT_QPA_PLATFORM=offscreen .venv-gui/bin/python tools/pam_link_plot.py DIR [PAM]

Reads DIR/rows.jsonl and the `_eye.npz` each row names, and writes
DIR/eyes_pam<N>.png, PAM given or the first row's. Each panel is the receiver's own view: every kept real
sample at its place in a two-symbol window on the recovered clock, as a
density (log), with the bit error rate the checker counted.
"""
import json
import os
import sys

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen

PW, PH, COLS = 470, 330, 4
TB, CB = 360, 240                       # density bins: time, code


def density(t, y, span, lo, hi):
    h, _, _ = np.histogram2d(t, y, bins=(TB, CB), range=((-14, span - 14), (lo, hi)))
    v = np.log1p(h.T[::-1])             # codes up
    v = (255 * (1 - v / max(v.max(), 1e-9))).astype(np.uint8)
    rgb = np.dstack([v, v, np.minimum(255, v.astype(int) + 40).astype(np.uint8)])
    rgb = np.ascontiguousarray(rgb)
    img = QImage(rgb.data, TB, CB, 3 * TB, QImage.Format_RGB888)
    return img.copy()


def text(p, x, y, s, size=10, bold=False, color="#111111"):
    f = QFont("DejaVu Sans", size)
    f.setBold(bold)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QPointF(x, y), s)


def main(d):
    rows = [json.loads(x) for x in open(os.path.join(d, "rows.jsonl"), encoding="utf-8")]
    pam = int(sys.argv[2]) if len(sys.argv) > 2 else None
    rows = [r for r in rows if r.get("eye") and not r["not_usable"]
            and (pam is None or r["pam"] == pam)]
    rows.sort(key=lambda r: r["symbol_hz"])
    nrow = -(-len(rows) // COLS)
    img = QImage(COLS * PW + 20, nrow * PH + 70, QImage.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    r0 = rows[0]
    text(p, 20, 28, f"Live PAM{r0['pam']}, {r0['link']}, PRBS{r0['prbs']}: the eye the "
         "receiver decodes from, per symbol rate", 14, True)
    text(p, 20, 50, "Every kept real sample at its place on the recovered clock "
         "(two symbols, 0 = symbol change), density on a log scale; nothing "
         "averaged, no equalizer. BER from the PRBS checker.", 10)
    for i, r in enumerate(rows):
        z = np.load(os.path.join(d, r["eye"]))
        x0, y0 = 20 + (i % COLS) * PW, 70 + (i // COLS) * PH
        lo, hi = float(z["y"].min()) - 40, float(z["y"].max()) + 40
        span = 2 * r["rc_dac"]
        rect = QRectF(x0 + 45, y0 + 26, PW - 65, PH - 70)
        p.drawImage(rect, density(z["t"], z["y"], span, lo, hi))
        p.setPen(QPen(QColor("#888888"), 1, Qt.DotLine))
        for tick in (0, r["rc_dac"]):
            x = rect.left() + (tick + 14) / span * rect.width()
            p.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        p.setPen(QPen(QColor("#111111"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(rect)
        ns = r["rc_dac"] * 1000 / 45
        for k, tick in enumerate((-14, span / 2 - 14, span - 14)):
            x = rect.left() + (tick + 14) / span * rect.width()
            text(p, x - 14, rect.bottom() + 14, f"{tick * 1000 / 45:.0f}", 8)
        for v in (lo + 40, hi - 40):
            yy = rect.bottom() - (v - lo) / (hi - lo) * rect.height()
            text(p, x0 + 2, yy + 4, f"{v * 3.3 / 4095:.2f}V", 8)
        res = r["result"]
        ber = ("0" if res["errors"] == 0 else f"{res['ber']:.1e}")
        col = "#1e8449" if res["errors"] == 0 else ("#b9770e" if res["ber"] < 1e-2 else "#c0392b")
        text(p, x0 + 45, y0 + 18, f"{r['symbol_hz'] / 1e3:.0f} ksym/s  {r['raw_bps'] / 1e6:.2f} Mb/s"
             f"  ({ns:.0f} ns)", 10, True)
        text(p, x0 + 45, rect.bottom() + 30, f"BER {ber} of {res['checked']:.2e} bits, "
             f"ADC RC {r['rc_adc']}", 9, True, col)
    p.end()
    out = os.path.join(d, f"eyes_pam{r0['pam']}.png")
    img.save(out)
    print(out)


if __name__ == "__main__":
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    main(sys.argv[1])
