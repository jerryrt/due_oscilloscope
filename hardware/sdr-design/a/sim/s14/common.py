# step 14 PR-1 harness pieces: pr1s's split thresholds on the current circuit; unused filters cut for speed
src = open("sim/s13/pr1s.py").read().split('if __name__')[0]
exec(src)
base = open("sim/_s13.cir").read()
def trimcir(t):   # jumper = LOW: the BASE and HIGH filters are not connected to anything
    a, b = t.index("Rj1bs "), t.index("Rj1l "); t = t[:a] + t[b:]
    a, b = t.index("Rj1h "), t.index("Rtie RF_RX"); return t[:a] + t[b:]
