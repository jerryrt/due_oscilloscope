# Common AFE construction and routing rules

> Review draft for step 8. Applies to AFE-3a and AFE-3b. Frozen AFE-1/2 outputs and shared tools stay unchanged. A board-specific exception needs its own authority. See [requirements](afe-draft.md) and [decision history](../../afe-decisions.md).

Use each parent with all of its parts. LR-11 lists its parts in the text because its status also records D30’s partial supersession. Dimensions are checked against the layout, with extracted values returned to the simulation that set each stage limit.

## Return paths and crossings

| id | requirement | source | status |
|---|---|---|---|
| LR-1 | Use two layers with one unbroken bottom ground plane shared with the Due. Do not split analog and digital ground or cut a slot. Keep the plane whole as far as possible and spread within MC-1 rather than use a third layer. | <a id="lr-1"></a>D12, D33 | umbrella: LR-15, LR-16, LR-17, LR-18, LR-19, LR-20 |
| LR-15 | Try lane and part orientations first. Make an unavoidable crossing only as a bottom hop between two vias, never a bridge part. Fit no 0 Ω bridge, distinguishing functional links such as PA-7. | D24, D33 | live |
| LR-16 | Limit each hop to 10 mm via centre to via centre. Treat openings within 1.0 mm as one hop using the full combined extent. After refill keep a plane neck ≥0.5 mm beside every hop. | D33, D38 | live |
| LR-17 | Exclude hops beneath LR-3 copper, inverting nodes, VREF and TAP lines. Respect LR-9 and LR-28. List every hop, its centre and drawn lengths, crossings, reason it cannot be avoided and smallest adjacent neck in the layout table. | D33, D37, D38 | live |
| LR-18 | Stitch each top ground pour to the plane with vias. Give every ground pin its own via. | A:276 | live |
| LR-19 | In scope front ends, AWG, reference, ladder and precision ADC, VT-19 judges hops with their vias, slot, inductance and return split modelled. Check other hops by the checker alone unless they affect a protected circuit, then simulate them too. Report and model drawn length as well as centre distance. | D33, D38 | live |
| LR-20 | Every hop must pass nominal and all justified corners. Never decide from all return on one edge or from unvalidated coupling. Send unresolved hops with the limit trace to placement review and apply the validation rule below. | D38 | live |

Keep the inductance solver outside the image. For the D38 evaluation, validate once outside the PCB image against a field solver on a centred straight hop, asymmetric neck and oblique crossing before using estimates for a VT-19 verdict. Otherwise the model ranks and flags cases and VT-10 establishes compliance. This work remains paused.

## Placement and analog paths

