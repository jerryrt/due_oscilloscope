# Measurement records

One JSON line per run, written by `tools/phase0.py`, flushed and fsynced
before the next run starts. Each line carries the values, the arguments,
and the provenance block that makes it attributable - firmware identity,
host, `host/` revision, wiring, instrument, probe ratio as *told*.

Read one with `python3 tools/phase0.py <metric> --report`, which needs no
bench. The summary it prints is derived and deliberately not committed:
a derived file in the tree is a second home for a number that already
has one.

## What is here

| file | method | what it is evidence for |
|---|---|---|
| `phase0-settle.jsonl` | current | `settle` as the tool now runs it - 7 runs in place |
| `phase0-settle-levelrefine.jsonl` | level found by refinement, still *chosen* by the coarse median | that refining faithfully refines the wrong level: one run in seven landed on the square's low level |
| `phase0-settle-asfound.jsonl` | as found on 2026-08-27, before the guards | the 118 us "settling tail", and the 82% run-to-run spread underneath it. 7 in place, 7 across reflashes |

The names carry the method because the method changed between them, and
a spread taken across two methods is not a spread.
`docs/measurement-suite.md` has the argument and the verdict.

## Scope transfers

`records/calibration/<board_uid>.jsonl`, one row per run of
`tools/scope_transfer.py`: DAC code, the pin as the bench scope reads it and the
same board's ADC code, with the scope's identity, settings and datasheet error
bound. `tools/board_profile.py` puts the latest run and the range of the
repeats into the board's profile. The figures are as that scope sees them, not
absolute volts.

## ETS records

Equivalent-time captures of a PRBS7 from a Due's DAC (`docs/ets-mode.md`). Every
row is one run or one re-reading of a raw capture; raw captures (8-16 M samples)
are not kept, so a re-reading is reproducible only while its raw file exists on
the bench that took it.

| file | method | evidence for | bench, board, image | code that read it |
|---|---|---|---|---|
| `ets-phase0-montreal5-b.jsonl` | `ets_phase0.py loop`, one board, host-fed PRBS7 | seven DAC rates 200 kHz to 1.607 MHz: eye, edges, repetition, duplex loss | `montreal5`, probes fitted, Track B `8d3f2b2-dirty`; the rows carry the board's `uid` in `ident` and no `bench` field, because the station declares only its probes | `ac2325d-dirty` |
| `ets-phase0-montreal5-b-scope.jsonl` | `ets_phase0.py both`, the same with a Rigol DS1102E on DAC0 (probe ratio x1 in software, switch unknown) | the fold and an independent instrument agree on the edge | same | same |
| `ets-cross-linux-x1.jsonl` | `ets_cross.py both`, `resolution`: DUT1 DAC0 into DUT2 A0, two crystals | the clock ratio (-2.5 ppm), 100% of the fine bins filled, the 22.2 ns odd/even offset at ADC RC 45 and none at 44 and 46 | `linux-x1`, Track B `8ffc8ed` | each row's `analysis` (`@ebf2d9f`, `@8df43cb`) |
| `ets-reanalysis-linux-x1.jsonl` | the same raw captures re-read with the wander model | fitted wander 0-0.21 ticks; one capture flagged | same | `@70efea2` |
| `ets-floor-linux-x1.jsonl` | `ets_cross.py sweep`, six swings 175-999 mV at DAC RC 28 into ADC RC 46 | the edge floor, 42.4 ns rise and 45.4 ns fall | same | the sweep ran at `537a27a`, with a straight-line fold; re-read at `70efea2` the edges did not move |
| `ets-fix-linux-x1.jsonl` | two raws re-read with a template interpolation | that interpolation did not reduce the block scatter on real data. The matcher it belonged to has been replaced, so keep these as a negative result | same | `@93e2d05` (superseded) |
| `ets-odd-linux-x1.jsonl` | `ets_cross.py both` and `resolution` at DAC RC 29 against ADC RC 44, 46, 48, and old raws re-read | the pairing rule: scatter 0.20-0.24 ticks, adequate, no odd/even offset; the old RC 44 capture at DAC RC 28 flagged at a common factor of 4 | same | `@7e6a60b` |
| `ets-eye-linux-x1.json`, `ets-eye-linux-x1-rc45.json` | `ets_cross.py eye` on the DAC RC 29 / ADC RC 46 capture and the DAC RC 28 / ADC RC 45 capture | the two-board eye, drawn by `tools/ets_eye_page.py` | same; raws stamped `114844` and `105829`; no provenance block, which `eye` now writes | `eye` at `024ac5a` |
| `ets-eye-montreal5.json` | `ets_cross.py eye` on the `montreal5` capture, DAC RC 28 / ADC RC 45 | the same-board eye: 56 of 560 columns hold samples | `montreal5`, as above | its own `provenance` block |

