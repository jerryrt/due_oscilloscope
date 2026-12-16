# Common AFE construction and routing rules

> Review draft for step 8. Applies to AFE-3a and AFE-3b. Frozen AFE-1/2 outputs and shared tools stay unchanged. A board-specific exception needs its own authority. See [requirements](afe-draft.md) and [decision history](../../afe-decisions.md).

Use each parent with all of its parts. LR-11 lists its parts in the text because its status also records D30’s partial supersession. Dimensions are checked against the layout, with extracted values returned to the simulation that set each stage limit.

## Return paths and crossings

D33 governs layouts routed after 2026-12-14. AFE-1 and AFE-2 stay on their frozen checks. The [common brief](../../afe-cleanup/records/COMMON-rules-draft.md) line 9 T0 allowance for 0603 0 Ω bridges is superseded by D33. Functional zero-ohm parts remain distinct. The design pause continues.

| id | requirement | source | status |
|---|---|---|---|
| LR-1 | Use two layers with one unbroken bottom ground plane shared with the Due. Do not split analog and digital ground or cut a slot. Keep the plane whole as far as possible and spread within MC-1 rather than use a third layer. | <a id="lr-1"></a>D12, D33 | umbrella: LR-15, LR-16, LR-17, LR-18, LR-19, LR-20, LR-45 |
| LR-15 | Every bottom trace is a hop between two vias. Exhaust lane and part-orientation options first and use only such a hop for an unavoidable crossing. Never use a bridge part, including a 0 Ω bridge, distinguishing functional links such as PA-7. | D24, D33 | live |
| LR-16 | Limit each hop to 10 mm via centre to via centre. Treat openings within 1.0 mm as one hop using the full combined extent. After refill keep a plane neck ≥0.5 mm beside every hop. | D33, D38 | live |
| LR-17 | Exclude hops beneath LR-3 copper, inverting nodes, VREF and TAP lines. Respect LR-9 and LR-28. List every hop, its centre and drawn lengths, crossings, reason it cannot be avoided and smallest adjacent neck in the layout table. | D33, D37, D38 | live |
| LR-18 | Stitch each top ground pour to the plane with vias. Give every ground pin its own via. | A:276 | live |
| LR-19 | In scope front ends, AWG, reference, ladder and precision ADC, VT-19 judges hops with their vias, slot, inductance and return split modelled. Check other hops by the checker alone unless they affect a protected circuit, then simulate them too. Report and model drawn length as well as centre distance. | D33, D38 | live |
| LR-20 | Every hop must pass nominal and all justified corners. Never decide from all return on one edge or from unvalidated coupling. Send unresolved hops with the limit trace to placement review and apply LR-45. | D38 | live |
| LR-45 | Keep the inductance solver outside the image. Before using estimates for a VT-19 verdict, perform and record a one-time field-solver check outside the image on a centred straight hop, an asymmetric neck and an oblique crossing. Otherwise use the model only to rank and flag hops, with VT-10 establishing compliance. | D38 | live |

## Placement and analog paths

