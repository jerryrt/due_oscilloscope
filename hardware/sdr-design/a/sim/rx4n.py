# RX-4 nominal on delivery/noise.cir (high gain, 25 C, 5 V), three carriers
exec(open("sim/rx4b.py").read().split('# figure name')[0])
for fc in FC:
    g = gains((fc, "high", {}, 5, 25, "n"))
    print("RX-4 %g MHz nominal: %.2f dBm per 25 kHz" % (fc / 1e6, noisedbm((fc, {}, 5, 25, g["G30"], g["G100"], "nn"))), flush=True)
