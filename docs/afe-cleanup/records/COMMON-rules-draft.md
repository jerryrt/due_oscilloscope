# Common brief (read fully). Repo: your cwd, a git worktree of the Arduino Due oscilloscope. AFE shield under hardware/afe-proto/.
Read first: CLAUDE.md, docs/afe.md (spec; MC-*, LR-*, DF-*), hardware/afe-proto/docs/j602-correction-plan.md, hardware/afe-proto/docs/due-header-table.md (esp. §2.5), hardware/afe-proto/pcbtools/header_identity.py and its test.
## The defect
On the AFE shield the J602 analog-header pin order was derived from a misread table. Reference ladder landed on Due A0..A5, scope channels on A6/A7; firmware and host expect the scope channels on A0/A1. Arduino labels A0..A7 are chip ADC channels AD7..AD0 (descending). Name a pin from its SAM3X port, never from an "ADn" net token. Guard: hardware/afe-proto/pcbtools/header_identity.py.
## Owner rulings (all binding, none to be re-litigated)
- CH1 = A0, CH2 = A1 (CH1's source is the north one on the board; any planar route puts north on pin 1). J602 pins 3..8 carry VREF then TAP5..TAP1 (shift allocation), pins 1/2 = A0/A1.
- MC-1: the two overhang bands hold silk print and NOTHING else on top: no tracks, vias, pour, pads or parts. Bottom GND plane fills them. In-band routing is rejected.
- Blocks may be moved; board area is not a constraint (MC-12).
- Layered constraints, not minimum length for every path: T0 pass/fail = guard clean with 0 unconnected, DRC 0, LR-1 bridges only 0603 0-ohm, LR-4, LR-5 (via rules.lr5 only), LR-6, LR-8, LR-9, LR-13, LR-14, MC-9, copper-to-edge 0.45, bands silk-only, no new part type. T1: A0/A1 and analog victims budgeted not shortened. T2: VREF/TAP Kelvin topology, LR-5, no bottom copper under them, no length goal. T3: +3V3A and VNEG length free. T4: AWG, SDA/SCL, DAC keep existing limits. T5: tidiness.
- I2C (SCL/SDA): STRICT LR-9. No 0603 hops. SCL and SDA must NOT cross A0 or A1, nor hop anything. If no legal route exists, report that with the reason; do not force it.
- DAC0 only is connected (MC-9). CH1 on A0 and CH2 on A1 must be pinned by a NEW guard test (guard today passes mirror or shift alike).
- No push, no PR, no PCB order. Commit only on your own branch, Linux-kernel style with Signed-off-by: Jerry Tian <jerryrt@gmail.com>. Do not edit anything outside your assigned directory/branch.
- Docs follow docs/writing.md (no narrating corrections, no issue numbers). Unmeasured figures marked (check).
- Mock up before rules: the owner judges layout by eye. Render, crop at 2x, look at it yourself before reporting.
## Process: PHASES. Stop at the end of each phase and write PHASE-N-REPORT.md in your cwd (untracked) then exit. The reviewer (Claude) reviews and starts the next phase with you. Never run ahead.
- Phase 1 PLAN (no board file edits): state your understanding, the constraints, the topology/corridor analysis including how SCL/SDA reach their ADC without crossing A0/A1, risks, and the exact steps for phases 2-4. Say honestly if the strict I2C rule makes your design infeasible and what you would move.
Build tools: PCB work runs in the pinned container: docker/pcb/run.sh (see hardware/afe-proto/README.md, v2/layout/render.sh header). Check what is runnable before promising anything.
