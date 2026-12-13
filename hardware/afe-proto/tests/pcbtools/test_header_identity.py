"""The shield's header pads against the Due's real pins (pcbtools/header_identity.py).

The J602 (ADCL0) pin order was wrong on both boards for weeks because every check took its expectation from the table that held the error. This
guard resolves by chip pin and shares nothing with it. Text only, so it runs in the numpy tier.

KNOWN_DEFECT marks what is wrong today. Each entry is a strict expected failure: the suite is green while the defect stands and goes red the
moment it is fixed unnoticed. The commit that corrects a board deletes that board's entry (docs/j602-correction-plan.md).

Broken on purpose, kept as tests: the unmodified boards fail; a copy with J602 corrected passes; a mirrored frame fails; the original channel
reading re-applied fails the corrected copy; DAC0 moved one pin over fails.
"""
import json
import pathlib
import re

import pytest

from pcbtools import header_identity as H

AFE = pathlib.Path(__file__).resolve().parents[2]
BOARDS = {'AFE-1': AFE / 'kicad' / 'afe-proto.kicad_pcb',
          'AFE-2': AFE / 'v2' / 'layout' / 'integrated' / 'afe-v2-integrated.kicad_pcb'}
TABLE = AFE / 'docs' / 'due-header-table.md'
HARDWARE_MD = H.REPO / 'docs' / 'hardware.md'
OBSERVATIONS = H.HW / 'reference' / 'arduino-due' / 'hardware-observations.json'
FLOOR = 15                                  # netted header pads on either board today (J601 3, J602 8, J603 1, the AREF/SDA/SCL/GND four, two XIO grounds)

KNOWN_DEFECT = {'AFE-1': 'J602 pin order: the reference ladder sits on A0..A5 and the scope channels on A6/A7',
                'AFE-2': 'J602 pin order: the reference ladder sits on A0..A5 and the scope channels on A6/A7'}
KNOWN_TABLE_DEFECT = 'docs/due-header-table.md ADCL0 Arduino column is reversed (corrected by the table/silk commit)'
KNOWN_SILK_DEFECT = {'AFE-1': 'pin labels are generated from the reversed table', 'AFE-2': 'pin labels are generated from the reversed table'}

# the corrected J602, one allocation of the plan's section 2 (the mirror); any allocation with /A0, /A1 on pins 1, 2 passes
MIRROR = {'1': '/A0', '2': '/A1', '3': '/TAP1', '4': '/TAP2', '5': '/TAP3', '6': '/TAP4', '7': '/TAP5', '8': '/VREF'}


@pytest.fixture(scope='module')
def due():
    return H.Due()


@pytest.fixture(scope='module')
def texts():
    return {k: v.read_text() for k, v in BOARDS.items()}


def set_nets(text, ref, nets):
    """a copy of the board text with the nets of one footprint's pads replaced"""
    i = text.index(f'(property "Reference" "{ref}"')
    j = text.rfind('\n\t(footprint ', 0, i)
    k = text.index('\n\t(footprint ', i) if '\n\t(footprint ' in text[i:] else len(text)
    fp = text[j:k]
    for pad, net in nets.items():
        fp, n = re.subn(r'(\(pad "%s" .*?\(net )"[^"]*"' % pad, lambda m: m.group(1) + '"%s"' % net, fp, count=1, flags=re.S)
        assert n == 1, (ref, pad)
    return text[:j] + fp + text[k:]


def swap_positions(text, ref, a, b):
    """a copy with two pads of one footprint exchanged in place (their nets stay with the pad number)"""
    i = text.index(f'(property "Reference" "{ref}"')
    j = text.rfind('\n\t(footprint ', 0, i)
    k = text.index('\n\t(footprint ', i)
    fp = text[j:k]
    at = {p: re.search(r'(\(pad "%s" .*?\n\t\t\t\(at )([-\d.]+ [-\d.]+)' % p, fp, re.S) for p in (a, b)}
    xa, xb = at[a].group(2), at[b].group(2)
    fp = fp[:at[a].start(2)] + xb + fp[at[a].end(2):]
    at_b = re.search(r'(\(pad "%s" .*?\n\t\t\t\(at )([-\d.]+ [-\d.]+)' % b, fp, re.S)
    fp = fp[:at_b.start(2)] + xa + fp[at_b.end(2):]
    return text[:j] + fp + text[k:]


# ------------------------------------------------------------------------------------------------ the reference data
def test_hardware_md_table_is_what_is_held_here():
    """ARDUINO_PORT's analog rows are re-read from docs/hardware.md, so the data in the guard has a named, checked source"""
    got = {}
    for m in re.finditer(r'\| (A\d+) \| (P[AB]\d+) \| \**AD\d+\**', HARDWARE_MD.read_text()):
        got[m.group(1)] = m.group(2)
    assert len(got) == 12 and all(H.ARDUINO_PORT[k] == v for k, v in got.items()), got


def test_the_resolver_reads_the_dues_own_files(due):
    assert due.examined_u1 >= 140 and len(due.at) == 86
    assert due.ports['AD0'] == ['PA16'] and due.ports['AD7'] == ['PA2']            # the net named AD0 is the pin PA16, which is A0 and channel AD7
    assert H.resolve(due, 'AD0') == 'A0' and H.resolve(due, 'AD7') == 'A7'
    assert H.resolve(due, 'AD0', token_reading=True) == 'A7'                      # the original misreading, kept to prove the guard sees it