| id | requirement | source | status |
|---|---|---|---|
| LR-2 | Place each channel in one direction from BNC through protection, divider, amplifier and series resistor to the ADC pin. Keep crossings off this path except for LR-4’s permitted hops under A0/A1. Bend to reach the opposite edge with the long run on the low-impedance output side inside LR-4’s budget, never the divider side. | <a id="lr-2"></a>D37, A:277 | umbrella: LR-21 |
| LR-21 | Place both channels side by side with grounded copper and stitching vias between them. Put the rail generator and 5 V feed together by the 5V pin far from the BNCs so pulses return there only through the plane. Keep the reference, ladder and precision ADC together in a quiet zone away from the generator and AWG output. | SC-9, A:277 | live |
| LR-3 | Keep the input resistor chain, compensation capacitor and divider node on the board’s smallest, shortest copper without vias or adjacent traces. Extract strays into the scope sensitivity study and keep compensation within SC-5 calibration. Minimise the clamp loop to its rail and solder-mask the leakage path. | <a id="lr-3"></a>A:278 | umbrella: LR-22 |
| LR-22 | Separate and ground-guard the channels’ high-impedance chains, nodes, capacitors and follower input pads. Extract and check interchannel capacitance against the simulation limit for SC-9 in VT-19. | SC-9, A:278 | live |
| LR-4 | Treat each amplifier as high speed. Put feedback and gain resistors and any feedback switch at the inverting pin, make this node the shortest stage trace measured between pad edges, leave the plane whole beneath and keep top ground pour back at least 0.5 mm. | <a id="lr-4"></a>D32, D33 | umbrella: LR-23, LR-24 |
| LR-23 | Put 100 nF within a few millimetres of each supply pin, with the capacitor’s ground side on a via to the plane next to the capacitor. Put the series isolation resistor at the output pin. | A:279, LR-12 | live |
| LR-24 | Keep total capacitance beyond isolation (clamp, shield trace, header, Due trace and pin) within the value the scope simulation passes with margin. Measure the Due trace on V03, extract the shield trace, state the budget and total and rerun the simulation with both contributions. Use solid plane except LR-1 hops, no vias except header and hop vias, away from precision bus, generator and DAC1. | SM-3, D33 | live |
| LR-5 | Follow the generator datasheet for switching loops, flying and output capacitors at its pins with unbroken plane beneath. Keep high-impedance nodes, ADC and reference traces at least 10 mm from the IC and flying capacitor. This spacing is a design rule. | <a id="lr-5"></a>A:280 | live |
| LR-6 | Star each supply at the generator output capacitors. Give the AWG and each drawing scope channel their own branches with local decoupling and load-end filters on each used rail including shared negative. Keep AWG current out of scope supply copper. | <a id="lr-6"></a>D32, D34, V2-1 | umbrella: LR-25 |
| LR-25 | Return through the single plane, never a star ground. Measure coupling by VT-10 and VT-20. D34 accepts a shared filter branch at U101 on AFE-3a only, while AFE-3b’s LR-6 compliance remains open under D32 because local bypass alone does not satisfy the load-end filter rule. | D32, D34, LR-1 | live |
| LR-7 | Keep the AWG loop short within its zone and route DAC0 directly from header to buffer over plane. Put the output resistor at the BNC and ground each shell there by several vias or equivalent through-hole legs. Return the load current there without crossing the scope zone. | <a id="lr-7"></a>A:282 | umbrella: LR-26 |
| LR-26 | Maintain an electrically short output trace at the stage bandwidth and report its length. Controlled impedance is unnecessary. | A:282 | live |
| LR-8 | Run separate Kelvin traces from the reference pin to the ladder top, each precision input or reference pin fed and the AREF header through PA-7. No ladder current flows in a precision sense trace. | <a id="lr-8"></a>A:283 | umbrella: LR-27 |
| LR-27 | Group ladder resistors together and sense divider resistors together, each set oriented alike away from amplifier heat. Place ratio measurement components at the precision ADC pins. | PA-4, PA-9 | live |

## Digital routes and fabrication

| id | requirement | source | status |
|---|---|---|---|
| LR-9 | Keep the precision bus and all other Due digital lines along edge headers or a bare board edge, outside analog zones and LR-5’s keep-out. Never cross an analog zone on either layer. Clock and data always follow the strict rule. | <a id="lr-9"></a>D14, D37 | umbrella: LR-28, LR-29 |
| LR-28 | SCL and SDA admit no bridge, crossing or via on either board. | D37 Q3 | live |
| LR-29 | Only a static control changing with a setting may enter its own block by the shortest path from the nearest edge pin with RC at the switch. It must never cross another channel, high-impedance divider side or ADC trace. This permission does not authorise analog switches. | D14, V2-7 | live |
| LR-10 | Use board-house rules with margin, minimum track and spacing 0.15 mm and via hole 0.3 mm. Set KiCad 10.x DRC accordingly and pass cleanly. Keep copper at least 0.45 mm from the board edge. | <a id="lr-10"></a>D33, D37, [fabrication](../../../hardware/afe-proto/docs/jlcpcb.md) | umbrella: LR-30, LR-31 |
| LR-30 | Use five widths in mm. Use 0.15 for fine-pitch breakouts and necks, 0.20 for default signals, 0.30 for supply branches, 0.40 for trunks and charge-pump loop and 0.60 for ground-pin connections and widest runs. Pour where wider fits. | D33 | live |
| LR-31 | Keep high-impedance +IN and inverting nodes at 0.15 or 0.20 mm. At a narrower pad neck down to the largest permitted width no greater than its narrow side, never below 0.15 mm. | D33 | live |

## Readability and identity

