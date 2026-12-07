"""BoardConfig of the AFE v2 board: every table the layout rules (lr_check, LR-1..LR-12) and fence_check read, as
module-level names so a test can build a config from plain values (a types.SimpleNamespace with the same names works).

Values that already exist in design.py / floorplan.py / layout.py are imported from them, not copied: `_load_sources()` is
the ONE place that knows where those files are (the frozen fixture folder of commit 8a1f7ac, relative to this package);
it will switch to the live v2/kicad files later. The tables that lived only inside lr_check.py / fence_check.py / route.py
are written here, each with its origin.
"""
import importlib.util
import os
import sys

FRAME = (50.0, 150.0)                           # the Due's frame: KiCad board_x = 50 + x, board_y = 150 - y (pcbkit.board)
# the board's identity: the one source of the silk, the package title and the fabrication and assembly file names (docs/afe-v2.md D-V2-18; same
# fields as boards/v1.py, so pcbtools/identity.py holds either board to its config). The revision letter steps on any change to fabrication data;
# ASSY_REV marks a BOM- or value-only change and is '' for the first assembly of a revision.
NAME = 'COPPIA'
MODEL = 'AFE-2'
REV = 'A'                                       # skips I O Q S X Z (ASME Y14.35)
ASSY_REV = ''                                   # 'A.1', 'A.2' ... after a BOM- or value-only change
ID_LINE = f'{MODEL}  REV {REV}'
FILE_STEM = f'{NAME}-{MODEL}-REV{REV}'
SN_LABEL = 'S/N'
DATE = '2026-12'                                # the month the silk and copper of this revision were released, on the silk (YYYY-MM)
JLC_ORDER_TEXT = 'JLCJLCJLCJLC'                 # the board house replaces it with the order number (bottom silk)
# top silk, Due mm, text centres (h in mm): the free area north of the POWER block, outside the block outlines and the bands; the S/N box is
# (x0, y0, x1, y1). The bottom text sits behind the POWER block's north edge, clear of every pad. Placed by v2/layout/place_identity.py.
IDENT = dict(name=(23.7, 45.3, 2.0), line=(24.84, 42.38, 1.2), sn_label=(19.43, 39.16, 1.0), sn_box=(21.85, 37.66, 31.85, 40.66),
             jlc=(29.7, 27.6, 1.0), date=(21.5, 36.1, 1.0))
HERE = os.path.dirname(os.path.abspath(__file__))
# pcbtools/boards -> pcbtools -> hardware/afe-proto
SOURCE_DIR = os.path.normpath(os.path.join(HERE, '..', '..', 'tests', 'fixtures', 'v2-8a1f7ac'))


def _load_sources():
    """import design, floorplan and layout from SOURCE_DIR under private module names (nothing is put on sys.path)"""
    mods = {}
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True               # the fixture folder is frozen: importing it must not leave __pycache__ in it
    try:
        for name in ('design', 'floorplan', 'layout'):
            spec = importlib.util.spec_from_file_location(f'_pcbtools_v2_{name}', os.path.join(SOURCE_DIR, name + '.py'))
            m = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = m
            spec.loader.exec_module(m)
            mods[name] = m
    finally:
        sys.dont_write_bytecode = keep
    return mods['design'], mods['floorplan'], mods['layout']


_design, _floorplan, _layout = _load_sources()

BOARD = None                                  # default board path: the caller names it
ZONE_PAD = 0.3
HOP_MAX = 3.0                                 # LR-1: a bottom hop is at most 3 mm and 2 vias; no exemption for anything
HOP_MAX_VIAS = 2
KEEPOUT = 10.0                                # LR-5, LR-2
FB_MAX = 14.0                                 # LR-4
GEN = ('U401', 'C409')                        # the generator: charge pump and flying capacitor
INV_MAX = 5.0                                 # LR-4 (row 'LR-4 INV_MAX')
DECOUP_MAX = 3.0                              # LR-12
# cap ref -> (IC ref, supply pin), from lr_check.py
DECOUP = [('C104', 'U101', '8'), ('C105', 'U101', '8'), ('C305', 'U301', '8'), ('C306', 'U301', '4'),
          ('C502', 'U501', '1'), ('C501', 'U501', '2'), ('C503', 'U502', '8')]      # (cap, IC, supply pin)
SUPPLY_CAPS = [('C104', 'U101', '8'), ('C305', 'U301', '8'), ('C306', 'U301', '4')]      # LR-4: each supply pin has its 100 nF