def test_the_owners_observation_is_held(due):
    """VIN's neighbour on the analog header reads A0 on a real Due (hardware-observations.json), and the CAD says the same by port name"""
    o = json.loads(OBSERVATIONS.read_text())['analog_header']
    h, pin, net = due.under(H.FRAME[0] + 50.8, H.FRAME[1] - 2.54)
    assert (h, str(pin)) == (o['header'], str(o['pin']))
    vin = [v for k, v in due.at.items() if v[0] == 'POWER0' and v[1] == '8'][0]
    assert vin[2] == 'VIN' and abs(next(k for k, v in due.at.items() if v == vin)[0] + 5.08 - 50.8) < 0.01   # pin 8 of POWER0 is 5.08 mm west of ADCL0 pin 1
    assert H.resolve(due, net) == o['label'] == 'A0'


# ------------------------------------------------------------------------------------------------ the boards, as they are
@pytest.mark.parametrize('name', sorted(BOARDS))
def test_the_guard_examines_every_netted_header_pad(name, texts, due):
    examined, _ = H.audit(texts[name], due)
    assert examined >= FLOOR, (name, examined)


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_every_netted_header_pad_has_a_declared_intent_and_resolves(name, texts, due):
    """no pad is left unresolved or without an intent, whichever way the allocation goes: the failure list holds only wrong pins"""
    _, bad = H.audit(texts[name], due)
    assert not [b for b in bad if 'no intent declared' in b or ' = None' in b], bad


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_shield_pads_land_on_their_dues_pins(name, texts, due, request):
    if name in KNOWN_DEFECT:
        request.applymarker(pytest.mark.xfail(strict=True, reason=KNOWN_DEFECT[name]))
    _, bad = H.audit(texts[name], due)
    assert not bad, bad


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_printed_pin_labels_equal_the_pins(name, texts, due, request):
    if name in KNOWN_SILK_DEFECT:
        request.applymarker(pytest.mark.xfail(strict=True, reason=KNOWN_SILK_DEFECT[name]))
    examined, bad = H.silk_audit(texts[name], due)
    assert examined >= 9, (name, examined)                                          # eight ADCL0 pads and DAC0
    assert not bad, bad


@pytest.mark.xfail(strict=True, reason=KNOWN_TABLE_DEFECT)
def test_every_table_row_agrees_with_the_pin_it_names(due):
    """the Arduino column of docs/due-header-table.md, row by row, against the pin resolved by port name"""
    text = TABLE.read_text()
    lower = text[text.index('### 2.1'):text.index('### 2.2')]                    # the lower edge, y = -2.54, where these x positions are the headers'
    rows = re.findall(r'^\| (\d) \| ([\d.]+) \| ([^|]+) \| ([^|]+?) \|( \| (\d+) \| ([\d.]+) \| ([^|]+) \| ([^|]+?) \|)?$', lower, re.M)
    pairs = []
    for r in rows:
        pairs.append((float(r[1]), r[3]))
        if r[4]:
            pairs.append((float(r[6]), r[8]))
    checked, bad = 0, []
    for x, label in pairs:
        under = due.under(H.FRAME[0] + x, H.FRAME[1] - 2.54)
        if under is None:
            continue
        got = H.resolve(due, under[2])
        if got is None:
            continue                                                                # power and CAN rows have no analog port
        checked += 1
        word = label.split()[0]
        if word != got:
            bad.append((under[0], under[1], word, got))
    assert checked == 14, checked                                                   # ADCL0 8, ADCH0 A8..A11 and DAC0/DAC1 (CAN rows have no port in the map)
    assert not bad, bad


# ------------------------------------------------------------------------------------------------ broken on purpose
@pytest.mark.parametrize('name', sorted(BOARDS))
def test_a_board_with_j602_corrected_passes(name, texts, due):
    _, bad = H.audit(set_nets(texts[name], 'J602', MIRROR), due)
    assert not bad, bad


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_the_original_channel_reading_fails_the_corrected_board(name, texts, due):
    """re-apply the misreading to a correct board and the guard must object: it would otherwise bless exactly the wrong boards"""
    _, bad = H.audit(set_nets(texts[name], 'J602', MIRROR), due, token_reading=True)
    assert bad


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_a_mirrored_frame_fails(name, texts, due):
    _, bad = H.audit(set_nets(texts[name], 'J602', MIRROR), due, mirror=50.8 + 68.58)
    assert bad


@pytest.mark.parametrize('name', sorted(BOARDS))
def test_dac0_one_pin_over_fails(name, texts, due):
    t = set_nets(texts[name], 'J602', MIRROR)
    dac = next(r for r, p in H.footprint_pads(t).items() if r.startswith('J6') and any(v[2] == '/DAC0' for v in p.values()))
    pin = next(n for n, v in H.footprint_pads(t)[dac].items() if v[2] == '/DAC0')
    moved = swap_positions(t, dac, pin, str(int(pin) + 1))
    _, bad = H.audit(moved, due)
    assert any('DAC0' in b for b in bad), bad


def test_a_reference_net_on_a_scope_pin_fails(texts, due):
    """VREF on A1: the pins of the correct allocation exchanged"""
    t = set_nets(texts['AFE-2'], 'J602', dict(MIRROR, **{'2': '/VREF', '8': '/A1'}))
    _, bad = H.audit(t, due)
    assert bad
