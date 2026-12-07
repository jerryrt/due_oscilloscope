# kicad-happy: a second opinion on the board

[kicad-happy](https://github.com/aklofas/kicad-happy) (MIT) is a third-party
set of KiCad review scripts and agent skills. It is **not part of this
project's workflow or gates**. Use it as an occasional extra reviewer, before
ordering a board for instance. The project's own checks are `pcbtools/`,
`hardware/pcbkit/` and KiCad's ERC and DRC.

## How to use it

| step | choice | why |
|---|---|---|
| Get it | a clone pinned to one commit, outside the repository; not the plugin marketplace | an update cannot change what runs, and no session carries the skills |
| Run it | the analyzer scripts, on a copy of `kicad/` | the design cannot be touched |
| Stay offline | never pass `--lifecycle` | it queries distributors with part numbers |
| Judge it | every finding is a question to check, not a defect | it does not know this board's constraints |
| Keep what is right | a confirmed finding becomes a `pcbkit` rule that has been seen to fail | the gate then depends on code here |

Commit `6b9767e19979cdef91631573753b1547efdbeab9` (v3.0.2) is the one tried.
Python 3.10 or later, no packages. From the repository root:

```sh
repo=$PWD
work=$(mktemp -d)
git clone https://github.com/aklofas/kicad-happy.git "$work/kh"
git -C "$work/kh" checkout 6b9767e19979cdef91631573753b1547efdbeab9
cp -r "$repo/hardware/afe-proto/kicad" "$work/board"
mkdir "$work/out" && cd "$work/out"
k=$work/kh/skills
python3 -I $k/kicad/scripts/analyze_schematic.py ../board/afe-proto.kicad_sch -o sch.json
python3 -I $k/kicad/scripts/analyze_pcb.py ../board/afe-proto.kicad_pcb -o pcb.json
python3 -I $k/emc/scripts/analyze_emc.py --schematic sch.json --pcb pcb.json -o emc.json
cd "$repo"
```

Each JSON file holds a `findings` list with a `severity` and a `rule_id`.

## What it reported on AFE-1

The board in `kicad/` as of commit `a3938200`, 2026-12-06. None of these has
been triaged into a defect or dismissed.

| finding | what is known |
|---|---|
| MH602's courtyard overlaps J605 and J607 | KiCad 10.0.8 DRC reports both too |
| U401 has 3 thermal vias on its pad, the tool wants 5 | not checked against the datasheet |
| The nearest capacitor to U502 is 6.2 mm away, the tool wants under 3 | not checked against the `decoupling` rule's list |
| No fiducials | [jlcpcb.md](jlcpcb.md) covers when assembly needs them |

Likely to be noise for this board, also unchecked:

| finding | likely reason |
|---|---|
| J101, J201, J301 overhang the edge; J606 is close to it | edge connectors and Due header positions |
| J602 to J605 have no ground pin | the Due's header pinout |
| No EMC filtering at the BNCs | a radiated-emissions rule applied to instrument inputs; the input clamps are the thing to confirm |
| Test points on 7% of nets | it counts every net, not the ones to be probed |
| No datasheet directory | the project does not commit vendor files (MC-6) |

## Not tried

Its SPICE, datasheet-extraction, BOM and distributor skills, and AFE-2. The
datasheet skills may cover the most that is missing here; they send part
numbers to distributors and some need API keys.

## If it earns a place

Add a project skill that runs the commands above and reports only findings
that are not already dismissed, with the reason for each dismissal recorded in
a file beside it.
