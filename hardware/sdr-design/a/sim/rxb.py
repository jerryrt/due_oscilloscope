exec(open("sim/rx1.py").read().split('if __name__')[0])
from multiprocessing import Pool
import sys
def job(a):
    fc, gain, off = a
    T = 100e-6 + 3/abs(off) if abs(off) > 20e3 else 100e-6 + 2/abs(off)
    try:
        r = rx(fc, gain, off=off, T=T, tag=f"b{int(fc/1e3)}{gain}{int(off/1e3)}")
        return "fc %g %s off %g: GI %.2f GQ %.2f dB  A1 %.2f..%.2f (%.0fs)" % (fc/1e6, gain, off/1e3, 20*math.log10(r[0]), 20*math.log10(r[1]), r[4], r[3], r[2])
    except Exception as e:
        return f"{a} FAIL {str(e)[-400:]}"
if __name__ == "__main__":
    jobs = [(fc, g, off) for fc in (6.765e6, 13.56e6, 29.7e6) for g, off in (("high", 30e3), ("low", 30e3), ("low", 100e3))]
    with Pool(8) as p:
        for o in p.imap(job, jobs): print(o, flush=True)
