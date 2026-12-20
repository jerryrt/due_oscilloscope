"""Write the switch-mixer timing and oracle delivery. It is no design.

Three 5th order LC filters behind jumpers, a four-switch sampling mixer
clocked by pulse sources, linear op-amp macromodels and enough rail parts to
reach a few hundred elements.
"""
from pathlib import Path

here = Path(__file__).parent
params = dict(rsw=5.0, csamp=4.7e-9, rf=3160.0, cfb=100e-12)
filt = dict(LOW=(1.2e-6, 330e-12, 560e-12), HIGH=(0.56e-6, 150e-12, 270e-12),
            BASE=(1.8e-6, 390e-12, 680e-12))


def body(noise=False):
    L = ['.param ' + ' '.join(f'{k}={v:.17g}' for k, v in params.items())]
    L.append('.model sw SW(vt=1.65 vh=0 ron={rsw} roff=10meg)')
    return L


def filters():
    L = []
    for n, (name, (l, c1, c2)) in enumerate(filt.items()):
        p = name.lower()
        L += [f"Rja{p} RF_RX {p}a r='jumper=={n} ? 0.05 : 100meg'",
              f"C{p}1 {p}a 0 {c1}", f"L{p}1 {p}a {p}b {l}",
              f"C{p}2 {p}b 0 {c2}", f"L{p}2 {p}b {p}c {l}",
              f"C{p}3 {p}c 0 {c1}", f"Rjb{p} {p}c FILT r='jumper=={n} ? 0.05 : 100meg'"]
    L.append('Rterm FILT 0 1k')
    return L


def amp(name, plus, minus, out):
    # 100 dB, 100 MHz gain-bandwidth, 50 ohm output
    return [f'E{name}1 {name}a 0 {plus} {minus} 100k', f'R{name}1 {name}a {name}b 1k',
            f'C{name}1 {name}b 0 159n', f'E{name}2 {name}c 0 {name}b 0 1',
            f'R{name}2 {name}c {out} 50']


def rails():
    L = ['Rsup V5 0 500']
    node = 'V5'
    for k in range(60):
        L += [f'Rdec{k} {node} dec{k} 1', f'Cdec{k} dec{k} 0 100n', f'Rbl{k} dec{k} 0 100k']
        node = f'dec{k}'
    return L


def receive():
    L = ['Cin FILT min 100n', 'Rmix min mix 50']
    for k in range(4):
        L += [f'S{k} mix h{k} P{k} 0 sw', f'Ch{k} h{k} 0 {{csamp}}']
    for pin, a, b in (('A1', 0, 2), ('A0', 1, 3)):
        p = pin.lower()
        L += [f'Vbias{p} bias{p} 0 1.65',
              f'Rg1{p} h{a} n{p} 100', f'Rg2{p} h{b} m{p} 100',
              f"Rfa{p} n{p} o{p} {{rf}}", f'Cfa{p} n{p} o{p} {{cfb}}',
              f"Rfb{p} m{p} bias{p} {{rf}}", f'Cfb{p} m{p} bias{p} {{cfb}}']
        L += amp(p, f'm{p}', f'n{p}', f'o{p}')
        L += [f'Ro{p} o{p} {pin} 330', f'Co{p} {pin} 0 220p']
    return L


ports = 'RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND P0 P1 P2 P3 GAIN'
circuit = ['* switch mixer fixture, no design', '.param jumper=0',
           f'.subckt sdr {ports}', *body(), *filters(), *receive(), *rails(),
           'Rtx RF_TX 0 1meg', 'Rd0 DAC0 0 10k', 'Rd1 DAC1 0 10k', 'Rgain GAIN 0 100k',
           '.ends sdr']
(here / 'circuit.cir').write_text('\n'.join(circuit) + '\n')
noise = ['* placeholder: the fixture is for the transient comparison', '.param jumper=0 carrier=13.56meg',
         '.subckt sdr_noise RF_RX A1 A0 V5 GND P0 P1 P2 P3 GAIN', *body()[:1], 'Rin RF_RX 0 50',
         'Ei a 0 RF_RX 0 31.6', 'Ri a A1 1k', 'Rq a A0 1k', 'Rsup V5 0 500', '.ends sdr_noise']
(here / 'noise.cir').write_text('\n'.join(noise) + '\n')

(here / 'drive.py').write_text('''#!/usr/bin/env python3
import argparse

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=("rx", "tx", "idle", "reset"), required=True)
p.add_argument("--carrier", type=float, required=True)
p.add_argument("--gain", choices=("low", "high"), required=True)
p.add_argument("--jumper", choices=("LOW", "HIGH", "BASE"))
a = p.parse_args()

jumper = a.jumper or ("LOW" if a.carrier < 14.35e6 else "HIGH")
lo = round(a.carrier / 1000) * 1000
T = 1 / lo
print(f"* lo_hz {lo}")
print(f".param jumper={dict(LOW=0, HIGH=1, BASE=2)[jumper]}")
if a.mode == "reset":
    print("Vpu due33 0 3.3")
    for n in ("P0", "P1", "P2", "P3", "GAIN"):
        print(f"R{n} {n} due33 100k")
else:
    edge = 1e-9
    for k in range(4):
        print(f"Vp{k} P{k} 0 PULSE(0 3.3 {k * T / 4:.17g} {edge} {edge} {T / 4 - edge:.17g} {T:.17g})")
    print(f"Vgain GAIN 0 {3.3 if a.gain == 'high' else 0}")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
''')
(here / 'design.json').write_text('{"antenna_ports": 2, "tx_amplitude_v": 0.5, "filter_13p56": "LOW"}\n')
(here / 'header.csv').write_text('net,due_pin,header_pad,direction\n' + ''.join(
    f'{n},D{i},X.{i},out\n' for i, n in enumerate(('P0', 'P1', 'P2', 'P3', 'GAIN'))))
(here / 'parts.csv').write_text('ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock\n'
    'R1,a,rsw,5,3,8,0,0,0,0\nC1,b,csamp,4.7e-9,4.465e-9,4.935e-9,100,0,0,0\n'
    'R2,c,rf,3160,3128,3192,100,0,0,0\nC2,d,cfb,100e-12,95e-12,105e-12,100,0,0,0\n')
(here / 'cost.csv').write_text('item,usd_board_5,usd_board_20,source\n' + ''.join(
    f'{i},0,0,fixture\n' for i in 'parts part_type_fees assembly setup bare_board connectors'.split()))
(here / 'clocks.csv').write_text('net,ref,freq_hz,rated_min_hz,rated_max_hz,source\n' + ''.join(
    f'{n},U1,{29700000 if n != "GAIN" else 0},0,100000000,fixture\n' for n in ('P0', 'P1', 'P2', 'P3', 'GAIN')))
(here / 'models/README.md').write_text('Fixture models only.\n')
