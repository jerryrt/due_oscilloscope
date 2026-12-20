"""Fast delivery checks shared by direct pytest and the runner."""
import csv
import math
import re
from decimal import Decimal
from core import Design, CARRIERS, TX, ALL

FIELDS = {
    'header': 'net,due_pin,header_pad,direction',
    'parts': 'ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock',
    'cost': 'item,usd_board_5,usd_board_20,source',
    'clocks': 'net,ref,freq_hz,rated_min_hz,rated_max_hz,source'}
ITEMS = set('parts part_type_fees assembly setup bare_board connectors'.split())


def require(ok, hint):
    if not ok:
        raise ValueError(hint)


def validate(d):
    for file in ['drive.py','design.json','circuit.cir','noise.cir','models/README.md',
                 *(name+'.csv' for name in FIELDS)]:
        p = d.path / file
        require(p.is_file() and p.read_text().strip(), 'supply a nonempty '+file)
    cfg = d.config
    require(isinstance(cfg, dict) and type(cfg.get('antenna_ports')) is int and
            cfg['antenna_ports'] in (1,2), 'set antenna_ports in design.json to 1 or 2')
    require(cfg.get('filter_13p56') in ('LOW','HIGH'), 'set filter_13p56 in design.json to LOW or HIGH')
    require(cfg.get('filter_6p765','LOW') in ('LOW','BASE'),
            'set filter_6p765 in design.json to LOW or BASE')
    a = cfg.get('tx_amplitude_v')
    require(type(a) in (float,int) and 0 < a <= .9, 'set tx_amplitude_v in design.json above zero and at most 0.9')
    tables = {}
    for name, fields in FIELDS.items():
        with (d.path / (name+'.csv')).open(newline='') as f:
            reader = csv.DictReader(f, strict=True)
            require(reader.fieldnames == fields.split(','), f'use this header in {name}.csv: {fields}')
            tables[name] = list(reader)
        for i,row in enumerate(tables[name],2):
            require(None not in row and None not in row.values() and
                    (name=='parts' or all(v.strip() for v in row.values())),
                    f'complete row {i} in {name}.csv')
    require(len(tables['cost'])==6 and {r['item'] for r in tables['cost']}==ITEMS,
            'list each of the six required items once in cost.csv')
    require(tables['parts'], 'list the parts in parts.csv')
    prices = {5:Decimal(0),20:Decimal(0)}
    refs, params, stocks = {}, set(), {}
    for i,r in enumerate(tables['parts'],2):
        hint = f'fix the identity, prices, stock or tolerance in parts.csv row {i}'
        ref, code = r['ref'], r['distributor_no']
        require(ref.strip() and code.strip() and refs.setdefault(ref,code)==code,hint)
        if sum(x['ref']==ref for x in tables['parts'][:i-2]):
            require(not any(r[k] for k in ('price5','price20','stock')),hint)
        else:
            require(r['stock'].isdigit() and stocks.setdefault(code,int(r['stock']))==int(r['stock']),hint)
            for q in prices:
                v = number(r[f'price{q}'],hint)
                require(v>=0,hint)
                prices[q]+=v
        key = r['param'].lower()
        if key:
            lower,x,hi,tc = [number(r[k],hint) for k in ('min','nominal','max','tc_ppm_c')]
            require(key not in params and lower<=x<=hi and tc>=0,hint)
            params.add(key)
        else:
            require(not any(r[k] for k in ('min','max','tc_ppm_c')),hint)
    for r in tables['cost']:
        for q in prices:
            hint = f"fix {r['item']} in cost.csv for {q} boards"
            x = number(r[f'usd_board_{q}'],hint)
            require(x>=0,hint)
            if r['item']=='parts':
                require(abs(x-prices[q])<=prices[q]/100,hint+' to agree with parts.csv within 1%')
    for r in tables['clocks']:
        hint = 'give valid nonnegative frequencies in clocks.csv for '+r['net']
        x,l,h = [number(r[k],hint) for k in ('freq_hz','rated_min_hz','rated_max_hz')]
        require(x>=0 and 0<=l<=h,hint)
    for row in tables['header']:
        require(row['direction'].strip().lower() in ('in','out','inout'),
                'header.direction is in, out or inout as seen from the Due')
    require(len(set(n.lower() for n in d.controls))==len(d.controls),'remove duplicate control nets in header.csv')
    for file, sub, pins in [('circuit','sdr','RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND'),
                            ('noise','sdr_noise','RF_RX A1 A0 V5 GND')]:
        net = re.sub(r'\n[ \t]*\+', ' ', (d.path/(file+'.cir')).read_text())
        m = re.search(rf'(?im)^\s*\.subckt\s+{sub}\s+(.+)$', net)
        expected = pins.split()+d.controls
        require(m and re.split(r'(?i)\s+(?:params:|jumper\s*=|[$;])',m[1])[0].upper().split()
                == [n.upper() for n in expected],f"set .subckt {sub} in {file}.cir to ports {' '.join(expected)}")
        if params:
            defined = {k.lower() for line in net.splitlines() if re.match(r'(?i)^\s*\.param\s',line)
                       for k in re.findall(r'([\w.]+)\s*=',line)}
            require(params<=defined, f'missing {file} parameters {sorted(params-defined)}')
    d.reset_known=True
    for carrier in ALL:
        for mode,gain in [('rx','low'),('rx','high'),('tx','low'),('idle','low'),('reset','low')]:
            if carrier not in (TX if mode=='tx' else ALL if mode=='rx' else CARRIERS):
                continue
            choices=d.broadcast_filters(carrier) if mode=='rx' else (d.operating_filter(carrier),)
            for jumper in choices:
                drive=d.drive(mode,carrier,gain,jumper)
                lo(drive)
                require(re.search(r'(?im)^\s*\.param\s+jumper\s*=\s*\S+',drive),
                        f'print .param jumper in drive.py for {jumper}')
                if mode=="reset":
                    from reset import check_reset
                    d.reset_known &= check_reset(drive,d.controls)
                if mode in ('idle','rx'):
                    idle(drive)


def number(x,hint):
    try:
        if math.isfinite(float(x)):
            return Decimal(x)
    except ValueError:
        pass
    raise ValueError(hint)


def lo(drive):
    m = re.search(r'(?im)^\s*\*\s+lo_hz\s+(\S+)',drive)
    hint = 'print * lo_hz followed by a positive frequency in drive.py'
    require(m and number(m[1],hint)>0,hint)
    return float(m[1])


def idle(drive):
    m = re.search(r'(?im)^\s*\*\s+dac_idle\s+DAC0=(\S+)\s+DAC1=(\S+)',drive)
    hint = 'print * dac_idle DAC0=<volts> DAC1=<volts> in drive.py'
    require(m,hint)
    return [float(number(x,hint)) for x in m.groups()]


def checked():
    try:
        d = Design()
        validate(d)
        return d
    except Exception as e:
        hint = str(e).splitlines()[0] if str(e) else type(e).__name__
        if isinstance(e,(KeyError,FileNotFoundError)):
            hint = 'set SDR_DESIGN to an existing design directory'
        if type(e).__name__=='JSONDecodeError':
            hint = 'correct design.json near line '+str(e.lineno)
        raise ValueError(hint) from None


if __name__=='__main__':
    try:
        checked()
    except ValueError as e:
        raise SystemExit(str(e))
    print('File checks passed.')