BLOCK = {p['ref']: _layout.BLOCK_OVERRIDE.get(p['ref'], p['block']) for p in _design.PARTS}      # ref -> block
BLOCK.update({r: v[2] for r, v in _layout.EXTRA.items()})
BLOCK_OVERRIDE = dict(_layout.BLOCK_OVERRIDE)
ANALOG_BLOCKS = ('CH1', 'CH2', 'AWG', 'REFCAL')
ANALOG_REFS = {p['ref'] for p in _design.PARTS if p['block'] in ANALOG_BLOCKS and not p['ref'].startswith(('J', 'TP', 'MH'))}
ANALOG_REFS |= {r for r, v in _layout.EXTRA.items() if v[2] in ANALOG_BLOCKS}
ANALOG_REFS = frozenset(ANALOG_REFS)
GENERATOR_BLOCK = frozenset(p['ref'] for p in _design.PARTS if p['block'] == 'POWER')
ANALOG_FENCE = ('CH1', 'CH2', 'AWG')          # LR-1: layout.OUTLINE rectangles of these blocks
OUTLINE = {k: list(v) for k, v in _layout.OUTLINE.items()}                         # LR-11 (silk outlines)
BRIDGE_PADS = list(_layout.BRIDGE_PADS)       # (ref, pin, ref, pin): the part joins its two pads (LR-6, LR-8)
# design.BRIDGES: every 0 ohm bridge part (ref, net a, net b). The nets a bridge joins are ONE electrical net for the supply and
# reference rules (LR-6, LR-8), and the part's pads 1 and 2 are joined in the copper graph
BRIDGES = [(ref, '/' + na, '/' + nb) for ref, na, nb, _blk, _why in _design.BRIDGES]

XSENS = ('/A0', '/A1', '/VREF', '/TAP', '/SNS', '/AWG_BNC', '/ADS_', '/AREF', '/AWG_FB', '/AWG_BIN', '/CH1_NP', '/CH2_NP',
         '/CH1_N', '/CH2_N', '/CH1_M', '/CH2_M', '/CH1_IN', '/CH2_IN')               # LR-1: bottom copper forbidden under
INV_NODES = ('/AWG_FB', '/CH1_N', '/CH2_N')   # LR-4: no via, no bottom copper
INV_LEN_NODES = ('/AWG_FB', '/CH1_OUT', '/CH2_OUT')   # LR-4 INV_MAX
# LR-4 pour keep-back. The rule's text: the inverting node is the shortest trace of the stage and the top ground pour is kept
# back from it (at least 0.5 mm). That is about an inverting input with gain resistors, which on this board is /AWG_FB only.
# The first port judged INV_NODES (/AWG_FB, /CH1_N, /CH2_N), the set the old no-via / no-bottom-copper rule used: the wrong set
# for the pour rule. /CH1_N and /CH2_N are divider nodes governed by LR-3, which asks the high-impedance sides to be guarded by
# grounded copper, so pour near them is wanted, not a fault (LR-3's test is the extracted capacitance, see CAP_SELF). A
# follower's inverting pin is tied to its output (/CHn_OUT), the low-impedance output node, which LR-4 covers through the total
# capacitance behind it (Riso / stability budget) and not by a keep-back: its gaps are reported (POUR_INFO_NODES), not judged.
POUR_NODES = ('/AWG_FB',)
POUR_INFO_NODES = ('/CH1_OUT', '/CH2_OUT')
SENSITIVE = ('/A0', '/A1', '/VREF', '/TAP', '/SNS', '/AWG_BNC', '/ADS_', '/CH1_N', '/CH2_N')   # LR-5
HIZ = ('/CH1_N', '/CH1_M1', '/CH1_M2', '/CH1_M3', '/CH1_NP', '/CH2_N', '/CH2_M1', '/CH2_M2', '/CH2_M3', '/CH2_NP')   # LR-3
DIGITAL = ('/SDA', '/SCL')                    # LR-9
GROUPS = {'/+3V3A': {'scope': {'U101', 'C104', 'C105', 'BR101', 'BR102', 'D201', 'D101'},
                     'awg': {'U301', 'C305'}, 'adc': {'U501', 'C502', 'U502', 'C503', 'R512', 'R513', 'BR507'}},
          '/VNEG_G': {'awg': {'U301', 'C306', 'BR401'}}}                               # LR-6 consumer groups
STAR = {'/+3V3A': [('U401', '11'), ('C405', '1'), ('C406', '1'), ('R401', '1'), ('TP401', '1'), ('R407', '1')],
        '/VNEG_G': [('U401', '6'), ('C407', '1'), ('C408', '1'), ('R403', '1')]}      # LR-6 star pads, cut out
# LR-8: route.KELVIN['VREF'] of commit 8a1f7ac (route.py imports pcbnew, so it cannot be imported here): the source pads cut
# out of the VREF net, and the named branches, each a list of 'REF.PIN'
VREF_SOURCE = [('U501', '2'), ('C501', '1')]
VREF_BRANCHES = [[('J602', '1')], [('U502', '4')], [('R514', '1')], [('TP501', '1')], [('R305', '1')],
                 [('R106', '2'), ('R509', '2'), ('BR503', '1')]]
# LR-11
LR_HUNDREDS = {'1': 'CH1', '2': 'CH2', '3': 'AWG', '4': 'POWER', '5': 'REFCAL', '6': 'EDGE'}
TEST_BLOCKS = ('CH1', 'CH2', 'AWG', 'POWER', 'REFCAL')
TP_NETS = {'TP101': '/A1', 'TP201': '/A0', 'TP301': '/AWG_VO', 'TP401': '/+3V3A', 'TP402': '/VNEG', 'TP403': '/+5V_F',
           'TP404': '/GND', 'TP501': '/VREF'}
