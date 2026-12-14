from measure import *
from test_limits import test_receive_gain,full_scale
from test_rx import noise,response
def mixer(spur=0):
    return f'''Vspur spur GND sin(0 {spur} 200meg)
Bi ni GND V=2*V(RF_RX)*cos(2*pi*fc*time)*(V(GAIN)>1.65 ? 1000 : 31.62278)
Bq nq GND V=-2*V(RF_RX)*sin(2*pi*fc*time)*(V(GAIN)>1.65 ? 1000 : 31.62278)
Ri ni mi 1k
Ci mi GND 318p
Eq z GND mq GND 1
Ei y GND mi GND 1
Rq nq mq 1k
Cq mq GND 318p
Ri2 y ii 1k
Ci2 ii GND 318p
Rq2 z qq 1k
Cq2 qq GND 318p
Bo A1 GND V=1.65+V(ii)+V(spur)
Bp A0 GND V=1.65+V(qq)'''
def noise_net(hz):
    return f'''.subckt sdr_noise RF_RX A1 A0 V5 GND TXEN GAIN jumper=0
Rin RF_RX GND 50
En n GND RF_RX GND 1000
R1 n x 1k
C1 x GND 318p
E2 y GND x GND 1
R2 y z 1k
C2 z GND 318p
Rnoise GND l 8
Lnoise l t {1/(1e-12*(2*np.pi*hz)**2)}
Cnoise t GND 1p
E3 A1 z t GND 100
E4 A0 GND z GND 1
.ends sdr_noise
'''
if __name__=='__main__':
    root=make('mix',mixer(0))
    (root/'noise.cir').write_text(noise_net(1020500))
    d=design('mix')
    for s in (1,2):
        u=unit(d,s=s)
        c=6765000
        g='high'
        print('RX4',noise(u,c,g))
    src='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    f,y=d.simulate(NOM,u.drive('rx',c,g),src,'noise v(a1) Vsig lin 20001 1019500 1021500\nsetplot noise1','onoise_spectrum',noise=c)
    v=np.sqrt(np.trapezoid(y*y,f))
    print('alias alone V rms',v,'dBm using gain 1000',10*np.log10((v/1000)**2/200)+30)
