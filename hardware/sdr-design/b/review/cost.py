from csv import DictReader
from pathlib import Path
from decimal import Decimal as D
rows=list(DictReader(Path(__file__).with_name('basket.csv').open()))
assert len(set(r['item'] for r in rows))==len(rows)
for r in rows:
    assert D(r['buy_for_five'])>=5*D(r['per_board'])
    if r['stock'].isdigit():
        assert int(r['stock'])>=int(r['buy_for_five'])
def cost(group):
    return sum(D(r['buy_for_five'])*D(r['usd_each']) for r in group)/5
loads=sum(r['class'].startswith('E') for r in rows)
pads=sum(D(r['per_board'])*D(r['pads']) for r in rows)
# https://jlcpcb.com/help/article/pcb-assembly-price
# https://jlcpcb.com/help/article/how-do-i-place-an-order
fees=D('3.07')*loads/5
setup=D('9.71')/5
assembly=D('.0016')*pads
pcb=D('2')/5
total=cost(rows)+fees+setup+assembly+pcb
print('types, loads, pads',len(rows),loads,pads)
print('machine, RC subset, hand',cost(rows[:-3]),cost(rows[15:-3]),cost(rows[-3:]))
print('setup, feeders, placement, board',setup,fees,assembly,pcb)
print('total, excess',total,total-20)
print('with placement review and crystal X-rays',total+D('.45')/5+D('1.64'))
print('without proxy rows or their feeders or pads',cost([r for r in rows if '*' not in r['class']])+setup+pcb+sum(D('3.07')/5*(r['class']=='E')+D('.0016')*D(r['per_board'])*D(r['pads']) for r in rows if '*' not in r['class']))
