# Plan: hop and via model, D33 checker follow-up (rev 3)

Claude (Opus). PLAN only; nothing changed. Rev 3 answers review round 2; the tables at the end list both rounds.

## 1. Current state

- **Extraction is capacitance only.** `hardware/afe-proto/pcbtools/cap.py` models top copper over a *solid* plane, with no vias and no other layer (cap.py:9-13). v1 types the extracted strays into `v1/sim/model.py:40` (cases A and B, :43-46). AFE-3a's `v3/simulate.py:33-80` sets capacitances only.
- **There is no signal-path L.** The only inductances are scope `rail_l` (`v2/sim/scope/netlib.py:64,97`), the AWG cable ladder (`v2/sim/awg/netlist.py:63-66`), and PW-2's L(d) *(check)* with its +100 nH control (`simtools/pw2.py:27,61`).
- **Entry points:** scope `Riso`→pin (netlib.py:161-162); AWG `Ro`, `bin`, `bp` (netlist.py:124,140,145); ladder RC (`v3/simulate.py:68-80`); a crossed line gets a return L and a signed mutual.
- **What protects a sensitive net now.** AFE-3a's config keeps hops out of fences and from under `XSENS` (`v3/gates.py:33-36`). D33 lets a hop run under anything except LR-3 copper and an inverting node. Dropping the fences and most of XSENS on the new boards rests on that wording (LR-1 and D33(2): the simulation is the final judge). From then on the model and the inventory are the protection.

## 2. The model

**Assumptions** *(check)*: er 4.5, 1.6 mm, 35 µm copper, 25 µm plating. AFE-3a: vias 0.6/0.3 mm, B.Cu zone clearance c = 0.2 mm.

| element | formula | result *(check)* |
|---|---|---|
| via L | 0.2h(ln(4h/d)+1) nH | 1.30 nH |
| via R | ρh/(π((d/2+t)²−(d/2)²)) | 1.1 mΩ |
| via C | 1.41·er·T·D1/(D2−D1), D2 = 1.0 mm | ≤0.60 pF (upper bound) |
| hop R | ρℓ/(wt) | 2.46 mΩ/mm at 0.20 mm |
| hop L′, C′ | CPW, w 0.2 mm, gap 0.2 mm | 89 Ω, 0.49 nH/mm, 0.062 pF/mm |
| top track | microstrip 0.2 mm over 1.6 mm | 146 Ω, 0.83 nH/mm (pw2: 0.87) |
| slot seen by a crossed line | two half-slots in parallel: L_x = L′_s·ℓ1ℓ2/ℓ_o, s = 0.6 mm | L′_s ≈ 0.55 nH/mm; 1.5 nH at mid-slot of 11 mm |
| crossover C | parallel plate | 1 fF plus fringe |

### The mutual: a sensitivity model, not a nominal and not a bound

**Structure, derived by hand in 2-D:**
- The hop's return splits between the slot edges with imbalance a.
- The crossed line's return divides into two detours, L1 = L′_s·ℓ1 + Lx1 and L2 = L′_s·ℓ2 + Lx2, which circulate in opposite senses.
- The Thévenin mutual is then **M = M′(ℓ1·Lx2 − ℓ2·Lx1)/(L1 + L2)**, signed.
- It vanishes when the detours are in proportion and when a = 0. So coupling needs both asymmetries together.

**Not validated:** current redistribution with neck width; shared-return coupling; end vias and feeds; the crossed line's return spreading over about h = 1.6 mm, wider than the 0.6 mm slot; and the cancellation, which depends on estimated detour inductances being in proportion.

**Implementation.** M′ and a are not taken from the thin-wire log formula. They come from one **Ruehli partial-inductance matrix**, with the hop, the two plane strips beside it (each split into filaments, as wide as its measured neck) and the crossed line's detour paths. The complete matrix, including every control case, is checked positive semidefinite. A matrix that fails the check is rejected, never repaired.

**Claim:** it ranks hops and catches gross ones; VT-10 on the board confirms (Q9, Q10).