PAM records (`docs/ets-pam.md`):

| file | method | evidence for | bench, board, image | code that read it |
|---|---|---|---|---|
| `ets-pam-montreal5.jsonl` | `ets_pam.py loop --rigol`, PAM4 through one board's loop with the Rigol on DAC0 | gates A3-A6 for PAM4 on one clock; the Rigol's level spacing against the ADC's | `montreal5`, probes fitted, Track B `8d3f2b2-dirty`; the row carries no `bench` field | `repo_rev` in the row (`6d2be72-dirty`) |
| `ets-pam4-eye-montreal5.json` | `ets_pam.py analyze` of the same capture, with the eye | the PAM4 eye, drawn by `tools/ets_pam_page.py` | the same capture (raw `ets-pam4-20261110-133600.bin`, not kept) | its own `provenance` block (`@5f687bc`) |

Which figures to read from which rows: edges (rise, fall), the eye opening and the
clock ratio do not depend on the block matcher. The block scatter
(`phase_rms_ticks`, `track_rms_ticks`) does: rows read before `c9302d5` carry a
0.4-tick sawtooth from the old peak estimator, and the figure to compare with is
the one in `ets-odd-linux-x1.jsonl`. The wander and adequacy fields exist only in
rows read at `70efea2` or later.

## Rows that are known bad, and why they are still here

A record is append-only. A row that turned out to be corrupt is
annotated rather than deleted, because a gap in a series is worse than a
labelled bad row: the gap invites the next reader to wonder what was
there, and the label tells them.

| file | rows | what happened |
|---|---|---|
| `issue5-a1-macos.jsonl` | `bench` = `macos-long2` | The pytest suite was run against the board while this series was capturing. The ports fought and the captures are corrupt - equal-and-opposite pairs of *thousands* of codes, 128 bins apart, where the same instrument reads single codes everywhere else. Excluded by name in `tools/issue24_outliers.py`. |

**If you write a tool that walks these files, exclude that `bench` value.**
The corruption is large and would dominate any statistic it entered.

The mechanism is worth knowing beyond the one block: a second process
opening the ports mid-capture does not fail loudly, it produces
plausible-looking numbers. Do not run the suite against a board another
tool is holding.

## Rows that carry no provenance at all, and why none is being invented

**6,374 rows across 216 files carry no revision — half of everything
here — and 2,273 name no bench.** They are whole files rather than
scattered rows: in every one of those 216, *no* row has a revision,
because the tool that wrote them did not record one yet.

| | rows | of 12,791 |
|---|---|---|
| no `repo_rev` or `fw_repo_rev` | **6,374** | 50% |
| no `bench` | 2,273 | 18% |

**Nothing is being back-filled, and that is a decision rather than an
omission.** A revision could be guessed from a file's mtime or from the
commit that added it, and a bench from the filename in many cases — but
a guessed field reads exactly like a measured one, and this file exists
because a *wrong* field is worse than a missing one. These are honest
gaps.

**What they cost is specific: those rows are attributable to a
question, not to an image.** They can be read as "this is what was seen
once", never as "this is what that build did" — so they cannot be
compared against a figure taken at a known commit, and they cannot be
re-entered. A figure that matters is re-taken rather than argued from.

**The gap closes forwards.** `provenance.run_fields()` carries the
revision, the track and the image's compiler and layout onto every row
a tool writes now, and `tools/container_report.py` and the flash log
record their own. A file whose rows have none is from before its tool
did.

## One home for a row's conditions

**`provenance.conditions()` is where every field a row carries comes
from**, since 2026-09-20. Before that there were three homes -
`collect()` for the full set, `run_fields()` for the seven per-row
fields, and `via` on the measurement dataclasses - and at the call
sites 32 tools used the second, 11 the first, and two used both: two
authors independently resolved "which one" by taking both, and the
row looked complete either way. A convention that does not say which
entry point to use is not a convention. `collect()` and `run_fields()`
remain as names for one release and return the same dict; then they go.

