# RX-6 by the periodic solve, nominal: tone at +/-offset from the LO re 10 kHz, at the pins
exec(open("sim/sy23.py").read().split('if __name__')[0])
for fc in (6.765e6, 13.56e6, 29.7e6):
    for gain in ("low", "high"):
        ref = max(abs(v) for s in rx(NOM, fc, gain, 10e3) for v in s); o = []
        for f in (400e3, 1e6, 5e6):
            o.append(db(max(abs(v) for s in rx(NOM, fc, gain, f) for v in s) / ref))
        print(f"RX-6 {fc/1e6:g} {gain}: 400 kHz {o[0]:.1f}, 1 MHz {o[1]:.1f}, 5 MHz {o[2]:.1f} dB", flush=True)