| id | requirement | source | status |
|---|---|---|---|
| LR-11 | Make the board readable for repair without a schematic. Apply LR-32 to LR-41 together. Keep signal flow one-way and allow no arrows, arrowheads or leader lines on silk, even where direction is ambiguous. | <a id="lr-11"></a>D30, D37, LR-2 | superseded in part by D30 |
| LR-32 | Use one contiguous area per functional block. For the AFE these are CH1, CH2, AWG, POWER, REF and CAL (reference, ladder, precision ADC and calibration header), and the I²C/digital edge. Outline each with a plain rectangle and 1.2 mm corner name, allowing parts to lie outside the rectangle. | A:286, D30 | live |
| LR-33 | Number designators by block, for example 1xx CH1, 2xx CH2, 3xx AWG, 4xx power and 5xx reference/calibration. Put every IC, connector, test point and diode designator on top silk. Other designators go there only if unambiguous, otherwise on F.Fab for the interactive BOM and drawing. | D30 | live |
| LR-34 | Measure from text to bodies and pads and back. Require the correct part and its designator to be nearer by ≥0.15 mm in both directions, comparing mandatory classes only within their kind. Keep text off pads and other courtyards, use no keys or exception lists and leave routed parts and copper in place. | D30 (1c), D37 Q7 | live |
| LR-35 | Set designators 1.0 mm high and legible at the fabrication minimum. Place mandatory classes first with passives yielding, sliding above, then east or west, below, then east or west at 90°. Only 0° and 90° are allowed. | D30 | live |
| LR-36 | Label each block’s key test point on top, reachable when mounted. Include each channel’s ADC pin, the AWG output before back-termination, each rail and the reference. Spread during planning to preserve required labels and identify the calibration header and its on position. | A:286, D30 | live |
| LR-37 | Print the Due pin names 1.0 mm high beside each edge-row socket in the two overhang bands. Generate the names from the header table, including analog, DAC, digital, power and bus labels, without hand transcription. | MC-1, A:286 | live |
| LR-38 | Limit silk to designators, pin-1 and polarity marks, connector and test-point labels, block names and identity/serial markings, including the required pin labels. No QR code. Put file-only pointers on F.Fab. | D30, V:145–154 | live |
| LR-39 | Place the designator and function label at the same offset and orientation in each like connector’s own frame. Check equality to 0.05 mm. Centre each BNC in an equal-margin box with vertical labels in its west margin, inputs aligned and output apart. | D30 | live |
| LR-40 | For AFE BNCs pair CH1 IN, CH2 IN and AWG OUT with J101, J201 and J301 respectively. On top outside the blocks and bands print the configured name at 2.0 mm, model and revision at 1.2 mm and a filled 10 × 3 mm box beside S/N. Use JLCJLCJLCJLC at 1.0 mm on bottom for order marking. | D29, D30, D-V2-18 | live |
| LR-41 | The fabrication script generates one folder per revision in this public repository with fabrication files, BOM, brief board/revision/file README, assembly PDF with F.Fab designators inside outlines and a self-contained offline HTML BOM highlighting clicked parts. Require no KiCad or design files to read it. Pin and hash-check InteractiveHtmlBom in the PCB image with no build-time fetch. | D30 | live |

## Copper geometry

| id | requirement | source | status |
|---|---|---|---|
| LR-13 | Use 0°, 45° or 90° tracks. Bend legs are ≥0.6 mm except fine-pitch breakouts ending within 0.8 mm of same-net fine-pitch pad centre. Enter pads squarely through an edge and never cross a pad of a part where the track does not end. | <a id="lr-13"></a>A:287 | umbrella: LR-42, LR-43 |
| LR-42 | A length-limited sensitive net may daisy-chain through connected same-net pads such as a clamp or test point. End and restart at each pad. | A:287 | live |
| LR-43 | Electrical rules prevail if compliance would lengthen an inverting node or length-limited input net or require moving a part. Name the exception and reason in board configuration, matching exactly one finding per exception, with unmatched entries failing. Spend no electrical margin in cleanup and move no other layout figure toward its limit. | LR-4, A:287 | live |
| LR-14 | Keep the top pour out of dense clusters with straight 0°, 45° or 90° keep-outs. Avoid slivers between pads and clearance arcs wrapping rows of pads and vias. Elsewhere maintain ≥1.0 mm width and no dead fingers. | <a id="lr-14"></a>A:288 | umbrella: LR-44 |
| LR-44 | Clear other nets by 0.3 mm and use thermal reliefs on SMD ground pads with 0.3 mm gap and spoke. Stitch each retained island to the bottom plane by at least one via and remove any island that cannot be stitched. Keep the bottom plane solid, never narrower than 0.5 mm. | A:288 | live |

