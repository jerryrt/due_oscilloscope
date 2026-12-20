"""Generate fixtures/switched: a timing and agreement instrument, not a shield.

Switch commutating mixers both ways, three LC filters, single-pole op-amps,
RC baseband ladders. A few hundred elements with real-sized settling times.
"""
from pathlib import Path

here = Path(__file__).resolve().parent / 'switched'
params = {}
rows = []


def p(name, value, tol=0.01, tc=100):
    params[name] = value
    rows.append(f'{name.upper()},none,{name},{value:.6g},{value*(1-tol):.6g},{value*(1+tol):.6g},{tc},0,0,0')
    return '{' + name + '}'


body = []
add = body.append


def lc(tag, a, b, l, c):
    """Three section low pass between nodes a and b."""
    n1, n2 = f'{tag}a', f'{tag}b'
    add(f'L{tag}1 {a} {n1} {p(tag+"l1", l, .05, 200)}')
    add(f'C{tag}1 {n1} 0 {p(tag+"c1", c, .05, 60)}')
    add(f'L{tag}2 {n1} {n2} {p(tag+"l2", l, .05, 200)}')
    add(f'C{tag}2 {n2} 0 {p(tag+"c2", c, .05, 60)}')
    add(f'L{tag}3 {n2} {b} {p(tag+"l3", l/2, .05, 200)}')
    add(f'R{tag}d {b} 0 100k')


# Receive: a high pass, then the chosen low pass into FILT.
add('Crxin RF_RX rxh 1n')
add('Lrxh rxh 0 ' + p('lrxh', 4.7e-6, .05, 200))
for n, (name, l, c) in enumerate([('lo', 560e-9, 220e-12), ('hi', 270e-9, 110e-12), ('ba', 820e-9, 330e-12)]):
    add(f'Rji{name} rxh {name}i {{jumper=={n} ? 0.05 : 1e8}}')
    lc(name, f'{name}i', f'{name}o', l, c)
    add(f'Rjo{name} {name}o FILT {{jumper=={n} ? 0.05 : 1e8}}')
add('Rfilt FILT 0 ' + p('rfilt', 50))
add('Elna lna 0 FILT 0 4')
add('Rlna lna mix ' + p('rsw', 47))
# Four phase sampling mixer.
for k in range(4):
    add(f'S{k} mix h{k} CLK{k} 0 swm')
    add(f'Chold{k} h{k} 0 {p(f"ch{k}", 4.7e-9, .05, 100)}')
    add(f'Rhold{k} h{k} 0 100k')
add('.model swm SW(Vt=1.65 Vh=0 Ron=8 Roff=1e8)')
# Difference amplifier with one pole, gain switched by GAIN, then an RC ladder.
for ch, hp, hn, pin in [('i', 0, 2, 'A1'), ('q', 1, 3, 'A0')]:
    add(f'Ed{ch} d{ch} 0 h{hp} h{hn} 1')
    add(f'Rg{ch} d{ch} g{ch} {p("rg"+ch, 1000)}')
    add(f'Rf{ch}lo g{ch} 0 {p("rl"+ch, 1000)}')
    add(f'Sg{ch} g{ch} gg{ch} GAIN 0 swg')
    add(f'Rgg{ch} gg{ch} 0 1meg')
    add(f'Eop{ch} o{ch} 0 d{ch} 0 {{(V(x) > 0) * 0 + 1}}' if False else f'Eop{ch} o{ch} 0 d{ch} 0 1')
    add(f'Ea{ch} a{ch}0 0 value={{V(o{ch})*1}}' if False else f'Ea{ch} a{ch}0 0 o{ch} 0 8')
    node = f'a{ch}0'
    for s in range(12):
        nxt = f'a{ch}{s+1}'
        add(f'Rl{ch}{s} {node} {nxt} {p(f"rl{ch}{s}", 100)}')
        add(f'Cl{ch}{s} {nxt} 0 {p(f"cl{ch}{s}", 220e-12, .05, 30)}')
        node = nxt
    add(f'Eb{ch} b{ch} 0 {node} 0 1')
    add(f'Ro{ch} b{ch} {pin} {p("ro"+ch, 100)}')
    add(f'Bbias{ch} {pin}b 0 V=1.65' if False else f'Vbias{ch} vb{ch} 0 1.65')
    add(f'Rbias{ch} vb{ch} {pin} 10k')
    add(f'Dc{ch}p {pin} vcc dclamp')
    add(f'Dc{ch}n 0 {pin} dclamp')