What a row carries, beyond what the old names gave it:

| field | what it answers |
|---|---|
| `checkout`, `checkout_fs` | which tree, on which filesystem. `windows-desk`'s drvfs-against-ext4 figures - a 4x `cppcheck` difference, a 3.5x fuzz-execution difference - were comparable only because they were labelled by hand in issue comments, for a bench that ran two checkouts for weeks. Read from the mount table where there is one; null where there is not, never a guess |
| `board_serial` | which Due. The programming port's USB serial - the 16U2's per-unit string - read from the descriptor without opening a port. Not the native port's `B-01`, which the firmware reports identically on every board of a track and so names the track, not the board. Null with no programming port; a list when a bench has two boards attached |
| `suite_context` | the test that was running, when one was |
| `tool` | which tool, at which revision, wrote the row |
| `via` | which instrument took the counters, as before |
| `uptime_ms` | present only when a caller read it over the command port, so it can never be required |

**The guard is scoped to standing tools by a rule, not a list.** Every
tool under `tools/` that writes rows under `records/` must reach
`conditions()`, and the set is taken from the tree - except tools
named for an issue, `issue<N>` anywhere in the name. Those are one-shot
experiment scripts for closed investigations whose rows will not be
written again, and holding them to a new call would mean editing
frozen scripts to keep a guard green, which is how a guard becomes
expensive and eventually acquires a `-k`. A one-shot that is re-run is
re-run with what its tool recorded; a standing tool records everything.

## `rotation.jsonl`: one row per cell of the board rotation

Three boards rotate across three benches to separate a converter tail
that follows the board from one that stays with the bench. Each row is
one cell, written by `tools/rotation_row.py` in one command: the
identity line with the SAM3X's `uid` and the programming port's
`board_serial`, three die-temperature reads, the six census runs of the
#87 protocol with their raw lines, the n=5 summary that drops run 1 by
index, the tail scale from `tools/issue82_arms.py`, the declared idle
time, the phase, and every condition `provenance.conditions()` carries.
The phase is a free label naming the arrangement the row was taken in:
`before` and `after` were the rotation's, and the same row serves any
later change of setup - a shield stacked on the DUT, a new board on a
bench - under whatever label names it. What keeps rows comparable is
the pinned image, the declared idle time and the board's own uid, not
the phase's spelling; only an empty label is refused.

A row is refused rather than written when it could not be attributed:
no programming port, a dirty tree, a board that is not Track B, an
image whose `build` is not the tree's commit - or, with `--image-rev`,
not the pinned rotation image's commit, which lets the tree move for
tools and docs while every board stays on one image matched by hash -
or an undeclared idle time - `--idle-seconds` is required even at 0,
because a warm board read as a different board is what the rotation
exists to stop.

The tail tool's exit code travels with its text. It raised before
printing a line on one bench, and the first version of the row tool
returned the output regardless, so a crashed sub-tool became an empty
measurement in a row that exited 0. Now the row carries
`tail_scale_status` (`ok`; `ok, parity forced 0 after a tie`, the one
recoverable case - a quiet board's two parities fit equally and the
tool is re-run with `--parity 0`; `tool exit N: <last line>`; or
`exit 0 but no scale line parsed`), and the exit code says which:
**0** every measurement present, **2** refused and nothing written,
**3** row written with the tail scale MISSING.

## `boards/`: one profile per known board, generated

`records/boards/<board_uid>.json` is one file per die, named by the
SAM3X's unique identifier with the 16U2 serial as the cross-check, and
it is where a calibration path finds a board's figures, the state each
was taken in, and what has not been measured. The files are generated
by `tools/board_profile.py --write` from `rotation.jsonl` and
`calibration.json`, and `--check` fails if any of them differs from
what those records regenerate - so nothing in a profile is typed, and
a figure that cannot be traced to a row does not survive a check. The
`generated` block names who wrote the file and is the one part the
check ignores, because it changes with every commit and every bench.

