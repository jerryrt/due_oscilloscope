# RX-5 output stage with the clamp: A1's chain only (the review's single.py), pass threshold 1.0 V (top),
# 100 kHz quadrature at the last filters, predicted 1.6 V peak; V5 and the clamp feed resistor varied.
import subprocess, numpy as np
from multiprocessing import Pool
t = open("delivery/circuit.cir").read()
def cut(a, b): return t[t.index(a):t.index(b)]
nsw = cut(".subckt nsw", ".model mnsw")
s = "* output only\n" + t[:t.index(".subckt sdr")] + cut("Rpe ", "Rpo ") + cut("Xqdrv ", "Crl ") + cut(".model dbat", ".ends sdr") + t[t.index(".subckt opa"):]
pass
body = (cut("R1bi ", "Cnqa ") + cut("R1bq ", "Rai ")).replace("A1 nsw", "A1 only")
s += "V5 V5 0 {V5}\nVdue d 0 3.3\nRdr d PWR_EN 50\nXqdet od swg DET nsw\nCad DET 0 2.2n\nRod od 0 48k\nV1 f1i 0 sin(1.65 AMP 100k)\nV2 f1q 0 sin(1.65 AMP 100k 0 0 90)\nVrail vr 0 3.3\n" + body
s += nsw.replace("nsw", "only") + ".model monly NMOS(LEVEL=1 VTO={VTH} KP=1 RD=0.3)\n.temp 25\n.control\ntran 5n 300u 100u 5n\nlinearize v(a1) v(swg)\nwrdata _{TAG}.dat v(a1) v(swg)\n.endc\n.end\n"
def job(a):
    v5, rgf, vth = a; tag = f"g{int(v5*100)}_{int(rgf)}_{int(vth*100)}"; amp = 0.1
    for k in range(2):
        n = s.replace("{V5}", str(v5)).replace("AMP", str(amp)).replace("{VTH}", str(vth)).replace("{TAG}", tag).replace(".param r_rgf=4700", f".param r_rgf={rgf}")
        open(f"sim/s13/_{tag}.cir", "w").write(n)
        subprocess.run(["ngspice", "-b", f"_{tag}.cir"], cwd="sim/s13", capture_output=True, timeout=200)
        x, y, _, g = np.loadtxt(f"sim/s13/_{tag}.dat").T
        z = np.stack([np.ones_like(x), np.sin(2*np.pi*1e5*x), np.cos(2*np.pi*1e5*x)]).T
        f = np.linalg.lstsq(z, y, rcond=None)[0]; h = np.linalg.norm(f[1:])
        out = (v5, rgf, vth, 20*np.log10(h/amp), 20*np.log10(np.std(y - z@f)*2**.5/h), y.max(), g.min(), g.max())
        amp *= 1.6/h
    return "V5 %.2f Rgf %g vth %.2f: gain %.2f dB residue %.2f dBc pin max %.3f gate %.3f..%.3f" % out
if __name__ == "__main__":
    J = [(v, r, 1.0) for r in (4700, 1500, 680, 330) for v in (4.5, 5.25)]
    with Pool(4) as p:
        for o in p.imap(job, J): print(o, flush=True)
