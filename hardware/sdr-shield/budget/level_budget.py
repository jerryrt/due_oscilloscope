#!/usr/bin/env python3
"""Receive level budget of the HF SDR shield (docs/sdr-shield.md, section 5).

Arithmetic, not a circuit simulation. The model: a matched 50 ohm input, a
four-phase switch that passes sinc(1/4) of the RF amplitude to each of I and Q,
one amplifier noise at the switch output, a voltage gain, and the ADC. I and Q
together reject the mirror image. Filter loss and the switch resistance's own
noise are left out, so a real board is worse than these figures.

Run: .venv/bin/python hardware/sdr-shield/budget/level_budget.py
"""
import argparse
import math

KT50 = 1.380649e-23 * 290 * 50       # V^2/Hz across a matched 50 ohm input
AREF = 3.27                          # V, docs/hardware.md
ADC_NOISE_CODES = 0.80               # rms, docs/hardware.md, one session *(check)*
ADC_RATE = 45e6 / 86                 # samples/s per channel, two channels
AMP_NOISE = 11e-9                    # V/rtHz, broadband, TI's TLV9062 SPICE model
SWITCH = math.sin(math.pi / 4) / (math.pi / 4)

# Man-made noise above kT, dB: c - d log10(MHz). ITU-R P.372, from memory *(check)*
SITES = {"city": (76.8, 27.7), "residential": (72.5, 27.7),
         "rural": (67.2, 27.7), "quiet rural": (53.6, 28.6)}


def dbm(v2):
    """Mean square volts across 50 ohm, in dBm."""
    return 10 * math.log10(v2 / 50 / 1e-3)


def floor_v2(gain_db, bw, amp=AMP_NOISE, adc_codes=ADC_NOISE_CODES):
    """Noise in `bw`, as mean square volts at the RF input: (source, amp, adc).

    A carrier of mean square V^2 gives I and Q a complex power of 2 V^2 times the
    gain squared; noise of one-sided density e in each channel gives e^2 bw.
    """
    g2 = 10 ** (gain_db / 10)
    e_adc2 = (adc_codes * AREF / 4096) ** 2 / (ADC_RATE / 2)
    k = bw / (2 * SWITCH ** 2)
    return KT50 * bw, amp ** 2 * k, e_adc2 * k / g2


def floor_dbm(gain_db, bw, **kw):
    return dbm(sum(floor_v2(gain_db, bw, **kw)))


def full_scale_dbm(gain_db):
    """The carrier whose I and Q just reach the edges of the ADC's window."""
    peak = AREF / 2 / SWITCH / 10 ** (gain_db / 20)
    return dbm(peak ** 2 / 2)


def site_dbm(site, mhz, bw):
    c, d = SITES[site]
    return dbm(KT50 * bw) + c - d * math.log10(mhz)


def attenuation_needed(tx_dbm, gain_db, headroom_db=10):
    return tx_dbm - (full_scale_dbm(gain_db) - headroom_db)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bw", type=float, default=25e3, help="signal bandwidth, Hz")
    ap.add_argument("--amp", type=float, default=AMP_NOISE * 1e9, help="amplifier noise, nV/rtHz")
    ap.add_argument("--tx", type=float, default=0.0, help="transmit level, dBm")
    a = ap.parse_args()
    amp = a.amp * 1e-9
    print(f"band {a.bw:g} Hz, amplifier {a.amp:g} nV/rtHz, "
          f"thermal floor {dbm(KT50 * a.bw):.1f} dBm")
    print("gain  adc alone  amp alone  all noise  full scale  range  loopback attenuation")
    for g in (30, 40, 50, 60, 70, 80):
        _, am, ad = floor_v2(g, a.bw, amp)
        n, fs = floor_dbm(g, a.bw, amp=amp), full_scale_dbm(g)
        print(f"{g:3d}  {dbm(ad):8.1f}  {dbm(am):9.1f}  {n:9.1f}  {fs:10.1f}  {fs - n:5.1f}"
              f"  {attenuation_needed(a.tx, g):8.1f} dB (10 dB headroom)")
    print("man-made noise in the band, dBm, with a lossless antenna:")
    for s in SITES:
        print(f"  {s:12s}" + "".join(f"  {f:g} MHz {site_dbm(s, f, a.bw):7.1f}"
                                     for f in (1, 7, 13.56, 30)))


if __name__ == "__main__":
    main()
