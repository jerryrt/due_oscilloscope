# x1 review · Due shield requirements

**Decision requested**

Does each revised row, including the parts listed with it, preserve the obligation you accepted for the SDR shield? Mark **yes** or **no** for each ID. For a no, identify the clause and the wording or scope needed. Leave uncertain rows open.

The [scope message](../records/X1-ACCEPTANCE-2026-12-17.md) recorded on 2026-12-16 in 14335dc3 accepted the ID set and scope only. No wording verdict is recorded here. The **client** is the project owner, distinct from the contractor. This preserves purchasing, board verification and decision authority under D8, D10, D35, D39 and the original MC-12.

[SY-9 and SY-10](../../sdr-requirements.md#the-radio) govern the SDR reading. Use the 21 IDs in “these rows of [afe.md]” only. Apply SMA ports and filter jumpers in place of the AFE connector and option rows. A cross-reference supplies context and does not add an independent AFE requirement to that set. PR numbers in the SDR requirements are local.

- **PW-2 where a rail is made** applies to the parent and PW-9 only under that condition. SD-27 remains open. This vote does not resolve the 100 mA averaging question.
- **MC-1's standoff requirement** remains excluded under SY-10. MC-1 already says no standoff. Keep both anchors through merge to main and coordinate deletion of that redundant exception and the corresponding L6 check afterwards.

**Routing of IDs.** MC and PW stay in [A](afe-draft.md). Under Q13 option A the LR IDs in A §11.1 route to the [common rules](rules-draft.md) in step 8. This is the proposed end state, with no step 6 edits to the current LR definitions. A yes on an LR ID includes acceptance of that redirect and the listed parts. LR-12 remains a checker label.

Each comparison shows the original A cell on the left and the exact proposed requirement cells on the right. “Shared” below means read for this shield under SY-9, with the stated qualifications. The scope note governs the examples. The listed AFE-only rows are outside this vote. Each TSV row names its parent here for the full scope note. Source and status cells appear in the linked drafts. [Clause-by-clause trace](x1-clauses.tsv) and [amendments](x1-amendments.tsv).

## MC-1 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-1](afe-draft.md#mc-1)

Apply the stack, headers, support and both band rules. Keep SY-10’s standoff exclusion. Substitute SMA access for BNC access. Confirm the approximately 15 mm end overhang and the proposed band geometry on the SDR outline *(check)*.

MC-15 disclosure · [v2_layout.py](../../../hardware/afe-proto/pcbtools/boards/v2_layout.py) uses the overhang needed after pad inset and clearances. CANRX ink is 4.824 mm. The [calculation](afe-draft.md#band-sizing) rounds 4.184 mm up to 4.5 mm. Rounding ink alone would give 5.0 mm.

**AFE only** · MC-18. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:254 | Proposed · shared under SY-9 |
|---|---|
| A custom shield PCB stacked on the Due through stacking headers that carry every Due pin through, with the Due's pin positions taken from the V03 reference ([Due V03 in KiCad](../../../hardware/reference/arduino-due/v03/README.md)). **The shield uses only the edge headers (2026-11-11):** the precision ADC is on a software bus (PA-3) and the Due's 6-pin `SPI0` header is not connected. **Outline (2026-11-11):** at most 100 × 53.34 mm (the Due's depth), inside the board house's 100 × 100 mm price tier. **Amended by the owner, 2026-11-13: two overhang bands.** The outline extends past the Due by one band on each long edge, so the shield is centred over the Due: the analog-header edge (the edge along the J601 to J603 sockets) and the opposite edge. **Why:** the bands carry the Due's own pin names (LR-11), printed 1.0 mm high. The longest, CANRX, is 4.82 mm long at that height and must fit between the board edge and the socket pads, so the band depth is that length rounded up to the next 0.5 mm, computed in `pcbtools/boards/v2_layout.py` (4.5 mm on this board). **What a band holds:** on the top layer, nothing but silk print: no tracks, vias, pour, pads or parts. A rule area on F.Cu (`analog edge band`, `far edge band`) enforces the tracks, vias and pour. The bottom layer has no rule area: its ground plane fills each band to the copper-to-edge clearance, so the edge lanes have a full return and an edge nick touches only ground. **Consequence for routing:** the AWG's supply and offset lanes run under the analog-header socket row, outside the band, because A1 and A0 wall off every other path. The board is then 100 × 62.34 mm, still inside the same price tier. It covers every Due header but not the Due's header-free end over its USB connectors and power jack, whose 11 mm jack the shield would otherwise sit on, and it overhangs the Due's other end by about 15 mm for the BNCs (MC-8), with no mounting hole and no standoff: the shield rests on the stacking sockets alone (owner, 2026-12-13; the earlier standoff on the Due's mounting hole nearest the overhang is dropped). It is a new KiCad project under `hardware/afe-proto` | **MC-1** · umbrella: MC-15, MC-16, MC-17<br>Use a custom shield stacked on the Due with stacking headers passing every pin through at the Due V03 positions. Use only the edge headers and leave the separate six-pin SPI0 header disconnected. The shield rests on the stacking sockets alone, with no mounting hole and no standoff.<br><br>**MC-15** · live<br>Keep the base within 100 × 53.34 mm with equal bands along both long edges (J601–J603 and opposite). Fit the longest 1.0 mm pin label between edge and pads, rounding required overhang up to the next 0.5 mm. The reference calculation gives 4.5 mm per side and 100 × 62.34 mm within the 100 × 100 mm price tier.<br><br>**MC-16** · live<br>Allow only silk on the band tops, with no tracks, vias, pour, pads or parts. Use the analog edge band and far edge band F.Cu rule areas for tracks, vias and pour. Leave the bottom free of rule areas and fill both bands with ground up to the copper-to-edge clearance.<br><br>**MC-17** · live<br>Cover every Due header but leave the header-free USB and power-jack end clear of the shield, including the 11 mm jack. Overhang the opposite end about 15 mm for the connectors. |

## MC-3 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-3](afe-draft.md#mc-3)

Apply controlled two-layer construction and service assembly. SM-3’s bandwidth is AFE context only.

| Original · A:255 | Proposed · shared under SY-9 |
|---|---|
| A custom 2-layer PCB with a ground plane, surface-mount parts wherever possible. The equivalent-time path (SM-3, about 8 MHz) needs a controlled layout and does not work on a proto board. It is assembled by the board house's service (D10, MC-12) | **MC-3** · live<br>Use a custom two-layer PCB with a ground plane, surface-mount parts wherever possible and board-house assembly. The equivalent-time path needs controlled layout and cannot use a proto board. |

## MC-4 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-4](afe-draft.md#mc-4)

Use the client’s actual SDR bench boards for the continuity check. Chip identities stay common.

| Original · A:256 | Proposed · shared under SY-9 |
|---|---|
| Header pin positions and names come from the Due V03 KiCad reference. Before the first round is ordered, continuity on the owner's boards checks both: each pad's position, and its identity, that the pad labelled A0 reaches the SAM3X's PA16 (and A1 PA24, DAC0 PB15). Names are resolved by chip pin, never from a table or a net-name token | **MC-4** · live<br>Take header positions and names from the Due V03 KiCad reference. Before ordering round one, verify each pad’s position and identity by continuity on the client’s boards (A0 to PA16, A1 to PA24, DAC0 to PB15). Resolve names by chip pin, never from a table or net-name token. |

## MC-5 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-5](afe-draft.md#mc-5)

All SDR nets and both KiCad checks.

| Original · A:257 | Proposed · shared under SY-9 |
|---|---|
| The design records which header pin every net uses, in a table, and passes KiCad 10.x's electrical and design rule checks | **MC-5** · live<br>The design records which header pin every net uses, in a table, and passes KiCad 10.x's electrical and design rule checks |

## MC-6 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-6](afe-draft.md#mc-6)

All SDR models including local vendor models and the project’s own models.

| Original · A:258 | Proposed · shared under SY-9 |
|---|---|
| Design files use KiCad 10.x. Simulation models carry provenance and hashes. **Only redistributable models are committed (2026-11-11):** a vendor model whose licence forbids redistribution is used locally, fetched by a script that pins its hash, and never committed. The project's own behavioural models are fitted to datasheet figures, state the figures and their source, and are licensed CC-BY-SA 4.0 by a licence file in the models folder | **MC-6** · umbrella: MC-19<br>Use KiCad 10.x and record simulation model provenance and hashes. Commit only redistributable models. Fetch a restricted vendor model locally with a script pinning its hash and never commit it.<br><br>**MC-19** · live<br>Fit project behavioural models to datasheet figures. State the figures and sources and license the models under CC-BY-SA 4.0 with a licence file in the models folder. |

## MC-9 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-9](afe-draft.md#mc-9)

Unused pins, net table, top access and continuity apply. Allocate ladder and AREF pins only by the SDR’s own design.

**AFE only** · MC-20. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:261 | Proposed · shared under SY-9 |
|---|---|
| Every Due pin the AFE does not use passes through the board unchanged. No AFE net connects to a pin outside the header-pin table of MC-5, which lists A2 to A9 as the ladder's (PA-9) (checked by continuity), no part or wire covers a header socket, and every exported pin stays reachable from the top of the stack. AREF is a used pin (PA-7) | **MC-9** · live<br>Pass every unused Due pin through unchanged and connect only pins listed in MC-5. Cover no header socket with a part or wire and leave every exported pin reachable from above. Verify assignments by continuity. |

## MC-10 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-10](afe-draft.md#mc-10)

Use shield connectors and external cables where applicable. SMA ports and filter jumpers replace AFE connector and option choices. No AFE tee wiring is imposed. The general loopback-jumper ban stays. V2-5’s named calibration exception is AFE-only.

**AFE only** · MC-11, V2-5, MC-21. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:262 | Proposed · shared under SY-9 |
|---|---|
| All external connections are made on the AFE board. Nothing is wired to the Due's own headers while it is installed, and no loopback jumper (such as DAC0 to A0) is wired while the AFE circuit is fitted. Loopback is by an external cable between the AWG connector and a scope input connector | **MC-10** · live<br>Make all external connections on the shield and wire nothing to the Due’s own headers while it is installed. No loopback jumper of any kind (including DAC0 to A0) may be wired with the circuit fitted. Loop back by an external cable from the output connector to an input connector. |

## MC-12 · ☐ Yes  ☐ No

**Destination** · A §11 · [docs/afe.md#MC-12](afe-draft.md#mc-12)

Apply the Extended combination prerequisite and Basic preference, cost minimisation, client decisions, stock and review pricing. Saving area by spending a margin remains undesirable. Keep SDR CO-1. No AFE quantities, target, Phase 3 parts, BNCs or AFE-only dual and passive choices.

**AFE only** · MC-26, MC-27, MC-28, MC-29, MC-30, V2-2, V2-3, V2-4. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:264 | Proposed · shared under SY-9 |
|---|---|
| **Part-type count decides the build (2026-11-11).** At 20 to 100 boards per order, each distinct part type carries a loading fee and a stock risk, so the number of part types is the build's deciding cost factor. A requirement that forces a part type may be relaxed to remove it: the design lists each such relaxation with the requirement, the new value, the types it removes and the cost saved, and the owner decides. **For an Extended part, more placements of part types already in the bill of materials are preferred to a new type (2026-11-11); a new Basic type, which carries no loading fee, is preferred to extra placements that build its value from existing types (2026-11-12, D27):** a value is first built from series or parallel combinations of existing types, and a new type is added only when no combination meets the requirement. **Board area is not a constraint** on the Mega-size shield (2026-11-11): extra placements, larger packages and room between the fast path and noisy parts are all affordable, and a trade that saves area at the cost of a part type or a margin is not wanted. **Cheap assembly (decided 2026-11-10, D10).** The board is built for the board house's assembly service at the lowest cost: parts from the service's own stock, one side populated, standard passives no smaller than 0603 (an unfitted-by-default part may be larger), no BGA, and as few distinct part numbers as the circuit allows. Precision parts that must be a specific value (reference, converters, the input-network resistors; the ladder reuses the 249 Ω 0.1% type, PA-9) are the exceptions and are chosen for accuracy first. The contractor lists the board house's stock status of every part and the number of unique parts; a part the service lacks is justified in the design review. The hand-fitted parts are only the BNC connectors, the stacking headers (D8, MC-1; the overhang's standoff, screw and nut were dropped by the owner, 2026-12-13); the headers are a generic Mega stacking set the owner buys, not a board-house part (2026-11-11), and the design review prices all of them. Part-size and stock limits are the service's, not yet verified *(check)*. **Cost target (2026-11-11): about $35 per board for the first batch, PCB included**, ordered from the board house's China-domestic service; **the owner accepted the design's $37.0 to $37.4 per board at 20 boards and $31.5 to $31.7 at 100 (2026-11-11)**, with the PCB and the hand-fitted parts included, the six-tap ladder kept over the $1.37 a 1% ladder would save. **Batch size (2026-11-10):** the first order is at most 20 boards and later orders at most 100, so per-order costs (setup, stencil, a loading fee per distinct non-library part) are a large share of each board's cost. Therefore: one part number is reused wherever its function allows, with the two scope amplifiers in separate packages (SC-9) and the AWG stage in its own (its rails), while the two channels' mid-rail buffers may share one dual package (2026-11-11, SC-9 still holding); every part that is not a precision part comes from the service's basic library; and the design review gives the per-board cost at 20 and at 100, with Phase 3 fitted on every board (2026-11-11: the owner keeps the reference and the precision ADC on every board) | **MC-12** · umbrella: MC-22, MC-23, MC-24, MC-25<br>Minimise distinct part types as the deciding build cost. For each proposed relaxation to eliminate a type, list the requirement, new value, types removed and savings. The client decides each proposed relaxation.<br><br>**MC-22** · live<br>Reuse part numbers wherever their function permits. For an Extended part, first use more placements of types already in the BOM in series or parallel and add a new Extended type only when no combination meets the requirement. Prefer one new Basic type over extra placements combining existing types.<br><br>**MC-23** · live<br>Board area within the outline is not a constraint. Allow extra placements, larger packages and space between fast paths and noisy parts. Saving area at the cost of a part type or any margin is not wanted.<br><br>**MC-24** · live<br>Minimise board-house assembly cost using the service’s own stock, one populated side, no BGA and standard passives at least 0603 (normally unfitted parts may be larger). Minimise distinct part numbers. The service sets the part-size and stock limits *(check)*.<br><br>**MC-25** · live<br>The contractor lists stock status for every part and counts unique parts. At design review justify any part the service lacks and price every hand-fitted item. Use the basic library for nonprecision parts subject to the defined exceptions. |

## PW-1 · ☐ Yes  ☐ No

**Destination** · A §10 · [docs/afe.md#PW-1](afe-draft.md#pw-1)

Apply the 5V source, centring-only sensing permission and budgets to the SDR operating loads. SD-27’s average versus peak question stays open. The AFE short and reset cases confer no SDR exemption.

**AFE only** · V2-1, PW-3, PW-11. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:239 | Proposed · shared under SY-9 |
|---|---|
| **(decided 2026-11-10)** Power only from the Due's 5V pin. The AFE makes its own 3.3 V and negative rails, and never loads the Due's 3.3 V pin, which is also the Due's AREF: current drawn from it would modulate the ADC's reference (PW-4). The 3.3 V pin may be sensed for centring (SC-2, AW-7) at microamps, as AREF (section 4.1); the AREF header pin is not, because a stock Due leaves it unconnected. The AFE draws at most 100 mA in normal operation with any AWG load AW-4 allows, and the Due and the AFE together at most 450 mA, a margin under USB 2.0's 500 mA per port. The Due is budgeted at 300 mA (D7), so the total budget is 400 mA, and 400 mA, not 450, is the design target: each USB port reaches the Due's 5 V rail through a 500 mA polyfuse (F1 on the native port, F2 on the programming port, in the V03 board file), whose hold current falls as it warms *(check the derating)* | **PW-1** · umbrella: PW-8<br>Draw power only through the Due 5V pin and generate local rails on the shield (USB supply, with barrel-jack ripple covered by PW-6). Never load the Due’s 3.3 V pin, which supplies AREF. For centring, that pin may be sensed as AREF at microamps, never the disconnected stock AREF header pin.<br><br>**PW-8** · live<br>Draw at most 100 mA in normal operation with any permitted load and keep Due plus shield within 450 mA. Budget 300 mA for the Due and design for 400 mA combined. Check the 500 mA USB polyfuse derating *(check)*. |

## PW-2 · ☐ Yes  ☐ No

**Destination** · A §10 · [docs/afe.md#PW-2](afe-draft.md#pw-2)

Only where a rail is made. Apply ripple and converter-frequency duties to applicable SDR paths. Use SDR noise and spur limits, without importing SC-6 or AW-6 numbers or requiring an AFE rail.

**AFE only** · PW-10. See the [AFE draft](afe-draft.md) for those separate duties.

| Original · A:240 | Proposed · shared under SY-9 |
|---|---|
| Any negative or extra rail is made on the AFE, with ripple at the amplifier supply pins of at most 20 mV. Ripple and its harmonics that reach the ADC pin or the AWG output, through each stage's supply rejection at that frequency, count against SC-6 and AW-6: a switching rail inside the 8 MHz path is rejected far less than at low frequency. **The switching frequency of any converter is chosen with the wide path in mind (2026-11-10):** the contractor states it, and either places it where filtering and layout bring its residue under SC-6 and AW-6, or fixes it so the line it leaves can be identified and is not a moving spur. The residue at the ADC pin and at the AWG output is shown by AN-5 | **PW-2** · umbrella: PW-9<br>Any negative or extra rail is made on the shield, with ripple at amplifier supply pins ≤20 mV. Include ripple and harmonics reaching the ADC pin or AWG output through frequency-dependent supply rejection in SC-6 and AW-6.<br><br>**PW-9** · live<br>Choose and state each switching frequency for the wide path. The contractor either places it where filtering and layout meet the noise limits or fixes it so the residual line can be identified and does not move. Show the residual at the ADC and AWG by AN-5. |

## PW-4 · ☐ Yes  ☐ No

**Destination** · A §10 · [docs/afe.md#PW-4](afe-draft.md#pw-4)

Both Due nodes, stated band and quadrature calculation. SC-6 is explanatory.

| Original · A:242 | Proposed · shared under SY-9 |
|---|---|
| The rms noise on the Due 3.3 V pin and AREF rises by at most 0.3 mV over DC to 1 MHz when the AFE is connected. AREF noise enters every reading in proportion to the code, so 0.3 mV is at most 0.15 mV at mid-scale, below SC-6. The rise is calculated as sqrt(on² − off²) | **PW-4** · live<br>The rms noise on the Due 3.3 V pin and AREF rises by at most 0.3 mV over DC to 1 MHz when the AFE is connected. AREF noise enters every reading in proportion to the code, so 0.3 mV is at most 0.15 mV at mid-scale, below SC-6. The rise is calculated as sqrt(on² − off²) |

## PW-5 · ☐ Yes  ☐ No

**Destination** · A §10 · [docs/afe.md#PW-5](afe-draft.md#pw-5)

No board modification.

| Original · A:243 | Proposed · shared under SY-9 |
|---|---|
| No Due modification | **PW-5** · live<br>No Due modification |

## PW-6 · ☐ Yes  ☐ No

**Destination** · A §10 · [docs/afe.md#PW-6](afe-draft.md#pw-6)

Keep the complete text unchanged pending Q6. Apply the supply range, dropout, drop calculation, ripple and protection to SDR loads. PR-2 here belongs to AFE. Inside the SDR file PR numbers are local. Confirm translation of the low-voltage protection to SDR PR-1 *(check)*.

| Original · A:244 | Proposed · shared under SY-9 |
|---|---|
| **Input voltage range (2026-11-10, minimum 2026-11-11).** The AFE meets every requirement with the Due's 5V pin anywhere from the minimum to 5.25 V. **The minimum is 4.50 V (2026-11-11)**: 3.20 V plus the worst-case dropout of the Due's 3.3 V regulator. The owner's boards carry an AMS1117, whose datasheet gives 1.3 V maximum at 0.8 A and no figure at lighter load; the V03 board file's NCP1117 needs less (1.20 V maximum at 800 mA). The minimum is lowered only if a Due's 3.3 V pin reads at least 3.20 V with a lower voltage fed into its 5V pin, so that AREF stays inside SC-2's 3.20 to 3.30 V across the whole range; SC-2 is not relaxed for a low 5V pin. USB 2.0 allows 4.75 to 5.25 V at a host port and as low as about 4.4 V at a bus-powered device after the cable; on the Due the path from a USB port to the 5V pin is a 500 mA polyfuse and a P-MOSFET (FDN340P, T1 and T2 in the V03 board file), and the contractor computes its drop at the budgeted current. The Due's 3.3 V, which is its AREF, comes from an NCP1117 linear regulator on that 5 V rail; it needs about 1 V of headroom *(check)*, so AREF leaves regulation as the 5V pin falls toward 4.3 V and follows it down from there; the contractor computes the minimum from the regulator's dropout at the Due's load. On barrel-jack power the Due's 5 V comes from its LM2734Y switching regulator (IC2) instead, and its ripple counts under PW-2. Below 4.4 V the AFE may stop meeting its limits but keeps PR-2 | **PW-6** · live<br>**Input voltage range (2026-11-10, minimum 2026-11-11).** The AFE meets every requirement with the Due's 5V pin anywhere from the minimum to 5.25 V. **The minimum is 4.50 V (2026-11-11)**: 3.20 V plus the worst-case dropout of the Due's 3.3 V regulator. The owner's boards carry an AMS1117, whose datasheet gives 1.3 V maximum at 0.8 A and no figure at lighter load; the V03 board file's NCP1117 needs less (1.20 V maximum at 800 mA). The minimum is lowered only if a Due's 3.3 V pin reads at least 3.20 V with a lower voltage fed into its 5V pin, so that AREF stays inside SC-2's 3.20 to 3.30 V across the whole range; SC-2 is not relaxed for a low 5V pin. USB 2.0 allows 4.75 to 5.25 V at a host port and as low as about 4.4 V at a bus-powered device after the cable; on the Due the path from a USB port to the 5V pin is a 500 mA polyfuse and a P-MOSFET (FDN340P, T1 and T2 in the V03 board file), and the contractor computes its drop at the budgeted current. The Due's 3.3 V, which is its AREF, comes from an NCP1117 linear regulator on that 5 V rail; it needs about 1 V of headroom *(check)*, so AREF leaves regulation as the 5V pin falls toward 4.3 V and follows it down from there; the contractor computes the minimum from the regulator's dropout at the Due's load. On barrel-jack power the Due's 5 V comes from its LM2734Y switching regulator (IC2) instead, and its ripple counts under PW-2. Below 4.4 V the AFE may stop meeting its limits but keeps PR-2 |

## LR-1 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-1](rules-draft.md#lr-1)

Apply plane, hops, bridges, stitching, reporting and return checks. Use corresponding SDR sensitive circuits. Confirm the SDR verification equivalent for VT-19 and VT-10 *(check)*. LR-45 contains the full D38 validation condition. Confirm its SDR application explicitly. AFE-only tier rows LR-46 through LR-50 add no SY-9 bindings.

| Original · A:276 | Proposed · shared under SY-9 |
|---|---|
| **Two layers, one unbroken ground plane on the bottom, and no split (2026-11-12, D12).** The Due has one ground and the AFE has one: no separate analog and digital ground, no slot. A bottom trace is a hop between two vias, at most 10 mm from via centre to via centre; two hops whose plane openings are within 1.0 mm of each other count as one hop of their combined span. No hop runs under LR-3's copper or under an inverting node. The refilled plane keeps a neck of at least 0.5 mm beside every hop, and the plane is kept whole as far as the layout allows (owner, 2026-12-14, D33); for a hop in the scope front ends, the AWG stage, the reference, the ladder or the precision ADC, the layout-extracted simulation (VT-19), with the hop's vias and slot in its model, is the final judge. Ground pours on the top layer are stitched to the plane with vias, and so is every part's ground pin, by its own via. **A layout that cannot meet this spreads out within MC-1's outline; it never takes a third layer.** Where a crossing is unavoidable after the lane and part-orientation options (D24, D33) it is made by such a hop, never by a bridge part: no 0 Ω bridge is fitted (a 0 Ω part with a circuit function, such as PA-7's AREF link, is not a bridge). Every hop is listed in the layout table with its length, what it crosses, why it cannot be avoided and the smallest neck beside it | **LR-1** · umbrella: LR-15, LR-16, LR-17, LR-18, LR-19, LR-20, LR-45<br>Use two layers with one unbroken bottom ground plane shared with the Due. Do not split analog and digital ground or cut a slot. Keep the plane whole as far as possible and spread within MC-1 rather than use a third layer.<br><br>**LR-15** · live<br>Every bottom trace is a hop between two vias. Exhaust lane and part-orientation options first and use only such a hop for an unavoidable crossing. Never use a bridge part, including a 0 Ω bridge, distinguishing functional links such as PA-7.<br><br>**LR-16** · live<br>Limit each hop to 10 mm via centre to via centre. Treat openings within 1.0 mm as one hop using the full combined extent. After refill keep a plane neck ≥0.5 mm beside every hop.<br><br>**LR-17** · live<br>Exclude hops beneath LR-3 copper, inverting nodes, VREF and TAP lines. Respect LR-9 and LR-28. List every hop, its centre and drawn lengths, crossings, reason it cannot be avoided and smallest adjacent neck in the layout table.<br><br>**LR-18** · live<br>Stitch each top ground pour to the plane with vias. Give every ground pin its own via.<br><br>**LR-19** · live<br>In scope front ends, AWG, reference, ladder and precision ADC, VT-19 judges hops with their vias, slot, inductance and return split modelled. Check other hops by the checker alone unless they affect a protected circuit, then simulate them too. Report and model drawn length as well as centre distance.<br><br>**LR-20** · live<br>Every hop must pass nominal and all justified corners. Never decide from all return on one edge or from unvalidated coupling. Send unresolved hops with the limit trace to placement review and apply LR-45.<br><br>**LR-45** · live<br>Keep the inductance solver outside the image. Before using estimates for a VT-19 verdict, perform and record a one-time field-solver check outside the image on a centred straight hop, an asymmetric neck and an oblique crossing. Otherwise use the model only to rank and flag hops, with VT-10 establishing compliance. |

## LR-2 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-2](rules-draft.md#lr-2)

Apply to corresponding signal chains, guarded channels and quiet zones where present. Use SMA for BNC. Preserve LR-4’s constrained crossing allowance.

| Original · A:277 | Proposed · shared under SY-9 |
|---|---|
| **Zones by placement, signal flowing one way.** Each channel runs as one line from its BNC through the protection and divider, the op-amp and the series resistor to its Due ADC pin, with nothing crossing it. The BNCs and the ADC pins are on different edges of the Due, so the line bends, and **its long run is on the op-amp's output side** (low impedance, inside LR-4's capacitance budget), never on the divider side. The two scope channels sit side by side with grounded copper and stitching vias between them (SC-9). The rail generator and the 5 V feed sit together at the far end from the BNCs, by the Due's 5V pin, so the generator's input-current pulses return to that pin through the plane and nowhere else. The reference, ladder and precision ADC form a quiet zone away from both the rail generator and the AWG output stage | **LR-2** · umbrella: LR-21<br>Place each channel in one direction from BNC through protection, divider, amplifier and series resistor to the ADC pin. Keep crossings off this path except for LR-4’s permitted hops under A0/A1. Bend to reach the opposite edge with the long run on the low-impedance output side inside LR-4’s budget, never the divider side.<br><br>**LR-21** · live<br>Place both channels side by side with grounded copper and stitching vias between them. Put the rail generator and 5 V feed together by the 5V pin far from the BNCs so pulses return there only through the plane. Keep the reference, ladder and precision ADC together in a quiet zone away from the generator and AWG output. |

## LR-4 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-4](rules-draft.md#lr-4)

Apply to each amplifier and applicable ADC route. The board-specific capacitance evidence belongs to the corresponding design. LR-12 remains checker-only.

| Original · A:279 | Proposed · shared under SY-9 |
|---|---|
| **Each op-amp is laid out as the high-speed part it is.** The feedback and gain resistors, and any switch in the feedback path, sit at the inverting pin, and the inverting node is the shortest trace of the stage. **The plane under it stays whole**; the top-layer ground pour is kept back from it (at least 0.5 mm, a design value), since on 2 layers that pour, not the plane 1.5 mm below, is what adds its capacitance. Each supply pin has its 100 nF within a few millimetres, with the ground side on a via to the plane next to it. The series isolation resistor sits at the output pin. **The total capacitance behind it** (the pin clamp, the shield trace, the header, the Due's own trace to the pin, and the pin) stays inside the value the scope simulation passes with margin; the design states that value once the Due-side trace has been measured on the V03 reference and the shield trace extracted, and reruns the simulation with them. That path is the equivalent-time path (SM-3, about 8 MHz): over solid plane except at LR-1 hops (D33), with no via beyond the header and those hops' vias, and away from the precision ADC's bus, the rail generator and DAC1 | **LR-4** · umbrella: LR-23, LR-24<br>Treat each amplifier as high speed. Put feedback and gain resistors and any feedback switch at the inverting pin, make this node the shortest stage trace measured between pad edges, leave the plane whole beneath and keep top ground pour back at least 0.5 mm.<br><br>**LR-23** · live<br>Put 100 nF within a few millimetres of each supply pin, with the capacitor’s ground side on a via to the plane next to the capacitor. Put the series isolation resistor at the output pin.<br><br>**LR-24** · live<br>Keep total capacitance beyond isolation (clamp, shield trace, header, Due trace and pin) within the value the scope simulation passes with margin. Measure the Due trace on V03, extract the shield trace, state the budget and total and rerun the simulation with both contributions. Use solid plane except LR-1 hops, no vias except header and hop vias, away from precision bus, generator and DAC1. |

## LR-9 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-9](rules-draft.md#lr-9)

Apply to Due digital lines including clock and data, with the static-control permission only under its conditions. Confirm the precise SDA/SCL restriction on the SDR board.

| Original · A:284 | Proposed · shared under SY-9 |
|---|---|
| **Digital lines stay at the edge.** The precision ADC's bus and every other Due digital line the AFE uses run along the board's edges, by the edge headers or along a bare edge, outside every analog zone and LR-5's keep-out, and never cross an analog zone on either layer (D14). **A static control line** (a range or ratio switch select, which changes only when the setting does) **may enter its own block's zone** by the shortest path from the nearest edge pin, with an RC at the switch; it never crosses another channel, a divider's high-impedance side or an ADC trace. Clock and data lines keep the strict rule | **LR-9** · umbrella: LR-28, LR-29<br>Keep the precision bus and all other Due digital lines along edge headers or a bare board edge, outside analog zones and LR-5’s keep-out. Never cross an analog zone on either layer. Clock and data always follow the strict rule.<br><br>**LR-28** · live<br>SCL and SDA admit no bridge, crossing or via on either board.<br><br>**LR-29** · live<br>Only a static control changing with a setting may enter its own block by the shortest path from the nearest edge pin with RC at the switch. It must never cross another channel, high-impedance divider side or ADC trace. This permission does not authorise analog switches. |

## LR-10 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-10](rules-draft.md#lr-10)

Apply the common fabrication rules, widths, necks, edge clearance and DRC. Confirm the promoted 0.45 mm clearance.

| Original · A:285 | Proposed · shared under SY-9 |
|---|---|
| **The board house's rules, with margin.** 0.15 mm trace and space and a 0.3 mm via hole at least, so no extra charge (`hardware/afe-proto/docs/jlcpcb.md`), with KiCad 10.x's design rule check set to those values, and clean. Tracks use one set of five widths, 0.15, 0.20, 0.30, 0.40 and 0.60 mm (floor, fine-pitch breakouts and necks; default signal; supply branches; supply trunks and the charge-pump loop; ground-pin connections and the widest runs), a pour where wider fits; high-impedance +IN and inverting nodes stay at 0.15 or 0.20 mm; a track meets a narrower pad by necking down to the largest permitted width no wider than the pad's narrow side, never below 0.15 mm (D33) | **LR-10** · umbrella: LR-30, LR-31<br>Use board-house rules with margin, minimum track and spacing 0.15 mm and via hole 0.3 mm. Set KiCad 10.x DRC accordingly and pass cleanly. Keep copper at least 0.45 mm from the board edge.<br><br>**LR-30** · live<br>Use five widths in mm. Use 0.15 for fine-pitch breakouts and necks, 0.20 for default signals, 0.30 for supply branches, 0.40 for trunks and charge-pump loop and 0.60 for ground-pin connections and widest runs. Pour where wider fits.<br><br>**LR-31** · live<br>Keep high-impedance +IN and inverting nodes at 0.15 or 0.20 mm. At a narrower pad neck down to the largest permitted width no greater than its narrow side, never below 0.15 mm. |

## LR-11 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-11](rules-draft.md#lr-11)

Use SDR functional blocks, key nodes, SMA names, actual pin assignments and identity. Confirm common legibility, placement, identity and marking rules, the fabrication-script package in this public repository and the full arrow ban. Confirm the equivalent SDR key nodes without adding test points on every ADC pin. AFE example names and BNC geometry do not rename SDR connectors.

| Original · A:286 | Proposed · shared under SY-9 |
|---|---|
| **The board reads without the schematic (owner, 2026-11-12).** Parts are placed in functional blocks, one contiguous area each, so that a person with only the board can find and fix a fault: **CH1, CH2, AWG, POWER, REF and CAL** (the reference, the ladder, the precision ADC and the calibration header), and the I²C and digital edge. Each block is outlined on the silkscreen and named in it, signal flow runs one way through it (LR-2) with an arrow where it is not obvious, and the BNCs, the CAL header and its "on" position are labelled. **Reference designators are numbered by block** (for example 1xx for CH1, 2xx for CH2, 3xx for the AWG, 4xx for power, 5xx for the reference and calibration), so a designator says where its part is. Every designator on the silk is printed beside its part, legible at the board house's minimum silkscreen size; which ones are on the silk is D30's (1c). **Each block has a labelled test point on its key node** (each channel's ADC pin, the AWG output before its back-termination, each rail, the reference), on top, reachable with the shield on the Due. Where the board is tight, it spreads out rather than drop a label (LR-1, D12). **The two overhang bands carry the Due's own pin names (owner, 2026-11-13):** beside each socket of the edge rows, the label the Due prints for that pin (A0 to A11, DAC0, DAC1, CANRX, CANTX, the power pins, D0 to D13, SCL1, SDA1, AREF and the rest, taken from the header table, not typed by hand), since the shield covers the Due's own silkscreen and a jumper wire added to a socket must be findable without the Due's own silkscreen. **What the silk carries (owner, 2026-11-13, amended 2026-11-14 by D30):** designators, pin-1 and polarity marks, connector and test-point labels, block names, and the name, revision and S/N block (D29), and nothing else: no arrows, arrowheads or leader lines on the silkscreen (a pointer that is only for a reader of the files belongs on F.Fab). **"Beside its part" is measured, not judged (D30):** the nearest courtyard to a designator's text is its own part's, by at least 0.25 mm, or, in a block held tight on purpose, the part has its place in its cluster's key; and every connector of one type carries its designator and its function label at the same place in its own frame. | **LR-11** · superseded in part by D30<br>Make the board readable for repair without a schematic. Apply LR-32 to LR-41 together. Keep signal flow one-way and allow no arrows, arrowheads or leader lines on silk, even where direction is ambiguous.<br><br>**LR-32** · live<br>Use one contiguous area per functional block. For the AFE these are CH1, CH2, AWG, POWER, REF and CAL (reference, ladder, precision ADC and calibration header), and the I²C/digital edge. Outline each with a plain rectangle and 1.2 mm corner name, allowing parts to lie outside the rectangle.<br><br>**LR-33** · live<br>Number designators by block, for example 1xx CH1, 2xx CH2, 3xx AWG, 4xx power and 5xx reference/calibration. Put every IC, connector, test point and diode designator on top silk. Other designators go there only if unambiguous, otherwise on F.Fab for the interactive BOM and drawing.<br><br>**LR-34** · live<br>Measure from text to bodies and pads and back. Require the correct part and its designator to be nearer by ≥0.15 mm in both directions, comparing mandatory classes only within their kind. Keep text off pads and other courtyards, use no keys or exception lists and leave routed parts and copper in place.<br><br>**LR-35** · live<br>Set designators 1.0 mm high and legible at the fabrication minimum. Place mandatory classes first with passives yielding, sliding above, then east or west, below, then east or west at 90°. Only 0° and 90° are allowed.<br><br>**LR-36** · live<br>Label each block’s key test point on top, reachable when mounted. Include each channel’s ADC pin, the AWG output before back-termination, each rail and the reference. Spread during planning to preserve required labels and identify the calibration header and its on position.<br><br>**LR-37** · live<br>Print the Due pin names 1.0 mm high beside each edge-row socket in the two overhang bands. Generate the names from the header table, including analog, DAC, digital, power and bus labels, without hand transcription.<br><br>**LR-38** · live<br>Limit silk to designators, pin-1 and polarity marks, connector and test-point labels, block names and identity/serial markings, including the required pin labels. No QR code. Put file-only pointers on F.Fab.<br><br>**LR-39** · live<br>Place the designator and function label at the same offset and orientation in each like connector’s own frame. Check equality to 0.05 mm. Centre each BNC in an equal-margin box with vertical labels in its west margin, inputs aligned and output apart.<br><br>**LR-40** · live<br>For AFE BNCs pair CH1 IN, CH2 IN and AWG OUT with J101, J201 and J301 respectively. On top outside the blocks and bands print the configured name at 2.0 mm, model and revision at 1.2 mm and a filled 10 × 3 mm box beside S/N. Use JLCJLCJLCJLC at 1.0 mm on bottom for order marking.<br><br>**LR-41** · live<br>The fabrication script generates one folder per revision in this public repository with fabrication files, BOM, brief board/revision/file README, assembly PDF with F.Fab designators inside outlines and a self-contained offline HTML BOM highlighting clicked parts. Require no KiCad or design files to read it. Pin and hash-check InteractiveHtmlBom in the PCB image with no build-time fetch. |

## LR-13 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-13](rules-draft.md#lr-13)

Apply geometry and the one-finding exception discipline without spending electrical margin.

| Original · A:287 | Proposed · shared under SY-9 |
|---|---|
| **Copper reads as drawn by hand (owner, 2026-11-18).** Every track runs at 0°, 45° or 90°; no bend has a leg under 0.6 mm, except the legs out of a fine-pitch pad (a leg ending within 0.8 mm of a same-net fine-pitch pad centre counts as its breakout); a track enters a pad square through an edge; and no track crosses a pad of a part it does not end on. **An electrical rule wins over this one:** where meeting it would lengthen an inverting node (LR-4) or a length-limited input net, or would need a part to move, the finding is a named exception in the board configuration with its reason, each exception matching exactly one finding, and an exception that matches none fails the row. A length-limited sensitive net may pass through the pads of its own net that it connects at (a daisy chain through a clamp or test point), ending on each pad and restarting from it. **The cleanup that meets this row spends no electrical margin:** no figure of another LR row moves toward its limit | **LR-13** · umbrella: LR-42, LR-43<br>Use 0°, 45° or 90° tracks. Bend legs are ≥0.6 mm except fine-pitch breakouts ending within 0.8 mm of same-net fine-pitch pad centre. Enter pads squarely through an edge and never cross a pad of a part where the track does not end.<br><br>**LR-42** · live<br>A length-limited sensitive net may daisy-chain through connected same-net pads such as a clamp or test point. End and restart at each pad.<br><br>**LR-43** · live<br>Electrical rules prevail if compliance would lengthen an inverting node or length-limited input net or require moving a part. Name the exception and reason in board configuration, matching exactly one finding per exception, with unmatched entries failing. Spend no electrical margin in cleanup and move no other layout figure toward its limit. |

## LR-14 · ☐ Yes  ☐ No

**Destination** · A §11.1 → common rules · [docs/afe-rules.md#LR-14](rules-draft.md#lr-14)

Apply both layers’ pour and return constraints.

| Original · A:288 | Proposed · shared under SY-9 |
|---|---|
| **The ground pours are clean (owner, 2026-11-18).** The top pour stops at straight-edged keep-outs (0°, 45° and 90° edges only) over dense clusters, so it never runs as slivers between pads or wraps a row of pads and vias in clearance arcs; elsewhere no part of it is narrower than 1.0 mm and no finger ends dead; it keeps 0.3 mm from other nets and joins its SMD ground pads by thermal reliefs (0.3 mm gap and spoke); and each kept pour island is stitched to the bottom plane by at least one via, while one that cannot be stitched is removed, not left floating. The bottom ground plane stays solid, with no part narrower than 0.5 mm | **LR-14** · umbrella: LR-44<br>Keep the top pour out of dense clusters with straight 0°, 45° or 90° keep-outs. Avoid slivers between pads and clearance arcs wrapping rows of pads and vias. Elsewhere maintain ≥1.0 mm width and no dead fingers.<br><br>**LR-44** · live<br>Clear other nets by 0.3 mm and use thermal reliefs on SMD ground pads with 0.3 mm gap and spoke. Stitch each retained island to the bottom plane by at least one via and remove any island that cannot be stitched. Keep the bottom plane solid, never narrower than 0.5 mm. |