## Routing priorities for AFE-3a and AFE-3b

Apply the tiers in order after the T0 pass/fail checks. T0 means every live requirement and rule passes, as in the owner’s selection table (D35, criterion 0); it does not import the brief’s own T0 list, which D37 Q6a did not promote. D37 Q6a promotes the five tiers from [COMMON line 9](../../afe-cleanup/records/COMMON-rules-draft.md). They do not add new x1 bindings or relax any electrical or layout limit.

| id | requirement | source | status |
|---|---|---|---|
| LR-46 | T1. Meet the budgets for A0, A1 and analog victims rather than minimising their lengths. | D37 Q6a, LR-4 | live |
| LR-47 | T2. Keep VREF and TAP lines Kelvin routed and subject to LR-5, with no bottom copper under them and no length goal. | D37 Q5, D37 Q6a, LR-8 | live |
| LR-48 | T3. The lengths of +3V3A and VNEG are free. | D37 Q6a, LR-6 | live |
| LR-49 | T4. Keep existing limits for the AWG, SDA and SCL, and the DAC. | D37 Q6a, LR-7, LR-9 | live |
| LR-50 | T5. Address tidiness after the preceding tiers. | D37 Q6a, LR-13, LR-14 | live |

## Checker values, not rules

This inventory records the implementation values used by the checkers. Dimensions are in mm unless marked. Board columns describe the frozen generations, not settings to apply to AFE-3. A checker default cannot override the applicable rule. LR-12 is the checker label for LR-4 decoupling.

| Quantity | Value in the checker or board data | Source and interpretation |
|---|---|---|
| HOP_MAX / HOP_MAX_VIAS | 3.0 / 2 | v1.py:290 and v2.py:56–57. The later 10 mm ceiling comes from D33. HOP_JOIN_TOL does not set the 1.0 mm opening merge. |
| KEEPOUT / POUR_KEEP_BACK | 10.0 / 0.5 | v1.py:291, v2.py:58, pcbtools/rules.py:130. LR-5 and LR-4 govern. |
| INV_MAX / DECOUP_MAX | 5.0 / 3.0 | v1.py:292–294, v2.py:61–62. D32 sets the pad-edge method. LR-23 still says a few millimetres. |
| FB_MAX / DIVIDER_X_MAX | AFE-1 5.0 / 99.0, AFE-2 14.0 / 91.0 | v1.py:293–295, v2.py:59,143. Board-specific checks. |
| OWN_MARGIN / BNC_TOL | 0.25 / 0.05 | pcbtools/silkread.py:34–35. The old courtyard test has no authority over LR-34’s two-way 0.15 mm READ_MARGIN. |
| PIN_LABEL_H / PIN_LABEL_EDGE_MARGIN / PIN_LABEL_PAD_GAP / OVERHANG_STEP | 1.0 / 0.35 / 0.7 / 0.5 | v2_layout.py:62–69. See MC-15 for the sizing interpretation. |
| TRACK_BREAKOUT_REACH / TRACK_NET_WIDTHS | 0.8 / 0.25 default and GND, 0.3 named rails and pump nets | v1_layout.py:23–39, v2_layout.py:131–147. These historical width ceilings do not replace LR-30. |
| FILL_NOTCH_WIDTH / FILL_SHELL_PREFIXES / FILL_RECT_LAYERS | 1.05 / J / F | v1_layout.py and v2_layout.py hold per-board overrides and exception lists. |

The board files above are under [pcbtools/boards](../../../hardware/afe-proto/pcbtools/boards/). The table below transcribes [pcbkit defaults](../../../hardware/pcbkit/pcbkit/rules.py) at the review baseline. Board data can override them. Empty lists and mappings describe defaults only.