SILK_WORDS = ('CH1', 'CH2', 'AWG', 'POWER', 'REF / CAL', 'CAL', 'ON')       # the frozen set: the old tool's boards and fixtures carry no identity (v2_layout adds it)
# Arrows. v2 had four signal-flow arrows on the silk (two in CH1, one in CH2, one at POWER); the owner had them removed on 2026-11-13. On a board an
# arrow conventionally means polarity, pin 1 or the direction of insertion, so a flow arrow reads as one of those; the direction of a signal is
# already given by the "CH1 IN", "CH2 IN" and "AWG OUT" labels. Board silk carries designators, pin-1 and polarity marks, connector and test-point
# labels, block names and the identity block, and nothing else. The list (v2_layout re-exports it) stays, empty, as the one place an arrow could be added again, and
# pcbtools/silkarrows.arrowheads (LR-11) finds a head on the board whatever the list says.
ARROWS = []
DESIGNATOR_MIN_H = 0.79
SILK_REQUIRED_PREFIXES = ('U', 'J', 'TP', 'D')   # D30 (1c), owner 2026-11-17: ICs, connectors, test points and diodes always carry a silk
                                                # designator; any other part may carry it on F.Fab instead (found through the ibom)
OUTLINE_STRAYS = ('BR102', 'BR501', 'BR502', 'BR503', 'BR504')   # D30 (1c): bridges outside their block's rectangle, approved 2026-11-17
# LR-2 / LR-7 constants of the old tool
GND = '/GND'                                   # the one ground net
ADC_NETS = ('/A0', '/A1')                      # the nets that reach the Due's ADC pins, in report order (LR-4)
CHANNELS = (
    dict(name='CH1', bnc=('J101', '1'), prot='R101', rnp='R107', opamp='U101', riso='R108', out_pin=('U101', '7'),
         adc_pad=('J602', '7'), out_nets=('/A1', '/CH1_OUT'), hiz_nets=('/CH1_N', '/CH1_M1', '/CH1_M2', '/CH1_M3', '/CH1_NP')),
    dict(name='CH2', bnc=('J201', '1'), prot='R201', rnp='R207', opamp='U101', riso='R208', out_pin=('U101', '1'),
         adc_pad=('J602', '8'), out_nets=('/A0', '/CH2_OUT', '/CH2_RISO'), hiz_nets=('/CH2_N', '/CH2_M1', '/CH2_M2', '/CH2_M3', '/CH2_NP')))                                 # LR-2, LR-4: one record per scope channel
DIVIDER_GROUPS = (('/CH1_N', '/CH1_NP', '/CH1_IN'), ('/CH2_N', '/CH2_NP', '/CH2_IN'))     # LR-2: the channels' divider pads, kept apart
CH_FLOW_TEXT = 'BNC > R1 > Rnp > U101 > Riso > ADC pad'                              # LR-2's message
AWG = dict(name='AWG', dac_net='/DAC0', fb_net='/AWG_FB', back_term=('R301', 'R302'), bnc='J301', shell_pin='2')     # LR-4, LR-7
FEED_PAD = ('J601', '5')                       # LR-2: the Due 5 V feed the generator sits by
BNC_REFS = ('J101', 'J201', 'J301')            # LR-2: the generator is 50 mm from each
QUIET_REFS = ('U501', 'U502', 'R501', 'R506')  # LR-2: reference, ladder and precision ADC, kept KEEPOUT from the generator
RAIL_TEXT = '+3V3A and VNEG'                   # LR-6's pass message
VREF_NET = '/VREF'
TP_PREFIX, TP_PIN, EDGE_BLOCK = 'TP', '1', 'EDGE'          # LR-11
DRC_ARM = dict(ref='R101', pin='1', net='/CH1_N')          # LR-10's arm: a 0.1 mm track on this net, 1 mm from this pad
DIVIDER_X_MAX = 91.0

# fence_check
FENCES = {k: list(v) for k, v in _floorplan.FENCES.items()}
HUNDREDS = {'1': 'SCOPE', '2': 'SCOPE', '3': 'AWG', '4': 'POWER', '5': 'REFCAL', '6': None}    # fence ownership by digit
OWNER_OVERRIDE = {}
TOL_MM = 0.001

# cap (the old cap.py main()): pairs are (label, nets, window pad mm, cell mm), the window is the pair's pads and tracks
# grown by the pad; self capacitances are (net, window pad mm, cell mm). 0.2 mm cells for the long N-N window, 0.1 mm for NP.
CAP_PAIRS = (('N-N', ('/CH1_N', '/CH2_N'), 3.0, 0.2), ('NP-NP (+IN pads)', ('/CH1_NP', '/CH2_NP'), 3.0, 0.1))
CAP_SELF = (('/AWG_FB', 3.0, 0.1), ('/CH1_N', 3.0, 0.1), ('/CH2_N', 3.0, 0.1))
