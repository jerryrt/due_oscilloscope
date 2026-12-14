"""Recognize the reset pull-up network without assuming component names."""
import re


def check_reset(drive,controls):
    pins={p.lower() for p in controls}
    rails=set()
    pulls={}
    lines=re.sub(r'\n[ \t]*\+',' ',drive.lower()).splitlines()
    for line in lines:
        row=re.split('[;$]',line)[0].split()
        if len(row)<3 or row[0][0] in '*.':
            continue
        a,b=row[1:3]
        ends={a,b}
        if ends & {'dac0','dac1'}:
            raise ValueError('reset drive must leave DACs to test pull-ups')
        if row[0].startswith('v') and b=='0':
            try:
                if float(row[4] if row[3]=='dc' else row[3])==3.3:
                    rails.add(a)
            except (ValueError,IndexError):
                pass
        for pin in pins & ends:
            if not row[0].startswith('r'):
                raise ValueError(f'driven reset pin {pin}')
            if pin in pulls or len(row)<4:
                return False
            value=row[3]
            try:
                ohms=float(value.rstrip('k'))*(1000 if value.endswith('k') else 1)
            except ValueError:
                return False
            if ohms!=100000:
                raise ValueError(f'wrong reset resistance at {pin}')
            pulls[pin]=b if a==pin else a
    if pins-pulls.keys():
        raise ValueError(f'missing reset pull-ups {sorted(pins-pulls.keys())}')
    return set(pulls.values())<=rails