**Validation:** only against ground truths it does not derive from (Grover's parallel-wire tables, M = 0 for a geometry symmetric by construction) and Q9's one-off field-solver check if approved. Agreement with my own hand formulas is not validation.

**Crossing angle.** The inventory records, for every hop and every track above it, the crossing angle θ and the overlap length:
- **Orthogonal within ±5°** *(author's proposal, for review)*: the direct inductive term is taken as zero. Straight orthogonal conductors have zero Neumann coupling.
- **Oblique or running along:** UNRESOLVED. Oblique conductors couple roughly as cos θ, and a hop running along under a track couples as a parallel pair. Neither is modelled.

**UNRESOLVED.** Also UNRESOLVED:
- bent slots;
- merged groups;
- a crossing within one slot width of an end;
- **every hop that crosses or runs near an AWG or rail net**, which the bound below shows can fail.

Disposition: the owner's placement review before routing (as D32(3) did for AFE-3b), and the trace to the decision record before any reroute. No factor is applied.

**SC-9 figures for an AWG hop under A0** *(check, illustrative, thin-wire inputs)*. Assumed: 20 mA peak, unity victim transfer, 0.781 mV per LSB at 3.20 V.

| case | M | 7 MHz | 10 MHz (SC-9's top) |
|---|---|---|---|
| nominal, symmetric necks | ≈0 | ≈0 | ≈0 |
| asymmetric: a = 0.2, Lx2 = 2 nH, mid-slot, 11 mm | 0.1·(5.5·2)/8.06 ≈ 0.14 nH | 0.15 LSB | 0.22 LSB |
| bound: a = 1, one detour blocked | ≈5.5 nH | 6.2 LSB | 8.8 LSB, fails 2 LSB |

The current, the tone, the transfer and M all decide the result. A real check needs the DAC's actual edges, the AWG loads and return currents, and the sampled victim. The v2 crosstalk case drives the other scope channel at 1, 5 and 10 MHz (`v2/sim/scope/run.py:797-822`), not the AWG.

**Also:** series L ≤12.5 nH is 0.63 Ω at 8 MHz against 22 Ω, but it resonates with 10 pF near 450 MHz, inside the 3 GHz loop sweep (`v2/sim/scope/run.py:416`), so AN-1 needs it. Shunt C ≤1.8 pF counts against LR-4 and the ladder settling. R matters for DC only. The lumped model holds to about 1.6 GHz at 11 mm.

## 3. Pass/fail without a new limit

**Corners:**
- the hop elements at zero, nominal and upper;
- the existing v2 grid: Riso near-zero, 10, 22, 47 and 100 Ω, with Cl 0-100 pF (`v2/sim/scope/run.py:444`);
- the derived and stress ADC models;
- AN-1 at D32(1)'s 10 pF;
- SC-10's Z ≤ 5 kΩ (afe.md SC-10).

**"Upper" defined.** For a and M, upper is the matrix model with its geometric inputs at their extraction uncertainty: the neck width ± one raster cell (0.025 mm), and the clearance as drawn. **The all-on-one-edge bound is reported as context only and is never a verdict input,** because using it would set a limit that decides the design alone.

**SC-9 is a total per channel**, kept separate per aggressor (the other channel, the AWG, the rails) and per acquisition mode (1,022,727 sps on one channel; 523,255 sps per channel on two). It adds:
- the hop M terms;
- the extracted capacitive coupling (cap.py pairs);
- the op-amp's channel-to-channel figure;
- the shared supply and reference;
- the sampled memory between channels.

The Due's own 0.5-2.3 mV is subtracted by VT-10 on the board, not simulated. A per-hop pass is never a channel pass.

**Non-convergence blocks acceptance.**

**Controls show sensitivity only:**
- +100 nH must move AN-1.
- +1 Ω must move the ladder DC error.
- +10 pF must move the bandwidth.
- M×10, capped at a coupling coefficient of 0.9 so the matrix stays positive semidefinite, must move the SC-9 total.

The limits are unchanged; margins are printed and never gated.

## 4. Checker follow-up

**No existing rule is edited:**
- `bottom_hops`' report is fixed at 11 rows and 12 lines (`hardware/pcbkit/tests/test_bottom_hops.py:98,104`).
- `hardware/afe-proto/pcbkit_regress/geometry_v{1,2}.txt` prints every TRACK_* tunable (lines 2-7).
- `bottom_hops` keeps its legacy semantics: summed drawn length, and `nv > HOP_MAX_VIAS` (`hardware/pcbkit/pcbkit/rules.py:393`), which permits fewer than two vias. `HOP_MAX` stays 3.0 (:281).

**New `hop_openings` rule:**
- the new boards' length verdict: via-centre span or drawn length, per Q3;
- exactly two terminal vias;
- openings from the actual zone clearance and antipads;
- transitive merging at `HOP_GROUP_GAP`, with the group's span as its extent;
- `HOP_PLANE_NECK`, measured on a **refilled** board; a fill whose hash differs from a fresh refill in the image is refused;
- `HOP_UNDER` with D33's wording;
- the inventory fields: θ, overlap, a, Lx, and supported or UNRESOLVED.

On the new boards `bottom_hops` keeps only its keep-out-part test: `HOP_SENSITIVE=[]`, no fences, and its length test configured as a backstop no stricter than the new rule.

**New `track_widths` rule:**
- `TRACK_WIDTH_SET`: the five widths.
- `TRACK_HIZ_NETS`: high-impedance +IN and inverting nets exactly 0.15 or 0.20 mm (LR-10).
- `TRACK_PAD_NECK`: only at a pad narrower than the track.

**`hardware/afe-proto/pcbtools/rules.py:47-53`:**
- `HOP_FENCE_BLOCKS`, `HOP_KEEPOUT_REFS` and `HOP_UNDER`, defaulting to today's values.
- `bridges_fitted` normalises 0 Ω spellings (`0`, `0R`, `0 ohm`, `0Ω`, `0 Ω`) and fails any fitted one not in `ZERO_OHM_FUNCTIONAL`.

**New-board settings:**
- `HOP_MAX` 10.0, with exactly two vias;
- `HOP_GROUP_GAP` 1.0;
- `HOP_PLANE_NECK` 0.5;
- `BRIDGE_MAX` 0;
- `HOP_UNDER` set to LR-3's copper and the inverting nodes;
- the width rules;
- new `gate3_v3a.py` and `gate3_v3b.py`, whose hop table carries θ, neck, M and verdict.

**Tests:** boundary mutants killed (10.0 ± ε, gap and neck ± ε, 1 and 3 vias, a transitive chain, 0 Ω spellings, a high-impedance net at 0.30 mm, a wider pad, θ at 85° and 95°), each broken once and logged.

**Frozen outputs:**
- Diffed: `geometry_v{1,2}.txt`, `validate_v{1,2}.txt`, the v1/v2 gate3 tables, and all goldens run with `AFE_GOLDEN_FORCE=1 AFE_RUN_FROZEN=1`.
- **STOP on any byte change.**
- The commit tier stays under 100 s; ngspice runs go to push.

## 5. Sequence, effort, risks

1. Plan review: rounds 1 and 2 are done, and this revision returns to the reviewers.
2. Inventory, `pcbtools/hops.py`: lengths, θ, overlap, necks, ℓ1 and ℓ2, groups, UNRESOLVED. Codex.
3. The matrix model, `simtools/hop.py`, validated against Grover and symmetry. Claude.
4. Baselines without hops.
5. Hooks, corners, the SC-9 totals, the controls. Codex.
6. The checker, then code review.
7. The candidates, both parked: AFE-3a's middle study with zero bridges, and AFE-3b's round 3 from `v3b/phase4b/round1`. Then the UNRESOLVED review, the checks, the simulations and the renders.

**Effort:** 9-14 days for steps 2-6, plus Q9's check if approved: new matrix code, three studies of corner hooks, ngspice convergence (pw2.py), a full release run for the frozen diffs, and review rounds.

**Risks:**
- Most AWG and rail crossings will come out UNRESOLVED, which moves work back to placement.
- SC-9 can fail as a total with no single bad hop.
- The worktrees' git metadata does not resolve on this host *(check)*.

## 6. Owner questions

1. **Every hop must pass at nominal and at every justified corner?** Changes the outcome. Recommend yes.
2. **A group's combined span is its extent?** Changes the outcome. Recommend yes.
3. **Hop length is LR-1's via-centre to via-centre distance, not the drawn track?** Changes the outcome for bent or oblique hops. D32(2) settled drawn length only for inverting nodes. Recommend via-centre as the limit, with drawn length reported and modelled.
4. **If M cannot be derived, is its bound all of the return on one edge?** Changes the outcome. Recommend no: model the split, and leave the rest UNRESOLVED.
5. **UNRESOLVED hops go to placement review and the limit trace?** Changes the outcome. Recommend yes.
6. **No inductance solver in the image?** Confirmation only, tied to Q9. Recommend no solver in the image.
7. **Hops outside the five blocks are judged by the checker alone?** Changes the outcome where such a hop crosses or runs near a protected circuit. Recommend simulating it there, and the checker alone elsewhere.
8. **May a frozen output be regenerated?** Changes the outcome, only if it arises. Recommend no.
9. **Is an unvalidated 2-D estimate of M acceptable as VT-19's final judge, with VT-10 as the confirmation?** Changes the outcome. Recommend yes **only if** a field-solver check of three standard geometries is run once *outside* the image and recorded: a centred straight hop, an asymmetric neck, and an oblique crossing. Without that, the wording should be "the model ranks and flags; VT-10 establishes compliance". That wording is honest because nothing else has tested the model.
10. **Can unvalidated coupling establish compliance?** Changes the outcome. Recommend no (Codex agrees).

## Response to round 1

Accepted in rev 2. The signed model replaces M = L_x; SC-9 is a per-channel total; the corners and controls are added and ×2 is dropped; new rules leave the frozen outputs alone; the order, effort and settings are fixed. Rev 3 supersedes the details.

## Response to round 2

| finding | response |
|---|---|
| Along and oblique hops uncaught (Opus, Codex) | The inventory records θ and overlap for every hop and track; anything outside ±5° is UNRESOLVED. Dropping the fences and XSENS rests on LR-1/D33 |
| The mutual is a sensitivity model (both) | Relabelled, with its unvalidated parts listed. M′ and a come from one Ruehli matrix, the whole matrix is checked PSD, the circular validation is removed, and the honest claim is stated |
| 1.69 LSB contradicts the bound (Opus) | Nominal ≈0, asymmetric 0.15/0.22 LSB, bound 6.2/8.8 LSB; AWG crossings are UNRESOLVED; 10 MHz added |
| "Upper" undefined (Opus) | Upper is extraction uncertainty; the bound is context, not an input |
| Checker and verdict (Codex) | Legacy rule kept; the new rule holds length and exactly two vias; the high-impedance widths are enforced; necks are read from a refilled board; SC-9 per aggressor and mode, with C coupling and memory; the v2 Riso grid; controls are sensitivity only; non-convergence blocks; 0 Ω spellings normalised. Verified at v2/sim/scope/run.py:444 and :797-822 |
| Owner questions | Q6 tied to Q9; Q7 re-marked; Q9 and Q10 added |
