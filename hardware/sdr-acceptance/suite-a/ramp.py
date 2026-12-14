"""Power sequences for independent shield and Due rails."""
import re
import pytest


def envelope(first,early_off):
    start=0 if first else 1
    stop=3 if early_off else 4
    return f'PWL({start}m 0 {start+1}m 1 {stop}m 1 {stop+1}m 0)'


def scaled(drive,controls):
    lines=[]
    count=0
    for line in re.sub(r'\n[ \t]*\+',' ',drive).splitlines():
        fields=line.split()
        if len(fields)>=4 and fields[0][0].lower() in 'vbieghf':
            if fields[1].lower() in controls:
                if fields[0][0].lower() not in 'vb' or fields[2]!='0':
                    pytest.skip('unsupported powered control ramp')
                pin=fields[1]
                fields[1]=f'raw_{count}'
                lines.append(' '.join(fields))
                line=f'Bramp{count} {pin} 0 V=V(raw_{count})*V(power_due)'
                count+=1
        lines.append(line)
    return '\n'.join(lines)


def sequence(drive,pins,v5,first,early_off):
    text=scaled(drive,{x.lower() for x in pins})
    return f"""{text}
Vdue power_due 0 {envelope(not first,not early_off)}
Vshield power_shield 0 {envelope(first,early_off)}
Erail V5 0 power_shield 0 {v5}"""
