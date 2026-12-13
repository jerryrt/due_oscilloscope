"""Which Due pin each shield edge-socket pad really lands on, resolved by chip pin and never by net-name token.

Why this exists: the V03 EAGLE net names AD0..AD7 on ADCL0 are the Arduino labels A0..A7, while frame.h and the SAM3X datasheet number the
ADC *channels* the other way round (A0 = PA16 = AD7). Reading the token as a channel put the reference ladder on the Due's A0 on both boards
(docs/due-header-table.md, docs/j602-correction-plan.md). Every earlier check took its expectation from the same table, so none could fail.

The chain here shares nothing with that table or with either board's design.py:

    shield pad (net, from the .kicad_pcb)  ->  the Due's header pad under it (V03 .kicad_pcb, frame offset)  ->  the net's U1 pad
    ->  the SAM3X port name that pad carries (V03 .sch <connects>)  ->  the Arduino label (ARDUINO_PORT, below, docs/hardware.md)

The token "ADn" is never parsed. Text only: no pcbnew, so it runs in the numpy tier.
"""
import math
import pathlib
import re

HW = pathlib.Path(__file__).resolve().parents[2]            # hardware/
REPO = HW.parent
DUE_PCB = HW / 'reference' / 'arduino-due' / 'v03' / 'Arduino-DUE-V03.kicad_pcb'
DUE_SCH = HW / 'reference' / 'arduino-due' / 'v03' / 'source' / 'Arduino-DUE-V03.sch'
FRAME = (50.0, 150.0)                                       # shield sheet x,y = Due file x,y + (50, 150): the shield's origin is the Due's

# Arduino label -> SAM3X port. Source: docs/hardware.md "Channel numbering" (A0..A11) and its DAC note (DAC0 PB15, DAC1 PB16);
# SDA1/SCL1 are TWI0 on PA17/PA18 (docs/hardware.md, and the AFE shield's own use of them). test_hardware_md_table_is_what_is_held_here
# re-reads the analog rows from the document.
ARDUINO_PORT = {'A0': 'PA16', 'A1': 'PA24', 'A2': 'PA23', 'A3': 'PA22', 'A4': 'PA6', 'A5': 'PA4', 'A6': 'PA3', 'A7': 'PA2',
                'A8': 'PB17', 'A9': 'PB18', 'A10': 'PB19', 'A11': 'PB20', 'DAC0': 'PB15', 'DAC1': 'PB16', 'SDA1': 'PA17', 'SCL1': 'PA18'}
PORT_ARDUINO = {v: k for k, v in ARDUINO_PORT.items()}
ANALOG = ['A%d' % i for i in range(8)]

# The shield net -> where it must land. 'label' resolves through a U1 port; 'net' is a Due net with no single port (power, AREF).
INTENT = {'/A0': ('label', 'A0'), '/A1': ('label', 'A1'), '/DAC0': ('label', 'DAC0'),
          '/SDA1': ('label', 'SDA1'), '/SDA': ('label', 'SDA1'), '/SCL1': ('label', 'SCL1'), '/SCL': ('label', 'SCL1'),
          '/AREF': ('net', 'AREF'), '/+5V_DUE': ('net', '+5V'), '/GND': ('net', 'GND')}
REFERENCE_NETS = ('/VREF', '/TAP1', '/TAP2', '/TAP3', '/TAP4', '/TAP5')   # the ladder's six points: only A2..A7 are free for them

HEADERS = ('POWER0', 'ADCL0', 'ADCH0', 'PWML0', 'PWMH0', 'COMMUNICATION0', 'XIO0')


def footprint_pads(text):
    """{ref: {pad: (sheet_x, sheet_y, net)}} with rotation applied; net is '' when the pad has none"""
    out = {}
    for fp in re.split(r'\n\s*\(footprint ', text)[1:]:
        m = re.search(r'\(property "Reference" "([^"]+)"', fp)
        if not m:
            continue
        a = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', fp)
        fx, fy, rot = float(a.group(1)), float(a.group(2)), math.radians(float(a.group(3) or 0))
        for pad in re.split(r'\n\s*\(pad ', fp)[1:]:
            num = pad.split()[0].strip('"')
            pa = re.search(r'\(at ([-\d.]+) ([-\d.]+)', pad)
            n = re.search(r'\(net (?:\d+ )?"([^"]*)"', pad)
            px, py = float(pa.group(1)), float(pa.group(2))
            x = fx + px * math.cos(rot) + py * math.sin(rot)
            y = fy - px * math.sin(rot) + py * math.cos(rot)
            out.setdefault(m.group(1), {})[num] = (round(x, 2), round(y, 2), n.group(1) if n else '')
    return out


