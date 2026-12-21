# RX gain at 29.7 MHz with the four mixer channels alike (delays common to all channels)
exec(open("sim/leg.py").read().split('for R in')[0])
for a, b in ((1e-9, 5.5e-9), (4e-9, 1e-9), (1e-9, 1e-9), (4e-9, 5.5e-9)):
    for ron, ca in ((5, 15e-12), (15, 22e-12)):
        o = {"ron": ron, "cio_a": ca, **{f"ten_r{k}": a for k in range(4)}, **{f"tdis_r{k}": b for k in range(4)}}
        print("common ten %g tdis %g ron %g: %+.2f..%+.2f dB" % (a * 1e9, b * 1e9, ron, *span(29.7e6, o)), flush=True)
