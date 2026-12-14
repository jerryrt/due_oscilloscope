# J602 (ADCL0) pin order: the defect, AFE-1 and AFE-2 as failed designs, and AFE-3

A working plan, not a settled document: it is revised by commit as the work
proceeds and removed, or folded into the settled documents, when the
correction lands. **No PCB is ordered** (owner, 2026-12-11), and none may be
until this plan is complete.

## 0. Status (owner, 2026-12-13)

| board | state |
|---|---|
| AFE-1 | Failed design. Documented, frozen, not corrected. Its tests are skipped. |
| AFE-2 | Failed design. A correction in place was studied (below) and is not pursued. Documented, frozen, not corrected. Its board-specific tests are skipped. The as-built board is the git tag `afe-2-as-built`. |
| AFE-3 | The replacement: a new placement, from a floorplan derived for the corrected pin order. Its circuit, parts and every owner decision are the ones in `docs/afe.md`. Not ordered. |

The target allocation is section 2's shift: J602 pins 1 and 2 are A0 (CH1) and A1
(CH2), pin 3 is VREF, pins 4 to 8 are TAP5 to TAP1. SCL and SDA keep the strict
LR-9 rule: no bridge, no crossing, no via. The overhang bands hold silk print and
nothing else on top. Sections 3 to 7 below describe the correction as it was planned
for AFE-1 and AFE-2; the guard and the table work (sections 3 and 4) stand and apply
to AFE-3, the rest is kept as the reasoning behind the study.

### AFE-2, corrected in place: why it is not pursued

Two arrangements were mocked on a scratch copy of the board of record, with strict
I2C. Lengths are track lengths summed per net; "bridges" are the 0603 zero-ohm
sites; both are measurements of an unrouted mock, so (check).

| | as built | north | plain |
|---|---:|---:|---:|
| arrangement | | U502 and U501 move to the north edge | ladder 5.08 mm east, U501 and U502 stay |
| CH1 / CH2 track, mm | 57.9 / 46.4 | 71.3 / 57.3 | 77.1 / 66.9 |
| SCL / SDA track, mm | 65.4 / 62.4 | 43.2 / 41.1 | 58.9 / 57.9, open |
| bridges total, over CH1, over CH2 | 13, 3, 2 | 18, 6, 5 | 7, 2, 1 |
| LR-5 (rules.lr5, minimum 10 mm) | 12.1 pass | 12.0 pass | 9.9 fail on A0 |
| I2C hops | 2 | 0 | no compliant path found |

- *Plain* has no route for SCL and SDA to reach the ADC without crossing A0 or A1,
  and fails LR-5. That finding is for this arrangement, not for every placement.
- *North* meets strict I2C but splits the reference block across the board with an
  outline that intrudes into CH1's, adds five bridge pairs over the scope traces and
  lengthens both scope lines by about 24%. The mock had open grounds, a split
  +3V3A feed and an open source leg to R514.
- A placement derived from the corrected pin order (AFE-3) needs eight bridges, four
  over each A line (against eleven over the two scope lines in *north*), and routes
  SCL and SDA along the board's south edge with no crossing.

### Choosing between the two AFE-3 designs (owner, 2026-12-13)

Two agents design AFE-3 independently from the same requirements, each in its own
directory (`v3` and `v3b`). The criteria are fixed before either result is compared,
in this order:

