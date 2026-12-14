import argparse
p = argparse.ArgumentParser()
for a in ("--mode","--carrier","--gain","--jumper"): p.add_argument(a)
a = p.parse_args(); f = float(a.carrier)
print(f".param jumper={int(a.jumper=='HIGH')}")
print(f"* lo_hz {round(f/1000)*1000}")
if a.mode == "reset":
    print("Vpu due33 0 3.3\n" + "\n".join(f"Rpu{n} {n} due33 100k" for n in ("LOI", "LOQ", "TXEN", "GAIN")))
    print("* (ideal reference: gate forced by the test)")
else:
    print(f"Vloi LOI 0 SIN(0 1 {f} 0 0 90)\nVloq LOQ 0 SIN(0 1 {f})")
    print(f"Vtxen TXEN 0 {0 if a.mode=='tx' else 3.3}\nVgain GAIN 0 {3.3 if a.gain=='high' else 0}")
if a.mode == "idle": print("* dac_idle DAC0=1.65 DAC1=1.65")