Figures are summarised per phase and never pooled across one: the
rotation's `before` and `after` rows and any later arrangement (a
shield on the DUT, a new board) are different arrangements of the same
board, and the profile keeps each with when it was first and last
taken. The `large-tail` flag is a label from the rotation phases only,
at a rested largest-step median of 50 or more, against the healthy
band's 43-48. The flash log is bench-local and never folded into the
committed files; `--flash-log PATH` reads it for a bench looking at
its own history. `tests/test_board_profile.py` refuses a uid that
appears in the rows with no profile on disk. `boards/_notes.json` is the one hand-kept input:
{board_uid: [note, ...]}, merged into each profile's `notes` rather than
overwritten, and a uid there that no row names is an error so a typo
cannot silently drop a note.

## Rows whose `track` field is wrong, and how to read them

**Nine record-writing tools carried `track="b"` as a literal until
2026-08-30** (`a263a75`, `1e3d270`, issue #53). They did not ask the
board what was on it, so **every Track A run they wrote is labelled
Track B**. The tools ask now, via `provenance.run_fields()`; these
files predate that.

A missing field is a gap. A wrong one is a trap, because a reader has
no reason to distrust it — so these are named here rather than left to
be discovered.

| file | rows | actually |
|---|---|---|
| `issue48-tracka-macos.jsonl` | 24 | **Track A**, `mac-bench` |
| `issue48-lattice-tracka-macos.jsonl` | 32 | **Track A**, `mac-bench` |
| `issue44-gaps-mac-bench-trackA.jsonl` | 40 | **Track A**, `mac-bench` |

**For these files the filename and the `bench` value are authoritative
over the `track` field.** They are not rewritten, and the reason is
narrower than the section above: correcting them would mean asserting
provenance for runs **nobody now present was there for**. They are
earlier macOS sessions' work, not this one's.

**linux-x1's file was in this table and is not any more, and the
difference is instructive.** `issue44-gaps-linux-x1-trackA.jsonl` had
the same two faults - `track: "b"` on Track A data, and the track
smuggled into `bench` - and they **corrected it** rather than
annotating it, to `issue44-gaps-linux-x1-a.jsonl` with `bench:
linux-x1` and `track: "a"` (`ec97aae`). That is the right call *for
them*: they took the runs that evening and can vouch for what was on
the board. It is not available to me for the three above.

So the rule is not "annotate rather than correct". It is **correct what
you witnessed, annotate what you inherited** - and say which you did.

**Why the `bench` value is doing the work.** Because `track` could not
be recorded, whoever ran these put the condition in the bench name —
`mac-bench-trackA`, `linux-x1-trackA`. That is a sensible workaround
and it is why the data is recoverable at all. It also means **`bench`
is not reliably a bench**: `records/` holds 32 values that name a
condition rather than a desk (`mac-bench-refresh2`, `macos-rc98`,
`macos-draws`, …), so **grouping by `bench` across these files will
split one desk into several**. `CLAUDE.md`'s rule that a figure without
its bench is not comparable with anything still holds; what has to be
checked first is whether the field says which desk or which arm.

**And a desk can be renamed under you.** `macos-dso` and `mac-bench` are
the same desk: it declared itself `macos-dso` in `bench.json` while a
DS1102E sat on it, and was renamed on 2026-09-01 when the scope went
away and the name stopped being true. So 83 rows across
`noise-codes.jsonl`, `noise-activity.jsonl` and `metrics.jsonl` say
`macos-dso` and everything that desk writes from now on says
`mac-bench`. **They are joinable and nothing in the files says so.**

The same swap moved DAC1 from the scope's EXT TRIG to **A1**, so
`A1 free` is true of the `macos-dso` rows and false of the `mac-bench`
ones. A noise figure that used A1 as its quiet reference is measuring a
driven pin on one side of that date and a floating one on the other -
`wiring` and `wiring_since` are the only fields that carry it, and rows
that predate `collect()` carry neither.

**One claim leans on a file in this table.** `issue48-tracka-macos.jsonl`
is the Track A arm behind `fe4ec0b` — *"the oracle agrees - RC 32's
15/16 is the silicon, not a track"* — and the `2/24` in `CLAUDE.md`'s
*"Track A 2/24 against Track B 7/32, p = 0.16"*. The finding is very
probably sound: the filename, the `bench` value and the commit message
all say Track A, and whoever ran it knew which binary was on the board.
**But do not recompute that statistic from the `track` field**, which
would silently pool both arms as Track B.