| id | requirement | source | status |
|---|---|---|---|
| LR-2 | Place each channel in one direction from BNC through protection, divider, amplifier and series resistor to the ADC pin. Keep crossings off this path except for LR-4’s permitted hops under A0/A1. Bend to reach the opposite edge with the long run on the low-impedance output side inside LR-4’s budget, never the divider side. | <a id="lr-2"></a>D37, A:277 | umbrella: LR-21 |
| LR-21 | Place both channels side by side with grounded copper and stitching vias between them. Put the rail generator and 5 V feed together by the 5V pin far from the BNCs so pulses return there only through the plane. Keep the reference, ladder and precision ADC together in a quiet zone away from the generator and AWG output. | SC-9, A:277 | live |
| LR-3 | Keep the input resistor chain, compensation capacitor and divider node on the board’s smallest, shortest copper without vias or adjacent traces. Extract strays into the scope sensitivity study and keep compensation within SC-5 calibration. Minimise the clamp loop to its rail and solder-mask the leakage path. | <a id="lr-3"></a>A:278 | umbrella: LR-22 |
| LR-22 | Separate and ground-guard the channels’ high-impedance chains, nodes, capacitors and follower input pads. Extract and check interchannel capacitance against the simulation limit for SC-9 in VT-19. | SC-9, A:278 | live |
| LR-4 | Treat each amplifier as high speed. Put feedback and gain resistors and any feedback switch at the inverting pin, make this node the shortest stage trace measured between pad edges, leave the plane whole beneath and keep top ground pour back at least 0.5 mm. | <a id="lr-4"></a>D32, D33 | umbrella: LR-23, LR-24 |
| LR-23 | Put 100 nF within a few millimetres of each supply pin with its ground side on a nearby plane via. Place the isolation resistor at the output pin. | A:279, LR-12 | live |
| LR-24 | Budget all capacitance beyond isolation including clamp, shield trace, header, Due trace and pin within what the scope simulation passes with margin. State the value and rerun with V03 measured and shield extracted lengths. Use solid plane except LR-1 hops, no other vias beyond header and hop vias, away from precision bus, generator and DAC1. | SM-3, D33 | live |
| LR-5 | Follow the generator datasheet for switching loops, flying and output capacitors at its pins with unbroken plane beneath. Keep high-impedance nodes, ADC and reference traces at least 10 mm from the IC and flying capacitor. This spacing is a design rule. | <a id="lr-5"></a>A:280 | live |
| LR-6 | Star each supply at the generator output capacitors. Give the AWG and each drawing scope channel their own branches with local decoupling and load-end filters on each used rail including shared negative. Keep AWG current out of scope supply copper. | <a id="lr-6"></a>D32, D34, V2-1 | umbrella: LR-25 |
| LR-25 | Return through the single plane, never a star ground. Measure residual coupling in VT-10 and VT-20. Apply D34’s shared U101 branch only on the authorised board. | D34, LR-1 | live |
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
| LR-11 | Make the board readable for repair without a schematic. Apply LR-32 to LR-41 together. Signal flow is one-way and the silk carries no flow arrows, arrowheads or leaders, even at ambiguous changes of direction. | <a id="lr-11"></a>D30, D37, LR-2 | superseded in part by D30 |
| LR-32 | Use one contiguous area per functional block. For the AFE these are CH1, CH2, AWG, POWER, REF and CAL (reference, ladder, precision ADC and calibration header), and the I²C/digital edge. Outline each with a plain rectangle and 1.2 mm corner name, allowing parts to lie outside the rectangle. | A:286, D30 | live |
| LR-33 | Number designators by block, for example 1xx CH1, 2xx CH2, 3xx AWG, 4xx power and 5xx reference/calibration. Put every IC, connector, test point and diode designator on top silk. Other designators go there only if unambiguous, otherwise on F.Fab for the interactive BOM and drawing. | D30 | live |
| LR-34 | Measure from text to bodies and pads and back. Require the correct part and its designator to be nearer by ≥0.15 mm in both directions, comparing mandatory classes only within their kind. Keep text off pads and other courtyards, use no keys or exception lists and leave routed parts and copper in place. | D30 (1c), D37 Q7 | live |
| LR-35 | Set designators 1.0 mm high and legible at the fabrication minimum. Place mandatory classes first with passives yielding, sliding above, then east or west, below, then east or west at 90°. Only 0° and 90° are allowed. | D30 | live |
| LR-36 | Label each block’s key test point on top, reachable when mounted. Include each ADC pin, AWG before termination, each rail and the reference. Spread during planning to preserve required labels and identify the calibration header and its on position. | A:286, D30 | live |
| LR-37 | Print the Due pin names 1.0 mm high beside each edge-row socket in the two overhang bands. Generate the names from the header table, including analog, DAC, digital, power and bus labels, without hand transcription. | MC-1, A:286 | live |
| LR-38 | Limit silk to designators, pin-1 and polarity marks, connector and test-point labels, block names and identity/serial markings, including the required pin labels. No QR code. Put file-only pointers on F.Fab. | D30, V:145–154 | live |
| LR-39 | Place the designator and function label at the same offset and orientation in each like connector’s own frame. Check equality to 0.05 mm. Centre each BNC in an equal-margin box with vertical labels in its west margin, inputs aligned and output apart. | D30 | live |
| LR-40 | For AFE BNCs pair CH1 IN, CH2 IN and AWG OUT with J101, J201 and J301 respectively. On top outside the blocks and bands print the configured name at 2.0 mm, model and revision at 1.2 mm and a filled 10 × 3 mm box beside S/N. Use JLCJLCJLCJLC at 1.0 mm on bottom for order marking. | D29, D30, D-V2-18 | live |
| LR-41 | Build a public folder per revision with fabrication files, BOM, short board/revision/file README, assembly PDF with F.Fab designators inside outlines and a self-contained interactive HTML BOM highlighting each selected part offline. Require no KiCad or design files to read it. Pin and hash-check InteractiveHtmlBom in the PCB image without build-time fetches. | D30 | live |

## Copper geometry

| id | requirement | source | status |
|---|---|---|---|
| LR-13 | Use 0°, 45° or 90° tracks. Bend legs are ≥0.6 mm except fine-pitch breakouts ending within 0.8 mm of same-net fine-pitch pad centre. Enter pads squarely through an edge and never cross a pad of a part where the track does not end. | <a id="lr-13"></a>A:287 | umbrella: LR-42, LR-43 |
| LR-42 | A length-limited sensitive net may daisy-chain through connected same-net pads such as a clamp or test point. End and restart at each pad. | A:287 | live |
| LR-43 | Electrical rules prevail if compliance would lengthen an inverting node or length-limited input net or require moving a part. Name the exception and reason in board configuration, matching exactly one finding per exception, with unmatched entries failing. Spend no electrical margin in cleanup and move no other layout figure toward its limit. | LR-4, A:287 | live |
| LR-14 | Keep the top pour out of dense clusters with straight 0°, 45° or 90° keep-outs. Avoid slivers between pads and clearance arcs wrapping rows of pads and vias. Elsewhere maintain ≥1.0 mm width and no dead fingers. | <a id="lr-14"></a>A:288 | umbrella: LR-44 |
| LR-44 | Clear other nets by 0.3 mm and use thermal reliefs on SMD ground pads with 0.3 mm gap and spoke. Stitch each retained island to the bottom plane by at least one via and remove any island that cannot be stitched. Keep the bottom plane solid, never narrower than 0.5 mm. | A:288 | live |

## Checker values and pending verification

LR-12 identifies the LR-4 supply decoupling check only. The 3.0 mm decoupling and 5.0 mm inverting-node checker values do not create limits. Apply the promoted T1–T5 layering from D37 Q6a. Exact brief wording *(check)* must be recovered before common-rule approval. Board-specific exceptions, constants and placement criteria require their own step 8 review.
