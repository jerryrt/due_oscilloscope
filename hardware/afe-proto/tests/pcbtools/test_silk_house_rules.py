"""The two committed boards meet the board house's silk rules (docs/jlcpcb.md): strokes of 0.15 mm or more, 0.15 mm from ink to a pad's
mask opening, and a release month on the silk. Each check is broken here on a copy of the board."""
import pathlib
import re
import shutil

import pytest

from pcbkit import silk
from pcbtools import drc, identity
from pcbtools.boards import v1, v2_layout

AFE = pathlib.Path(__file__).resolve().parents[2]
BOARDS = {'v1': (AFE / 'kicad' / 'afe-proto.kicad_pcb', v1),
          'v2': (AFE / 'v2' / 'layout' / 'integrated' / 'afe-v2-integrated.kicad_pcb', v2_layout)}
MH602 = 'MH602 beside J605 and J607, accepted'


@pytest.mark.parametrize('name', BOARDS)
def test_every_silk_stroke_is_wide_enough(name):
    path, cfg = BOARDS[name]
    text = path.read_text()
    assert cfg.SILK_STROKE_MIN == 0.15 and len(silk.items(text)) > 200
    assert silk.thin_strokes(text, cfg.SILK_STROKE_MIN) == []
    assert silk.thin_strokes(text.replace('(width 0.15)', '(width 0.12)'), cfg.SILK_STROKE_MIN)


@pytest.mark.parametrize('name', BOARDS)
def test_the_date_is_on_the_silk(name):
    path, cfg = BOARDS[name]
    text = path.read_text()
    assert identity.findings(text, cfg) == []
    assert any('date' in f for f in identity.findings(text.replace(f'"{cfg.DATE}"', '"soon"'), cfg))


@pytest.mark.parametrize('name', BOARDS)
def test_the_custom_rule_file_holds_silk_off_the_pads(name):
    rules = BOARDS[name][0].with_suffix('.kicad_dru').read_text()
    assert re.search(r'\(constraint silk_clearance \(min 0\.15mm\)\)', rules) and "A.Type == 'Pad' || B.Type == 'Pad'" in rules


def test_the_only_exceptions_are_the_recorded_ones():
    names = {n: re.findall(r'\(rule "([^"]+)"', BOARDS[n][0].with_suffix('.kicad_dru').read_text()) for n in BOARDS}
    assert names == {'v1': ['silk to pad 0.15 mm', 'R112 designator', MH602], 'v2': ['silk to pad 0.15 mm', MH602]}


def _copy_with(path, here, board_text=None, rules=None):
    here.mkdir()
    for n in (path.name, path.stem + '.kicad_pro', path.stem + '.kicad_dru', 'fp-lib-table'):
        if (path.parent / n).exists():
            shutil.copyfile(path.parent / n, here / n)
    if (path.parent / 'lib').is_dir():
        shutil.copytree(path.parent / 'lib', here / 'lib')
    if board_text is not None:
        (here / path.name).write_text(board_text)
    if rules is not None:
        (here / (path.stem + '.kicad_dru')).write_text(rules)
    return here / path.name


def _footprint_at(text, ref):
    """(start, end) of the (at ...) that places the footprint carrying this reference"""
    i = text.index(f'(property "Reference" "{ref}"')
    start = text.index('(at ', text.rindex('(footprint "', 0, i))
    return start, text.index(')', start) + 1


@pytest.mark.slow
@pytest.mark.skipif(shutil.which('kicad-cli') is None, reason='kicad-cli not installed')
@pytest.mark.parametrize('name', BOARDS)
def test_the_mh602_rule_ignores_its_two_pairs_and_nothing_else(name, tmp_path):
    path = BOARDS[name][0]
    text, rules = path.read_text(), path.with_suffix('.kicad_dru').read_text()

    def overlaps(board, d):
        return drc.lr10_path(board, outdir=str(tmp_path / d)).figures.get('courtyards_overlap', 0.0)

    assert overlaps(path, 'as-committed') == 0
    without = rules[:rules.index(f'(rule "{MH602}"')]
    assert overlaps(_copy_with(path, tmp_path / 'b', rules=without), 'no-rule') == 2
    a, b = _footprint_at(text, 'R101' if name == 'v1' else 'C401')
    c, d = _footprint_at(text, 'MH602')
    moved = text[:a] + text[c:d] + text[b:]          # a third part dropped onto MH602 is still an error
    assert overlaps(_copy_with(path, tmp_path / 'e', board_text=moved), 'third-part') >= 1


def _silk_violations(board, d):
    r = drc.lr10_path(board, outdir=str(d))
    assert 'DRC' in r.detail, r.detail
    return r.figures.get('silk_over_copper', 0.0)


@pytest.mark.slow
@pytest.mark.skipif(shutil.which('kicad-cli') is None, reason='kicad-cli not installed')
def test_drc_applies_the_rule(tmp_path):
    """the committed v1 board has no silk-to-pad finding; with the rule asking 0.5 mm it has many, so the file is read"""
    path = BOARDS['v1'][0]
    assert _silk_violations(path, tmp_path / 'a') == 0
    here = tmp_path / 'b'
    here.mkdir()
    for n in (path.name, path.stem + '.kicad_pro', 'fp-lib-table'):
        shutil.copyfile(path.parent / n, here / n)
    shutil.copytree(path.parent / 'lib', here / 'lib')
    (here / (path.stem + '.kicad_dru')).write_text(path.with_suffix('.kicad_dru').read_text().replace('0.15mm', '0.5mm'))
    assert _silk_violations(here / path.name, tmp_path / 'c') > 0
