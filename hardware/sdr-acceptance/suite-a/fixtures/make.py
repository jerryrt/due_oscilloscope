from pathlib import Path
import shutil,math,os
def make(name,body,extra='',amplitude=.6):
    root=Path(name)
    shutil.copytree(Path(__file__).resolve().parents[2]/'stand-in',root,dirs_exist_ok=True)
    (root/'parts.csv').write_text((root/'parts.csv').read_text().splitlines()[0]+'\nU1,fake,,,,,,0,0,10\n')
    (root/'drive.py').write_text((root/'drive.py').read_text()+'\nprint(f".param fc={a.carrier}")\n'+extra+'\n')
    (root/'design.json').write_text((root/'design.json').read_text().replace('0.6',str(amplitude)))
    (root/'circuit.cir').write_text('''.subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND TXEN GAIN jumper=0
Rin RF_RX GND 50
Rsup V5 GND 1k
'''+body+'\n.ends sdr\n')
    return root
if __name__=='__main__':
    make('trap',f'''R0 DAC0 GND 100k
R1 DAC1 GND 100k
R2 DAC0 x 1000
L1 x y 10
C1 y GND {1/(10*(2*math.pi*100500)**2)}''')
    for label,hz,v in [('quiet',9500,.006),('loud',10500,.00323)]:
        make(label,f'Vspur RF_TX GND SIN(0 {v} {hz})')
    make('clock','R1 TXEN GND 1meg')
    p=Path('clock/drive.py')
    p.write_text(p.read_text().replace('round(a.carrier / 1000) * 1000','round(a.carrier / 1000) * 1000 + (3000 if a.gain=="high" and a.carrier==6766000 else 0)').replace('print(f"Vtxen','print("Vtxen TXEN 0 PULSE(0 3.3 0 1n 1n 249n 500n)") if a.mode=="tx" else print(f"Vtxen'))
