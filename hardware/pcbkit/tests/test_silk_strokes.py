"""pcbkit.silk: every printed stroke is examined, and a thin one is named."""
import pytest

from pcbkit import silk

BOARD = '''(kicad_pcb
\t(footprint "L:R"
\t\t(layer "F.Cu")
\t\t(property "Reference" "R1" (at 0 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness {ref}))))
\t\t(property "Value" "10k (1%)" (at 0 0) (layer "F.SilkS") (hide yes) (effects (font (size 1 1) (thickness 0.05))))
\t\t(fp_line (start 0 0) (end 1 0) (stroke (width {fpl}) (type solid)) (layer "F.SilkS"))
\t\t(fp_line (start 0 0) (end 1 0) (stroke (width 0.05) (type solid)) (layer "F.Fab"))
\t\t(fp_poly (pts (xy 0 0) (xy 1 0) (xy 1 1)) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS"))
\t)
\t(gr_line (start 0 0) (end 1 0) (stroke (width {grl}) (type solid)) (layer "F.SilkS"))
\t(gr_circle (center 0 0) (end 1 0) (stroke (width {grc}) (type solid)) (fill no) (layer "B.SilkS"))
\t(gr_text "A (b)" (at 0 0) (layer "B.SilkS") (effects (font (size 1 1) (thickness {grt}))))
)'''
GOOD = dict(ref=0.15, fpl=0.15, grl=0.2, grc=0.15, grt=0.15)


def test_good_board_has_no_finding_and_five_items():
    text = BOARD.format(**GOOD)
    assert len(silk.items(text)) == 5                       # the hidden value, the F.Fab line and the solid triangle are not printed strokes
    assert silk.thin_strokes(text, 0.15) == []


@pytest.mark.parametrize('key, named', [('ref', 'F.SilkS property of R1'), ('fpl', 'F.SilkS fp_line of R1'), ('grl', 'F.SilkS gr_line'),
                                        ('grc', 'B.SilkS gr_circle'), ('grt', 'B.SilkS gr_text')])
def test_each_thin_item_is_named(key, named):
    assert silk.thin_strokes(BOARD.format(**dict(GOOD, **{key: 0.12})), 0.15) == [f'{named}: 0.12 mm']


def test_an_unfilled_shape_with_no_stroke_is_a_finding():
    text = BOARD.format(**GOOD).replace('(width 0) (type solid)) (fill yes)', '(width 0) (type solid)) (fill no)')
    assert silk.thin_strokes(text, 0.15) == ['F.SilkS fp_poly of R1: 0 mm']
