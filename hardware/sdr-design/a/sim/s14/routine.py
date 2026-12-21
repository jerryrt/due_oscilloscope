# The interface's ten PR-1 routine cases, nominal values, 25 C, 13.56 MHz +10 dBm; 50 us ramps 100 us apart, up and
# down; each with the Due's diodes (current) and with 1 Mohm (pin voltages). usage: routine.py NPROC OUT NAME...
import sys, re
from multiprocessing import Pool
h = open("sim/pr1h.py").read().split('M = ("reset"')[0]
def sub(a, b):
    global h; assert a in h, a; h = h.replace(a, b)
sub('timeout=500', 'timeout=4800')
sub('Vclk0 clk0 0 0\\nVclk1 clk1 0 0\\n', '{CLK}\\n')
sub('method=gear\\n', 'method=gear klu interp\\n')
# transmit: the DACs swing by the stated amplitude (0.9 V peak, quadrature, 10 kHz) about 1.65 V
sub('n += f"Bs{p} s{p} 0 V=V(due)*{level:.4f}\\n', 'wave = f"+{0.9/3.3:.4f}*sin(62831.853*time+{1.5707963 if p == \'DAC1\' else 0})" if mode == "tx" and p.startswith("DAC") else ""; base_ = 0.5 if wave else level; n += f"Bs{p} s{p} 0 V=V(due)*({base_:.4f}{wave})\\n')
exec(h)
o = subprocess.run(["python3","delivery/drive.py","--mode","rx","--carrier","13.56e6","--gain","high"],capture_output=True,text=True,check=True).stdout
RUNCLK = "\n".join(l for l in o.splitlines() if l.startswith(("Vclk0","Vclk1")))
OFFCLK = "Vclk0 clk0 0 0\nVclk1 clk1 0 0"
def pair(first, second):   # amplitudes and their sources: first rises 0..50 and falls last
    def w(v, up_, dn_): return pwl([(0,0),(up_*1e-6+1e-9,0),((up_+50)*1e-6,v),(dn_*1e-6,v),((dn_+50)*1e-6,0)])
    return w(first, 0, 450), w(second, 150, 300)
C = {}
for m in ("off", "reset", "rxlo", "rxhi", "tx"):
    for d, tag in ((True, "i"), (False, "v")):
        if m == "off":
            C[f"{tag}_off"] = dict(v5="0", due="0", mode="rxhi", tstop=200e-6, diodes=d); continue
        v5, due = pair(5.0, 3.3); C[f"{tag}_{m}_v5first"] = dict(v5=v5, due=due, mode=m, tstop=530e-6, diodes=d)
        due, v5 = pair(3.3, 5.0); C[f"{tag}_{m}_duefirst"] = dict(v5=v5, due=due, mode=m, tstop=530e-6, diodes=d)
def job(n):
    global CLK
    CLK = OFFCLK if n.split("_")[1] in ("off", "reset") else RUNCLK
    return re.sub(r"FILT clamp.*?controls", "controls", case("r14_" + n, rf=2.0, step=5e-9, **C[n]))
if __name__ == "__main__":
    out = open(sys.argv[2], "a")
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, sys.argv[3:]): out.write(o + "\n"); out.flush()
