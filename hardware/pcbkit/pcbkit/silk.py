"""Stroke widths of what a board prints: every graphic line and text on either silkscreen layer, read from the .kicad_pcb text (no pcbnew).

    thin_strokes(text, min_mm) -> ['F.SilkS fp_line of R1: 0.12 mm', ...]      empty = every stroke is at least min_mm
    items(text) -> [(layer, kind, owner, width_mm)]                           what was examined; a caller can refuse an empty list

A filled shape drawn with no stroke is solid ink and is not listed. A hidden text prints nothing and is not listed. The clearance from silk
to a pad's mask opening is not here: it is a KiCad custom DRC rule in the board's .kicad_dru, where the board editor enforces it too.
"""
from __future__ import annotations

import re

SHAPES = ('line', 'rect', 'circle', 'arc', 'poly', 'curve')
_TOK = re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+')


def _parse(text):
    stack = [[]]
    for t in _TOK.findall(text):
        if t == '(':
            stack.append([])
        elif t == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1] if t[0] == '"' else t)
    return stack[0][0]


def _child(node, name):
    return next((c for c in node[1:] if isinstance(c, list) and c and c[0] == name), None)


def _hidden(node):
    eff = _child(node, 'effects')
    return any(h is not None and h[1:] != ['no'] for h in (_child(node, 'hide'), _child(eff, 'hide') if eff else None)) or 'hide' in node


def _item(node, owner):
    """(layer, kind, owner, width) of one drawn item, or None"""
    layer = _child(node, 'layer')
    if layer is None or not layer[1].endswith('.SilkS'):
        return None
    kind = node[0]
    if kind.startswith(('gr_', 'fp_')) and kind[3:] in SHAPES:
        stroke = _child(node, 'stroke')
        width = _child(stroke, 'width') if stroke else _child(node, 'width')
        width = float(width[1]) if width else 0.0
        fill = _child(node, 'fill')
        if width == 0.0 and fill is not None and fill[1] not in ('no', 'none'):
            return None
        return layer[1], kind, owner, width
    if kind in ('gr_text', 'fp_text', 'property'):
        if _hidden(node):
            return None
        eff = _child(node, 'effects')
        font = _child(eff, 'font') if eff else None
        thick = _child(font, 'thickness') if font else None
        size = _child(font, 'size') if font else None
        width = float(thick[1]) if thick else (float(size[1]) / 8.0 if size else 0.0)     # KiCad's default pen is an eighth of the height
        return layer[1], kind, owner, width
    return None


def items(text):
    out = []
    for node in _parse(text)[1:]:
        if not isinstance(node, list):
            continue
        if node[0] == 'footprint':
            ref = next((c[2] for c in node[1:] if isinstance(c, list) and c[:2] == ['property', 'Reference']), '?')
            out += [r for c in node[1:] if isinstance(c, list) for r in [_item(c, ref)] if r]
        else:
            r = _item(node, '')
            if r:
                out.append(r)
    return out


def thin_strokes(text, min_mm):
    return [f'{layer} {kind}{" of " + owner if owner else ""}: {w:g} mm' for layer, kind, owner, w in items(text) if w < min_mm - 1e-6]