class Due:
    """the V03 reference: header pad position -> (header, pin, net), and net -> SAM3X port names"""

    def __init__(self, pcb=DUE_PCB, sch=DUE_SCH):
        pads = footprint_pads(pcb.read_text())
        s = sch.read_text()
        i = s.index('pin="PA16" pad="78"')                  # the U1 symbol's <connects> block, found through a pin every SAM3X has
        conn = s[s.rfind('<connects>', 0, i):s.index('</connects>', i)]
        pin_of_pad = {m.group(2): m.group(1) for m in re.finditer(r'pin="([^"]+)" pad="([^"]+)"', conn)}
        self.ports = {}
        for num, (_, _, net) in pads['U1'].items():
            if net:
                self.ports.setdefault(net, []).append(pin_of_pad[num])
        self.at = {(x, y): (h, num, net) for h in HEADERS for num, (x, y, net) in pads[h].items()}
        self.examined_u1 = len(pads['U1'])

    def under(self, sheet_x, sheet_y, mirror=0.0):
        x = round(sheet_x - FRAME[0], 2)
        if mirror:
            x = round(mirror - x, 2)
        return self.at.get((x, round(sheet_y - FRAME[1], 2)))


def silk_labels(text):
    """[(text, sheet_x, sheet_y, angle, layer, height)] of the board-level gr_text"""
    return [(m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5), float(m.group(6)))
            for m in re.finditer(r'\n\t\(gr_text "([^"]*)"\n\t\t\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\n\t\t\(layer "([^"]+)"\).*?\(size ([-\d.]+) ', text, re.S)]


def resolve(due, net_of_due_pad, token_reading=False):
    """the Arduino label (or None) for a Due header pad's net.
    Real: by U1 port name. token_reading=True re-applies the original misreading (ADn is a channel number) so a test can show the guard sees the difference."""
    if token_reading:
        m = re.fullmatch(r'AD(\d+)', net_of_due_pad)
        if m and int(m.group(1)) < 8:
            return 'A%d' % (7 - int(m.group(1)))
    ports = due.ports.get(net_of_due_pad, [])
    labels = [PORT_ARDUINO[p] for p in ports if p in PORT_ARDUINO]
    return labels[0] if len(labels) == 1 else None


def audit(board_text, due=None, mirror=0.0, token_reading=False):
    """(examined, violations) for one shield board file. A violation is a string; nothing is skipped silently."""
    due = due or Due()
    sock = {ref: pads for ref, pads in footprint_pads(board_text).items() if re.fullmatch(r'J6\d\d', ref)}
    bad, examined, seen_ref = [], 0, {}
    for ref in sorted(sock):
        for num in sorted(sock[ref], key=int):
            x, y, net = sock[ref][num]
            if not net or net.startswith('unconnected') or net.startswith('/unconnected'):
                continue
            under = due.under(x, y, mirror)
            if under is None:
                continue                                    # not a Due header pad (the BNC, the test points)
            examined += 1
            hdr, pin, dnet = under
            got = resolve(due, dnet, token_reading)
            if net in INTENT:
                kind, want = INTENT[net]
                if kind == 'label' and got != want:
                    bad.append(f'{ref}.{num} {net} lands on {hdr}.{pin} = {got or dnet}, want {want}')
                if kind == 'net' and dnet != want:
                    bad.append(f'{ref}.{num} {net} lands on {hdr}.{pin} net {dnet}, want {want}')
            elif net in REFERENCE_NETS:
                if got not in ANALOG[2:]:
                    bad.append(f'{ref}.{num} {net} lands on {hdr}.{pin} = {got or dnet}, want one of A2..A7')
                else:
                    seen_ref.setdefault(got, []).append(net)
            else:
                bad.append(f'{ref}.{num} {net}: no intent declared for a net on {hdr}.{pin}')
            if got in ANALOG and net not in ('/A0', '/A1') + REFERENCE_NETS:
                bad.append(f'{ref}.{num} {net} sits on the analog pin {got}')
    if any(len(v) > 1 for v in seen_ref.values()):
        bad.append(f'two reference nets share a Due pin: {seen_ref}')
    return examined, bad


def silk_audit(board_text, due=None):
    """each socket pad that sits on an analog or DAC Due pin has one printed label equal to the Arduino label resolved by port name"""
    due = due or Due()
    labs = [t for t in silk_labels(board_text) if t[4] == 'F.SilkS' and t[3] == 90 and t[5] == 1.0]
    sock = {ref: pads for ref, pads in footprint_pads(board_text).items() if re.fullmatch(r'J6\d\d', ref)}
    bad, examined = [], 0
    for ref in sorted(sock):
        for num in sorted(sock[ref], key=int):
            x, y, net = sock[ref][num]
            under = due.under(x, y)
            if under is None:
                continue
            want = resolve(due, under[2])
            if want is None or not (want in ANALOG or want.startswith('DAC')):
                continue
            examined += 1
            hit = [t for t in labs if abs(t[1] - x) < 0.01 and abs(t[2] - y) < 9]
            if len(hit) != 1:
                bad.append(f'{ref}.{num}: {len(hit)} printed labels, want exactly one reading {want}')
            elif hit[0][0] != want:
                bad.append(f'{ref}.{num}: printed {hit[0][0]}, the pin is {want}')
    return examined, bad
