from make import make
from measure import design
from test_static import test_cost
from decimal import Decimal
for n in ('boundary','over','underquote'):
    root=make(n,'R1 A0 GND 1meg')
    p=root/'parts.csv'
    p.write_text(p.read_text().replace(',0,0,10',',10,10,10'))
    p=root/'cost.csv'
    p.write_text(p.read_text().replace('parts,0,0,','parts,'+('9.90' if n=='underquote' else '10')+',10,').replace('setup,0,0,','setup,'+('15' if n=='boundary' else '15.01')+',10,'))
    d=design(n)
    r={'worst':None}
    summary={}
    try:
        test_cost(d,r,summary)
        print(n,'pass',summary)
    except AssertionError:
        print(n,'fail',summary)