| # | criterion | measured by |
|---|---|---|
| 0 | **T0 passes.** A design that fails a pass/fail rule loses, whatever it scores below | header guard clean, 0 unconnected, DRC with parity 0, LR-1/4/5/6/8/9/13/14, MC-9, bands silk-only, no new part type |
| 1 | **Cost** | BOM cost at 5 and 20 boards, part types, JLC stock, assembly extras (bridges are parts) |
| 2 | **Easy to validate** | number of bridges and crossings, simple topology, checks that run unattended, no hand-measured step, a short MC-4 continuity check for the owner |
| 3 | **Tidiness** (owner's eye on the render) | ranks above performance when the trade is reasonable: performance stays inside every stated limit and gives up little. A trade that is not obviously reasonable goes to a review round |
| 4 | **Performance** | A0/A1 length and shield capacitance, LR-5 margin, I2C length and rise-time margin, simulation margins on extracted parasitics |

How a question is settled between an author and independent reviewers is in
`.claude/skills/review-rounds/SKILL.md`. A design that works and can be tested is preferred to one that is better but hard to
test; where two designs are close on cost, the one that is easier to validate wins even
if its performance figures are lower, as long as T0 and the stated limits hold.

Each design's results are reported in one table in this form, every figure with the
command that makes it; the reviewer reruns the commands in the pinned container
before the owner reads the table.

## 1. The defect

- `due-header-table.md` read the V03 EAGLE net names AD0..AD7 on ADCL0 as
  SAM3X channel numbers and applied A0 = AD7, so its Arduino column for ADCL0
  is reversed. The net names are the Arduino labels: net AD0 joins U1 pad 78,
  which the V03 `.sch` names PA16, and `docs/hardware.md` gives PA16 as A0.
  On the Due, ADCL0 pin 1 is the pad next to VIN, and a real Due's printed
  label there reads A0 (the owner's observation, 2026-12-11).
- Both boards were drawn from the table. `kicad/design.py` and
  `v2/kicad/design.py` put J602 pins 1..8 = VREF, TAP5..TAP1, /A1, /A0, so on
  the Due: VREF on A0, TAP5..TAP1 on A1..A5, CH1 on A6, CH2 on A7.
- Firmware captures A0 alone, A0 with a partner, or A0..A2 (`drivers/acq.c`,
  all three tracks), the host labels channels 7/6/5 as A0/A1/A2, and
  the shield is the one artifact that disagrees, so the shield is what changes.
- Which channel is on A0 was settled by the owner on 2026-12-13: **CH1 on A0,
  CH2 on A1**. `docs/afe.md` had said the reverse since its first version
  (fa7ba547, 2026-11-03), a choice tied to the differential pair's IN+ pin and
  never recorded as a decision; `design.py` (`ADCPIN`) copied it. The spec is
  corrected; `design.py` and the nets change with each board's commit.
- A read-only audit of every netted header pad on both boards (shield pad,
  Due pad under it, U1 pad, SAM3X port pin) found only ADCL0 wrong. DAC0,
  SDA1/SCL1, AREF, +5 V and GND land where intended.
- Every guard derived its expectation from the same source as the error: the
  pin-label silk and its tests come from the table; `pcbtools/boards/v2_checks.py`
  hard-codes the same ADCL0 map and row C2's "tap k on A(k+1) = ADCL0 pin
  7-k; top = pin 1"; `kicad/floorplan.py` says "J602.1 (A7 pad)". MC-4's
  continuity check verifies pin positions, not names.

Neither routed board can be regenerated: the AFE-2 integration script its
README names is not in the tree, and AFE-1's `pcbtools.build` gives placement
only, with routing from Freerouting, `handroutes_v1*.py` and the cleanup
passes. Both corrections are edits to the board of record through the same
passes.

## 2. Target allocation

Only A0 and A1 are fixed by the firmware. The order of the six reference
points on the other pins is a host table, so two allocations are scored in
section 5 and the owner chooses:

| J602 pin | Due | mirror | shift |
|---|---|---|---|
| 1 | A0 (PA16) | /A0 = CH1 | /A0 = CH1 |
| 2 | A1 (PA24) | /A1 = CH2 | /A1 = CH2 |
| 3 | A2 | TAP1 (lowest) | VREF |
| 4..7 | A3..A6 | TAP2..TAP5 | TAP5..TAP2 |
| 8 | A7 (PA2) | VREF | TAP1 |

The shift keeps the reference block's internal order and moves it 5.08 mm
east as a rigid body, with U501 and the Kelvin branch staying west. It inverts
the documented "A2 lowest, A7 top" and makes the sequencer convert the 3.0 V
point immediately before CH1 (ascending channel index), which matters only if
reference points and a scope channel are ever converted in one sequence; the
sample-and-hold memory is the effect to check.

## 3. Step 1: the guard, landed first

A check in `pcbtools`, run in the PCB image, that cannot share the error:

- **Input from the artifact.** Each shield edge-socket pad's net comes from
  the `.kicad_pcb`, never from `design.py`.
- **Resolution by port name.** Shield pad, the Due pad under it (V03
  `.kicad_pcb`, the frame offset from the board config), U1 pad, SAM3X port
  name from the V03 `.sch`, then the Arduino label from the PAxx map of
  `docs/hardware.md`, held in the test as data with its source named. The
  token "ADn" is never parsed: it means the Arduino label in EAGLE and the
  chip channel in `frame.h`, which is the original misreading.
- **Intent declared by net name in the test.** /A0 on A0, /A1 on A1, DAC0,
  SDA1, SCL1, AREF, +5 V and GND on theirs; the reference points on the
  chosen allocation once it is chosen, and until then only the requirement
  that they occupy A2..A7.
- **Every table row and the printed silk.** The same resolution checks every
  row of `due-header-table.md` and every pin label printed on the bands, so
  the rows still marked *(check)* are held by a test.
- **A floor.** It fails if fewer netted header pads are examined than the
  boards carry, and on any unresolved lookup.
- **The owner's observation as data.** VIN's neighbour on ADCL0 is A0,
  recorded in `hardware/reference/arduino-due/hardware-observations.json`.
- **Broken on purpose.** It must fail on both boards today; pass on a scratch
  copy with J602 corrected; fail on a mirrored frame; fail when the channel
  reading is re-applied; fail when one other pin moves (DAC0 to DAC1).
  `__pycache__` is cleared around each mutation.
- **Landed now, green, as its own control.** Each board carries a strict
  expected-failure entry for the known defect, so the suite stays green and
  goes red if the defect disappears unnoticed. Each board's correction
  deletes its entry. The same commit adds a do-not-order note to both
  `FAB.md` files.

## 4. Step 2: the table's label column and the silk

One commit, because the table feeds both boards' pin-label silk and tests:

- `due-header-table.md`: ADCL0 Arduino column A0..A7 for pins 1..8, the
  note that EAGLE net names are Arduino labels, section 3's mating rows, and
  section 4's allocation rows **as built** (CH1 on A6, CH2 on A7, the
  reference points on A0..A5). Section 4 moves to the target when both
  boards are corrected.
- `pinlabels --write` on both boards; the inline table in
  `tests/pcbtools/test_pinlabels.py` (not a frozen fixture); the pin-label
  tests green.
- The silk then reads the Due's true labels over pins whose nets are still
  wrong, which the guard's expected-failure entries record.

## 5. Step 3: the floorplan, chosen from a render (AFE-2: studied, see section 0)

The scope outputs come down at x 66.04 / 68.58 today and must reach x 50.80 /
53.34. No crossing-free route exists: the scope block is east and pins 1..2
are the west end, and the south strip under the pad rows has 0.99 mm for its
three lanes (reviewer's figures, to be re-measured). The candidates:

- **North and west around REF/CAL**, with +3V3A, I2C and AREF bridging over
  the A lines (LR-1 and D24: the other net hops over a continuous ADC trace,
  never the reverse), for each of the two allocations.
- Whatever `planar.py` finds with fewer crossings.

Running A0/A1 across the reference zone is excluded (LR-2, LR-8).

Before drafting, set the stop criteria:

- **Length and capacitance.** A0/A1 are 36.2/51.0 mm on AFE-1 and
  46.4/57.9 mm on AFE-2 today (measured from the boards of record, track
  segments only, 2026-12-13) and gain at least about 18 mm (reviewer's
  figure, to be re-measured on a drafted route). The LR-4 / SC-10 capacitance budget the scope simulation
  allows is stated first, from the gate-3 data, and an option above it is
  rejected.
- **LR-5.** J602 pin 1 is 17.0 mm (AFE-1, C402) and 19.7 mm (AFE-2, C409)
  from the charge pump's flying capacitor, measured footprint origin to
  origin; the scope outputs' route will pass closer than the pins, and a west
  corridor near x 48 was put at about 11-13 mm by the reviewer (to be
  measured on a drafted route). LR-5's 10 mm is a
  design rule, not a simulation, so the margin is shown to the owner.

Each option is scored on `planar.py` crossings and bridges, A-line length and
extracted capacitance (`pcbtools/cap.py`), spacing to the reference points,
VREF and the AWG (SC-9), the VREF Kelvin legs, the bottom plane (LR-1), LR-5,
and the fence and interface table. One mock-up of the preferred option per
board is rendered with 2x crops, and the owner chooses by eye before any
routing.

### 5.1 First two mock-ups on AFE-2 (scratch copies, 2026-12-13): both fail

Both were routed on a scratch copy and measured; neither is a candidate.

- **Mirror allocation, A lines north and west around REF/CAL.** CH1's source
  (y 33-41) is north of CH2's (y 27), so the outside line is CH1 and it must
  land on pin 2 while CH2 lands on pin 1: one A/A crossing, which LR-1
  forbids. As drawn: A0 79.5 mm and A1 115.8 mm (46.4 and 57.9 today), 7 and 9
  crossings including VREF twice, 7.8-9.2 mm from C409 (LR-5 wants 10), 19 DRC
  errors.
- **Shift allocation, REF/CAL 5.08 mm east, CH1 on A0.** The moved fence
  swallows CH2's source and CH1's D101, and CH2 cannot leave towards the north
  west; with CH2 sent south and under the fence: 104.3 and 63.2 mm, 9 and 8
  crossings including all six ladder stubs, 92 DRC errors.
- **Conclusion.** A west route is not a fix: it costs 30 to 60 mm per line and
  crosses the reference zone or the power lanes. Remaining candidates: A lines
  through the overhang band under the pin-name labels (needs the owner's
  leave, LR-11), a block move, or reopening decision 1 (scope on A6/A7).

## 6. Steps 4 and 5: one atomic commit per board (not carried out; AFE-2 is frozen)

Each board lands in one commit, because its schematic, board and checks must
agree (schematic parity): `design.py`, the regenerated schematic, the board,
its configuration, its fab package and its gate-3 hash.

Files that encode J602 or the geometry around it:

- `kicad/design.py`, `v2/kicad/design.py`
- `pcbtools/boards/v1.py` (ARM_HEADER, adc_pad, VREF_BRANCHES),
  `pcbtools/boards/v2.py` (adc_pad, VREF_BRANCHES)
- `pcbtools/boards/v2_checks.py` (the ADCL0 map, row C2 and its mutation
  arm, which must catch a mirrored header)
- `pcbtools/boards/planar_v1.py`, `v1_layout.py` exceptions,
  `handroutes_v1b.py`, `gate3_v1.py` prose
- `kicad/layout.py` (the ladder "above A7..A2"), updated to match the board
  of record, since the board is edited directly
- `kicad/floorplan.py` and `floorplan_table.md`
- `cap_converged_v2_integrated.json`, the `copper_cleanup/cc_*` data,
  `v2/tasks/status-leds`

`tests/fixtures/` is frozen history and stays.

Per board, in the image:

1. Apply the net change with the `pcbkit` editor, move parts per the chosen
   mock-up, reroute the affected nets, then the house passes (stairs, stubs,
   GND vias, rectangle pours, `refill_zones`).
2. Silk: pin labels, designators, block outlines.
3. Checks at full severity: KiCad DRC with schematic parity,
   `pcbtools.check`, the fence check, `planar.py`, the copper-cleanup
   checks, the pin-label tests, the guard with this board's entry deleted,
   and the full `afe-proto` tier.
4. Simulation on extracted parasitics: the scope block's bandwidth, settling
   and crosstalk (SC-9, SC-10) and the reference points' settling into the
   ADC, compared against the current figures.
5. The gate-3 and fab packages, BOM and placement file, renders, and 2x
   before/after crops of every changed block, reviewed before the owner is
   asked to accept the board.

After both boards: section 4 of the table moves to the target, and the
do-not-order notes come off.

## 7. Documents

Pin-related corrections ride with the commits above: `docs/afe.md` 4.1 and
the ladder rows (PA-8, PA-9, MC-9) as built, and the reference-point pins.
Numbers come from the tools in sections 3 to 6, never from review reports, and
the text follows `docs/writing.md`.

Unrelated corrections found by the ladder reviews are separate commits: the
AWG offset filter (150 ohm and 2 x 10 uF), the sim report generator's "eight
249 ohm", the measured-tap drift figure, and `afe-v2.md`'s residue.

## 8. Coordination and landing

- Before work starts, check the AFE issues and the standing pages for anyone
  editing these board files, and say on the AFE PCB issue that the correction
  is in progress.
- Kernel-style commits, each green in the image. No push without the owner.
- After landing: the cause and the guard on the AFE PCB issue, this plan
  removed or folded into the settled documents, and the branch deleted.

## 9. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| 1 | Correct the shield, not the firmware | Yes |
| 2 | Allocation: mirror or shift (section 2) | After the section 5 scores |
| 3 | Floorplan option, from the render | After the mock-ups |
| 4 | Board order: AFE-1 first, AFE-2 first, or both | Owner's |
| 5 | MC-4 reworded so continuity checks label identity (the A0 socket to PA16), not only position | Yes |
| 6 | A `CLAUDE.md` bullet: V03 net names ADn are Arduino labels; pin names are verified chip-pin first, never from a table | Yes |
| 7 | Push or pull request when done | Owner's |

## 10. Risks

- Longer A lines may cost bandwidth and settling margin; a floorplan that
  cannot meet the stop criteria needs a block move, which widens the change.
- The correction runs through the same post-processing passes as the boards
  of record; a pass that no longer reproduces its result is found by the
  house checks, not by inspection.
- The V03 reference is continuity-verified only by the owner's label check;
  MC-4 continuity before any order still stands.
