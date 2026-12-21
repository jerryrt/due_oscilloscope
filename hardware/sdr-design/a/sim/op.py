exec(open("sim/run.py").read())
for mode in ("rx","tx","reset","idle"):
    dac = "Vd0 DAC0 0 1.65\nVd1 DAC1 0 1.65\nRsrc RF_RX 0 50"
    ctl = """.control
op
print v(x1.vr) v(x1.vm) v(x1.vb) v(filt) v(a1) v(a0) v(det) i(v5) v(x1.v0) v(x1.v2) v(x1.v1) v(x1.iso) v(x1.to_dummy)
print v(x1.tia) v(x1.tib) v(x1.doi) v(x1.poi) v(x1.f2i) v(pwr_en) v(scl)
.endc"""
    o,lo = run("op_"+mode, mode, 13.56e6, dac, [], 0,0, ctl=ctl)
    print(mode, " ".join(l.strip() for l in o.splitlines() if "=" in l and l.strip().startswith(("v(","i("))))
    print("\n".join(l for l in o.splitlines() if "rror" in l or "arn" in l)[:1500])