add('.model swg SW(Vt=1.65 Vh=0 Ron=10 Roff=1e9)')
add('.model dclamp D(IS=1e-14 CJO=4p)')
add('Vcc vcc 0 3.6')
# Transmit: DAC low pass, commutating switches, LC low pass.
for ch, dac in [('i', 'DAC0'), ('q', 'DAC1')]:
    add(f'Rt{ch}1 {dac} t{ch}1 {p("rt1"+ch, 5600)}')
    add(f'Ct{ch}1 t{ch}1 0 {p("ct1"+ch, 47e-12, .05, 30)}')
    add(f'Et{ch}p t{ch}p t{ch}ref t{ch}1 0 1')
    add(f'Vt{ch}ref t{ch}ref 0 0')
    add(f'Et{ch}n t{ch}n 0 value={{3.3-V(t{ch}1)}}')
for k, node in enumerate(['tip', 'tqp', 'tin', 'tqn']):
    add(f'St{k} {node} tsum CLK{k} 0 swm')
add('Ctb tsum tac 100n')
add('Rtb tac 0 ' + p('rtb', 10000))
add('Edrv drv 0 tac 0 1.6')
add('Rsdrv drv txi ' + p('rsdrv', 50))
lc('tx', 'txi', 'txo', 450e-9, 160e-12)
add('Rtxsw txo RF_TX {TXEN_R}')
add('Rtxg RF_TX 0 1meg')
for pin in ('DAC0', 'DAC1'):
    add(f'Rin{pin} {pin} 0 100k')
add('Rsup V5 0 ' + p('rsup', 100))
# Decoupling and bias strings: elements a real board carries.
for k in range(30):
    add(f'Rdec{k} V5 dec{k} {p(f"rdec{k}", 10)}')
    add(f'Cdec{k} dec{k} 0 100n')

text = '\n'.join(body).replace('{TXEN_R}', '1')
head = '\n'.join(f'.param {k}={v:.6g}' for k, v in params.items())
circuit = f"""* switched mixer instrument, not a shield
{head}
.subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND TXEN GAIN CLK0 CLK1 CLK2 CLK3 jumper=0
{text}
.ends sdr
"""
(here / 'circuit.cir').write_text(circuit)
noise = f"""* linear equivalent for .noise
{head}
.param carrier=13.56e6
.subckt sdr_noise RF_RX A1 A0 V5 GND TXEN GAIN CLK0 CLK1 CLK2 CLK3 jumper=0
Rin RF_RX 0 50
Ei A1 0 RF_RX 0 31.6
Eq A0 0 RF_RX 0 31.6
Rsup V5 0 100
Rg GAIN 0 1meg
.ends sdr_noise
"""
# Every varied parameter must exist in both decks.
(here / 'noise.cir').write_text(noise)
(here / 'parts.csv').write_text('ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock\n' + '\n'.join(rows) + '\n')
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
    for net in "TXEN GAIN CLK0 CLK1 CLK2 CLK3".split():
        print(f"Rpu{net} {net} due33 100k")
else:
    print(f"Vtxen TXEN 0 {3.3 if a.mode == 'tx' else 0}")
    print(f"Vgain GAIN 0 {3.3 if a.gain == 'high' else 0}")
    for k in range(4):
        if a.mode == "idle":
            print(f"Vclk{k} CLK{k} 0 0")
        else:
            print(f"Vclk{k} CLK{k} 0 PULSE(0 3.3 {k * T / 4:.12g} 1n 1n {T / 4 - 1e-9:.12g} {T:.12g})")
if a.mode in ("idle", "rx"):
    print("* dac_idle DAC0=1.65 DAC1=1.65")
''')
(here / 'header.csv').write_text('net,due_pin,header_pad,direction\n' + ''.join(
    f'{n},D{22+i},unused,out\n' for i, n in enumerate('TXEN GAIN CLK0 CLK1 CLK2 CLK3'.split())))
(here / 'design.json').write_text('{"tx_amplitude_v": 0.6, "antenna_ports": 2, "filter_13p56": "HIGH"}\n')
(here / 'clocks.csv').write_text('net,ref,freq_hz,rated_min_hz,rated_max_hz,source\n' + ''.join(
    f'{n},U1,{29700000 if n.startswith("CLK") else 0},0,100000000,synthetic\n'
    for n in 'TXEN GAIN CLK0 CLK1 CLK2 CLK3'.split()))
price = sum(0 for r in rows)
(here / 'cost.csv').write_text('item,usd_board_5,usd_board_20,source\n' + ''.join(
    f'{k},{1 if k != "parts" else 0},{1 if k != "parts" else 0},synthetic\n'
    for k in 'parts part_type_fees assembly setup bare_board connectors'.split()))
(here / 'models' / 'README.md').write_text('Synthetic switches, sources and diodes. Not a shield.\n')
print(len(body), 'elements,', len(rows), 'varying values')
