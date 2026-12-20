"""Power sequences for independent shield and Due rails."""
from functools import lru_cache
import re
import pytest


def envelope(first,early_off):
    start=0 if first else 1
    stop=3 if early_off else 4
    return f'PWL({start}m 0 {start+1}m 1 {stop}m 1 {stop+1}m 0)'


@lru_cache(128)
def scaled(drive,controls):
    """The drive deck is the Due. Ramp *all* its grounded sources upstream
    of any passive distribution, including reset pulls and series resistors.
    Only this restricted topology guarantees no independent back drive.
    """
    lines=[]
    checks=[]
    count=0
    if re.search(r'(?i)\b(?:power_due|power_shield|raw_\d+|bramp\d+)\b',drive):
        pytest.skip('reserved ramp node used by drive')
    for line in re.sub(r'\n[ \t]*\+',' ',drive).splitlines():
        fields=re.split('[;$]',line)[0].split()
        if not fields or fields[0].startswith('*') or fields[0].lower()=='.param':
            lines.append(line)
            continue
        kind=fields[0][0].lower()
        if kind not in 'vrcl' or len(fields)<4:
            pytest.skip(f'unsupported powered drive {fields[0]}')
        if kind=='v':
            if fields[2]!='0':
                pytest.skip('floating powered source')
            pin=fields[1]
            fields[1]=f'raw_{count}'
            lines.append(' '.join(fields))
            line=f'Bramp{count} {pin} 0 V=V(raw_{count})*V(power_due)'
            checks.append(f'abs(V({pin})-V(raw_{count})*V(power_due))')
            count+=1
        lines.append(line)
    if not count:
        pytest.skip('no ramped drive sources')
    return '\n'.join(lines),'+'.join(checks)


def sequence(drive,pins,v5,first,early_off,long=True):
    text,checks=scaled(drive,tuple(x.lower() for x in pins))
    width,gap=(1000,0) if long else (50,100)
    shift=width+gap
    last=3*width if long else 2*shift
    def channel(second,late):
        a=int(second)*shift
        b=last+int(late)*shift
        wave=f'PWL({a}u 0 {a+width}u 1 {b}u 1 {b+width}u 0)'
        expected=f'max(0,min(1,min((time*1e6-{a})/{width},({b+width}-time*1e6)/{width})))'
        return wave,expected
    due,dref=channel(first,early_off)
    rail,rref=channel(not first,not early_off)
    return f"""{text}
Vdue power_due 0 {due}
Vshield power_shield 0 {rail}
Erail V5 0 power_shield 0 {v5}
Bverify bench_check 0 V=abs(V(power_due)-{dref})+abs(V(V5)-{v5}*{rref})+{checks}"""
