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


def test_the_only_exception_is_the_recorded_one():
    names = {n: re.findall(r'\(rule "([^"]+)"', BOARDS[n][0].with_suffix('.kicad_dru').read_text()) for n in BOARDS}
    assert names == {'v1': ['silk to pad 0.15 mm', 'R112 designator'], 'v2': ['silk to pad 0.15 mm']}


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
