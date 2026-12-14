# 2nd harmonic of a 4-state commutator against edge-time errors, 6.765 MHz.
import cmath, itertools, math, random
T = 1e9/6.765e6            # ns
def H(on, off, n, s):      # sum_k e^{j s k pi/2} * Fourier coeff n of window k
    tot = 0
    for k in range(4):
        a, b = on[k]/T, off[k]/T
        c = (cmath.exp(-2j*math.pi*n*a)-cmath.exp(-2j*math.pi*n*b))/(2j*math.pi*n)
        tot += cmath.exp(1j*s*k*math.pi/2)*c
    return abs(tot)
def dbc(d, en=(0,0,0,0), dis=(0,0,0,0)):
    # d: delays of the 4 select edges; en/dis: switch enable/disable per channel
    on  = [k*T/4 + d[k] + en[k] for k in range(4)]
    off = [(k+1)*T/4 + d[(k+1)%4] + dis[k] + (T if False else 0) for k in range(4)]
    f = max(H(on,off,1,1), H(on,off,1,-1))
    h = max(H(on,off,n,s) for n in (2,-2) for s in (1,-1))
    return 20*math.log10(h/f+1e-12)
# one rise/fall mismatch m on one select line (edges 0 and 2 differ by m)
for m in (0.1,0.3,0.47,1.0,4.2):
    print("mismatch %.2f ns: H2 %.1f dBc" % (m, dbc((0,0,m,0))))
# corners: select edges tpd 1..5.2 each, switch enable 1..4, disable 1..5.5 each channel
print("flip-flop corners", max(dbc(d) for d in itertools.product((1,5.2),repeat=4)))
w = max(dbc(d,e,f) for d in itertools.product((1,5.2),repeat=4)
        for e in itertools.product((1,4),repeat=4) for f in itertools.product((1,5.5),repeat=4))
print("all corners", w)
print("switch same in all channels, flip-flop corners", max(dbc(d,(e,)*4,(f,)*4)
    for d in itertools.product((1,5.2),repeat=4) for e in (1,4) for f in (1,5.5)))
for m in (0.4,0.6,0.8,1.0):
    w=max(dbc((0,0,m*a,m*b)) for a in (-1,1) for b in (-1,1))
    print("both select lines mismatched %.1f ns: %.1f dBc"%(m,w))
