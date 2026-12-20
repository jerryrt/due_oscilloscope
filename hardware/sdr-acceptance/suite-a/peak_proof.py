"""Run with timeout 30 python3 -B peak_proof.py."""
import os
from core import Design, ROOT, TX, termination
from frequency import admittance

def probe(name):
    os.environ['SDR_DESIGN']=str(ROOT/'fixtures'/name)
    d=Design()
    drive=d.drive('tx',TX[0],'low')
    src='Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65\n'+termination(d,'tx')
    g,c=admittance(d,dict(temp=25,supply=5,params={}),drive,src)
    print(name,g[1:],c[1:])
    return g,c

if __name__=='__main__':
    g,c=probe('parallel5000_50')
    assert min(g[0])==min(c[0])==0
    g,c=probe('peak')
    assert min(g[0])<0 and abs(g[2]-249550)<1 and abs(g[1]-200.0005e-6)<1e-12