| Parameter | Default | Unit or type | Source line |
|---|---|---|---|
| COPPER_LAYERS | 2 | count | 155 |
| GND_VIA_REACH | 3.0 | mm | 156 |
| GND_VIA_TIE | True | bool | 157 |
| HOP_MAX | 3.0 | mm | 281 |
| HOP_MAX_VIAS | 2 | count | 282 |
| HOP_KEEPOUT_PAD | 0.0 | mm | 283 |
| HOP_JOIN_TOL | 0.01 | mm | 284 |
| HOP_VIA_TOL | 0.05 | mm | 285 |
| HOP_SENSITIVE_CLEAR | 0.1 | mm | 286 |
| POUR_INFO_NODES | () | list of net names | 491 |
| OUTLINE_STRAYS | () | list of designators | 645 |
| EDGE_BLOCK | None | block name or None | 646 |
| BLOCK_OVERRIDE | () | list of designators | 647 |
| SHARED_PARTS | {} | dict ref -> home block | 648 |
| SHARED_MARGIN | 0.0 | mm | 649 |
| DESIGNATOR_ADVANCE | 0.95 | fraction of the text height | 737 |
| DESIGNATOR_INK_H | 1.2 | fraction of the text height | 738 |
| DESIGNATOR_GAP_ONE_LABEL | 0.6 | mm | 739 |
| DESIGNATOR_FOREIGN_WAIVED | {} | dict ref -> block | 740 |
| READ_MARGIN | 0.15 | mm | 867 |
| LABEL_TEXTS | {} | dict text -> designator | 870 |
| TRACK_ANGLE_STEP | 45.0 | degrees | 979 |
| TRACK_ANGLE_TOL | 0.5 | degrees | 980 |
| TRACK_MIN_LEG | 0.6 | mm | 981 |
| TRACK_FINE_PITCH | 0.65 | mm | 982 |
| TRACK_MAX_TURN | 180.0 | degrees | 983 |
| TRACK_STAIR_MAX | 1.5 | mm | 984 |
| TRACK_KINK_OFFSET | 0.6 | mm | 985 |
| TRACK_TURN_WINDOW | 3.0 | mm | 986 |
| TRACK_DETOUR_RATIO | 1.5 | x | 987 |
| TRACK_DETOUR_MIN_LEN | 1.0 | mm | 988 |
| TRACK_SPUR_MIN | 0.6 | mm | 989 |
| TRACK_SPUR_CLEAR | 0.6 | mm | 990 |
| TRACK_NET_WIDTHS | {} | {net: mm} | 991 |
| TRACK_WIDTH_TOL | 0.001 | mm | 992 |
| TRACK_BREAKOUT_REACH | 0.0 | mm | 993 |
| TRACK_ENTRY_EDGE_TOL | 0.001 | mm | 994 |
| TRACK_OVERLAP_TOL | 0.001 | mm | 995 |
| GEOMETRY_EXCEPTIONS | [] | [(rule, net, pad_or_ref, reason)] | 996 |
| FILL_LAYERS | ('F', 'B') | layer letters | 1554 |
| FILL_MIN_WIDTH | {'F': 1.0, 'B': 0.5} | mm per layer, or one mm for all | 1555 |
| FILL_DEAD_END_WIDTH | 1.6 | mm | 1556 |
| FILL_LENGTH_FACTOR | 2.0 | x half the width | 1557 |
| FILL_RASTER | 40.0 | pixels per mm | 1558 |
| FILL_MIN_AREA | 0.02 | mm2 | 1559 |
| FILL_ROUGH_LAYERS | ('F',) | layer letters | 1560 |
| FILL_ROUGH_TOL | 0.15 | mm | 1561 |
| FILL_ROUGH_LINK | 2.0 | mm | 1562 |
| FILL_SHELL_PREFIXES | () | designator prefixes | 1563 |
| FILL_GNDPAD_VIA_GAP | 0.05 | mm | 1564 |
| FILL_NOTCH_WIDTH | 0.0 | mm | 1565 |
| FILL_NOTCH_AREA | 0.1 | mm2 | 1566 |
| FILL_GNDPAD_STUB | 0.05 | mm | 1567 |
| FILL_GNDPAD_TIE | 0.6 | mm | 1568 |
| FILL_GNDPAD_MIN | 0.2 | fraction | 1569 |
| FILL_RECT_LAYERS | () | layer letters | 1570 |
| FILL_RECT_SIDE | 3.0 | mm | 1571 |
| FILL_RECT_AREA | 100.0 | mm2 | 1572 |
| FILL_RECT_GAP | 1.0 | mm | 1573 |
| FILL_RECT_TOL | 0.15 | mm | 1574 |
| FILL_RECT_EXACT | 0.05 | mm | 1575 |
| FILL_SHELL_EXCEPTIONS | [] | [(ref, pin, reason) or (ref, pin, reason, x, y)] | 1576 |
| FILL_GNDPAD_EXCEPTIONS | [] | [(ref, pin, reason)] | 1577 |
| FILL_SHELL_MIN | 0.3 | fraction | 1578 |
| FILL_THERMAL_LAYERS | ('F',) | layer letters | 1579 |
| FILL_SOLID_LAYERS | ('B',) | layer letters | 1580 |
