import os, numpy as np, sys
keep = os.remove; os.remove = lambda f: None
exec(open("sim/pr1h.py").read().split('def job')[0])
c = [c for c in C if c[0] == "d2off_hi_railoff_rxhi"][0]
print(job if False else case(c[0], **c[1]))
x = np.loadtxt("sim/_g_" + c[0] + ".dat"); t = x[:, 0]; v = x[:, 1::2]
for k in (np.argmin(v[:, 0]),):
    print("min A0 at", t[k])
for tt in (1e-5, 5e-4, 0.999e-3, 1.0005e-3, 1.001e-3, 1.002e-3, 1.004e-3, 1.008e-3, 1.012e-3, 1.02e-3, 1.1e-3):
    i = np.searchsorted(t, tt); print(f"{tt*1e3:.4f} A0 {v[i,0]:+.3f} swg {v[i,6]:.2f} rail {v[i,7]:.2f}")
keep("sim/_g_" + c[0] + ".dat")
