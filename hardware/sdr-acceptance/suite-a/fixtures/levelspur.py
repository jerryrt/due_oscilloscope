from measure import *
from signals import tx
from transmit import images
# An analyzer fixture with exact, isolated source frequencies. Every tone is on the 5 kHz grid.
c=6765000
wanted=c+30000
checks=[c,c-30000,c+530000]
assert checks[-1] in images(c,30000)
lines=[(wanted,.22),(wanted+5000,-.2)]
for hz in checks:
    lines.extend([(hz,.004),(hz+5000,.008)])
body='\n'.join(f'V{k} {("RF_TX" if not k else "n"+str(k))} {("GND" if k==len(lines)-1 else "n"+str(k+1))} SIN(0 {v} {hz})' for k,(hz,v) in enumerate(lines))
make('levelspur',body)
d=design('levelspur')
for s in (1,2):
    for w in windows(s):
        rec,lo,ma=tx(unit(d,c,s,w),c,30000)
        def box(hz):
            return abs(2*np.mean(rec.v*np.exp(-2j*np.pi*hz*rec.t)))
        print('step',2/s,'window',w)
        print('wanted suite dBm',10+20*np.log10(abs(rec.line(wanted))),'coherent dBm',10+20*np.log10(box(wanted)))
        for hz in checks:
            print(hz,'suite ratio',abs(rec.line(hz)/rec.line(wanted)),'coherent fit',box(hz)/box(wanted))
