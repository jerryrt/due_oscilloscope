# Agent Instructions

Working notes for AI agents on this repository. What is not in this
file is one row away.

## Which document answers what

| question | where |
|---|---|
| Invariants, and facts that are easy to get wrong | `CLAUDE.md` |
| Goals, phases, targets, non-goals | `docs/scope.md` - **read before a non-trivial change** |
| DMA datapath, timebase, buffering | `docs/architecture.md` - **read before a non-trivial change** |
| The suite: tiers, domains, what a board-free test runs against | `docs/testing.md` - **read before touching the host tools or adding a test** |
| What works, measured figures, recorded mistakes | `docs/status.md` |
| Transport ceilings, host I/O policy, the loss findings | `docs/usb.md` |
| The generator, and the issue #5 mechanism with its evidence | `docs/awg.md` |
| The wrap displacement: the defect, its cause, the fix, and what the chase teaches | `docs/issue5.md` |
| What the displacement cost the instrument | `docs/issue5-impact.md` |
| Daemon protocol and its guarantees | `docs/daemon-api.md` |
| Front-end design and the rules the UI must obey | `docs/frontend.md` |
| What the tracks share, and why | `docs/shared-source.md` |
| The build container: how to run it, the checks it carries, what it will not do, and what a bench gives up without it | `docs/build-container.md` |
| Per-host validation | `docs/windows.md`, `docs/linux.md` |
| Board, clocks, converters | `docs/hardware.md` |
| The H7-TOOL target: rules, phases, recovery | `targets/h7tool/README.md`, `targets/h7tool/docs/06-plan.md` |
| Re-measuring the converters' analog performance at 90 MHz | `docs/analog-validation-plan.md` |
| Comparable instruments, and the gap to the nearest one | `docs/related-work.md` - read before front-end hardware work |
| Equivalent-time sampling and PRBS eye captures: the model, how to run it, the DAC/ADC RC pairing rule, the measurements | `docs/ets.md`, `docs/ets-mode.md` |
| How many bits per second cross the DAC -> ADC wire, one board and two, the live PAM4-PAM64 link, PSK and QAM to 4096 points on a carrier, and the two-board bench wiring check | `docs/link-capacity.md`, `tools/pam_link.py`, `tools/qam_link.py`, `tools/cross_wiring_probe.py` |
| The analog front end, one document: requirements, the Due baseline, capture modes, tests, owner decisions | `docs/afe.md` |
| Building the AFE: steps, simulation gates, bench tests, the owner's side of the loop | `docs/afe-plan.md` |
| Designing a PCB with independent agents: roles, gates, tests, isolation | `docs/design-workflow.md` |
| How to write one of these | `docs/writing.md` |
| How an author and independent reviewers settle a question in up to three rounds; the owner's fixed rules are in "Review and escalation" below | `.claude/skills/review-rounds/SKILL.md` |
| Versions, tags and releases: the one project version, what it is not, and the release procedure | `CONTRIBUTING.md` (the rule), `docs/versioning.md` |
| **What is current, and what to pick up** | **standing issues, one per bench: #31 mac-bench, #32 linux-x1, #34 windows-desk, and #71 across all of them** |

`README.md` carries the full document list; this table is the routing
an agent needs.

## Review and escalation (the owner's rules)

How independent review runs is `.claude/skills/review-rounds/SKILL.md`; this section
is what the project fixes on top of it, and the skill is not forked.

- When unsure, an independent reviewer sees the question first. If author and
  reviewer cannot agree in three rounds, the owner's written rule decides, else the
  owner is asked: yes or no, with a recommendation.
- **Never settled by review, no default and no exceptions unless the owner names the
  question in writing:** requirements and scope; cost traded against safety; a change
  to a limit; anything outward-facing or hard to reverse, including a push, an order
  and a delete; layout, which the owner judges by eye.
- **Every plan, and every revision of a plan, is reviewed before it is executed.**
- The note to the owner records each round's finding and the author's response, as
  well as the verdict, the round and who decided.
- A reviewer reads evidence from the code, not from names, and a single reviewer is
  of a different model from the author where one is available.
- **A limit that fails is traced to its decision record before anyone works to
  meet it or works around it.** Find the requirement's row and the decision
  (`D`) rows that set it, and the owner's own words, and say whether the figure
  is a need, a floor or a margin and what it was set for; then ask the owner
  whether it binds this case, yes or no with a recommendation. A night was once
  nearly spent on a fix for a 7.29 MHz result against an 8 MHz figure in
  `docs/afe.md` that D3 set for the scope path (SM-3) and AW-3 only inherited.
  A reviewer does this trace for every failing limit.
- **Only a question that decides something goes to the owner** (accepted by the
  owner, 2026-12-13). Each reviewer
  marks each owner question "changes the outcome" or "confirmation only". The
  author may close a question without the owner only if every reviewer who raised
  it marked it "confirmation only", and writes "closed, because ..." with the
  exact written owner ruling it rests on (file and place) or why neither answer
  changes the outcome. Everything else is relayed: any question marked "changes
  the outcome"; any reserved kind above that no written owner ruling names; any
  limit that fails, which follows the trace rule above; and any question still
  disputed after round three with no applicable written owner rule. Keeping a
  limit unchanged is not a question; deciding whether a failed limit binds is.
  Closed lines go in the note, one each, so the owner can overrule them, and the
  questions that decide direction come first, each with a recommendation.
- **Claude-side reviews use Opus, and Fable only when the owner explicitly asks
  for it in that request (owner, 2026-12-13).** For a Claude author, a single
  reviewer must still be a different model from the author where one is
  available; where none is, the note says so.
- Choosing between designs: works-and-testable beats better-but-hard-to-test; the
  order is the project's must-pass rules, cost, ease of validation, tidiness (above
  performance only when the trade is reasonable, else a review round), then
  performance; criteria are fixed before results are compared.

## What this project is

**AFE CAD standard: KiCad 10.x on every team and bench**, with matching
symbol/footprint libraries. Do not edit or validate the active AFE design
using KiCad 9 or older. `hardware/afe-proto/README.md` documents the tool
selection and project structure; `docs/afe-plan.md` carries the development
gates. The AFE is a custom surface-mount shield PCB for the Due, all phases
in one design built over several rounds, as a new KiCad project under
`hardware/afe-proto/` (the owner's decision: equivalent-time capture does not
work on a proto board). The Due V03 reference supplies its mating geometry.
Finish each stage in SPICE before it is laid out; the PCB and
simulation assets are still to be created.

**Due CAD reference for the owner's DUE R3 board: V03**, under
`hardware/reference/arduino-due/v03/`. The owner reported six-pin IC2,
a separate inductor and AMS1117; the power layout supports V03, with a
regulator substitution. The [reference index](hardware/reference/arduino-due/README.md)
and [owner record](hardware/reference/arduino-due/hardware-observations.json)
record the limits; full physical continuity is not established.
V02g is archived separately under `hardware/reference/arduino-due/v02g/`.
Do not apply this identification to every bench's Due or old measurements.

A 12-bit oscilloscope and signal generator on the Arduino Due
(SAM3X8E, Cortex-M3). The board acquires and generates; the host does
all DSP and visualisation.

**MCK is 90 MHz by default, not the Due's usual 84** - out of
specification, and see "Facts that are easy to get wrong". Every RC in
this project divides 45 MHz (39 MHz on a 78 MHz image, selectable at
build time). The header used to say 84 and was quoted from here into
two other documents, so correct this line rather than working around it.

Status: **full loop working, with a front end on it, and a
re-validation debt.** Both tracks stream the ADC's complete in-spec
output gaplessly, and both run host-fed DAC playback with simultaneous
capture (HOST -> DAC0 -> A0 -> HOST) at zero underruns and tone
amplitude at the theoretical maximum. Both move bulk data by UOTGHS
endpoint DMA and reach the full-rate pair; Track A keeps the Arduino
core for enumeration only.

**But "zero underruns" is not the guarantee it reads as.** Until
2026-08-23 the host's USB stack was silently discarding 0.45-0.85% of
what `write()` counted on the playback path, and an underrun counter
stays at zero through exactly that. The feed is fixed - a 512-byte
write from a 512-aligned start, `Feeder.WRITE_SIZE`, which is lossless
because it cannot straddle a 1 KiB boundary - but most figures above
200 ksps predate the fix and have not been re-read against byte
conservation. See objective 0h on the cross-bench handoff page (#71)
before quoting any of them.

The host side is a daemon that owns the ports (`host/daemon/`) and a Qt
window that draws from it (`gui/`), and both have test suites that need
no board. See `docs/status.md` for numbers, `docs/frontend.md` and
`docs/daemon-api.md` for the host architecture, and #71 for the
current objectives.

## Ask what the buffer was doing before blaming the transport

Objective 0i - playback underruns at the top of the AWG ladder - was
open across many sessions. It was attributed in turn to feed policy,
write size, scheduling, real-time thread priority, host driver
buffering, and the difference between three operating systems. Two hosts
were characterised in detail. A closed-loop rate feed was designed to
fix it.

The cause was `PLAY_PRIME_BUFS = 4`: the DAC's timer started once four
of thirty-two ring slots held data. At the top rate that is 1.4 ms of
runway. Raising it to 24 takes the underruns to **zero at every rate on
the ladder**, byte conservation untouched, and the ring stops living at
the ENDTX guard - occmin goes from 2 to about 21.

**One constant. The diagnosis that found it took ten minutes.**

Run the same rate for 1 s, 3 s and 9 s. At RC 28 all three produced
21-24 underruns. Nine times the duration, the same count - so it was
never a leak, it was a burst at the start, and only the state of the
ring at t=0 could explain it. Everything downstream of that question was
answered by one grep.

**The lesson, and it generalises past this bug.** A rate-dependent defect
that does not scale with duration is a startup condition. Ask how full
the buffer is when the consumer starts *before* characterising the
producer, the transport, or the operating system - those are expensive
to measure and this is one constant to read. The sessions spent on host
driver behaviour were not wasted (they settled objectives 0c and 0a/0b,
which were real and are macOS's) but they were spent on the wrong
suspect for this.

The cheap question first: **is the count proportional to how long you
ran?**

## Targets are not tracks

`targets/h7tool` is a different chip, board and wire format (frame
version 4, `lib/wire/frame16.h`), so it is a **target**, not a fourth
track under invariant 3. It follows invariants 1, 2, 5, 6, 7 and 8; the
Due tracks keep `FRAME_VERSION` 3 and `lib/due_shared` untouched. The
Due-specific facts in this file (12-bit samples, UOTGHS, `docs/hardware.md`)
do not describe it. Its own flashing rules - nothing below 0x08020000,
no option bytes, the boot loader never touched - are in its README and
override convenience.

## Invariants

Violating any of these is a design regression, not a style preference.

1. **The CPU never touches sample data.** PDC writes the buffer, USB DMA
   reads the same buffer. No memcpy, no per-sample loops, no payload
   checksums. If a change makes the CPU read the sample stream, it is
   wrong.
2. **No on-target DSP.** The Cortex-M3 has no FPU. FFT and filtering
   belong on the host.
3. **The tracks share no *hardware* source, and are peers in
   everything else.** Track A is a reference oracle, Track B is the
   project, and Track C is the FreeRTOS variant. All three are built by
   CMake with the image's arm-gcc; `arduino-cli` is deleted and is
   invoked by nothing. Register programming stays
   independent - `usbdma`/`usb_cdc`, `acq`/`adc`/`dac`/`gen`/`play`
   internals, clock, fault - because two independent programmings of the
   same silicon is what makes a behavioural divergence point at one of
   them, and that is the whole value of the oracle.

   **The wire contract is shared source, and this rule used to say
   otherwise.** It read "share no source", full stop, and that
   over-reached: the argument above is about registers and does not
   transfer to a frame layout or a CRC. Two hand-copies written from the
   same `docs/control-protocol.md` by the same author are not
   independent - they are two homes for one misreading, plus drift.

   It is rescoped on evidence, not taste. The tracks were already
   sharing protocol source by hand-copying it, and it had already gone
   wrong twice: Track A's `frame.h` was missing `frame_crc32_update`,
   the one form the control protocol needs; and `FW_VERSION_STR` said
   0.1.0 while `FW_VERSION_MAJOR/MINOR/PATCH` said 0.2.0 - identically
   on both tracks, reaching different consumers, so one board answered
   "which firmware are you" two ways. Copying kept them in perfect
   agreement at the wrong value.

   What is shared lives in `lib/due_shared/src` and both builds compile
   it: the frame and playback-status layouts, the CRC, the control
   protocol's wire format and its whole parser, the console surface,
   and the stream framer (`stream_core.c` behind `stream_port.h`, whose
   seam a test holds equal to extraction - issue #14). `FW_TRACK` is the only
   thing left with a copy per track. **The oracle for the wire is the
   host, not the other track** - `host/control.py` and the suite parse
   it with no idea which track emitted it, which is the independence
   that actually catches a protocol bug. Full reasoning and the phases
   in `docs/shared-source.md`.

   **Per-track capabilities.** Sharing the parser is what showed that
   two opcodes - STREAM_STATS and BENCH - carry Track B's own USB stack
   counters and are not universal protocol. A track that does not
   implement an opcode answers `CTL_ERR_OPCODE`, **never a body of
   zeroes**: zero is a measurement, and a host cannot otherwise tell it
   from "not counted here".

   **The same rule governs the console surface, and it was learned there
   the hard way.** Track C bound no handler for `z`, so
   `measure.Board.reset()` sent it, got nothing, timed out waiting for a
   banner and **returned** - and every caller believed the board had been
   reset. It cost `linux-x1` a six-reset experiment that produced six
   identical no-ops before anyone looked at the command table. **A no-op
   that returns cleanly is worse than an unimplemented command**, for
   exactly the reason a body of zeroes is worse than `CTL_ERR_OPCODE`.

   A worse variant is a letter that means two different things. Track B's
   `T` starts the DMA sink; Track C's ran a `millis()`/`micros()`
   self-test. Both answered, neither errored, and **no host could
   discover the difference** - only the behaviour differed. Two tracks
   answering one letter two ways is the console's version of the frame
   layout having two homes.

   **`main()` is the one file per track that is not shared**, and both
   board init and the command table live in it, so nothing fails when an
   addition does not propagate. Four divergences were found in one
   afternoon on 2026-08-31: a missing watchdog disable, a missing
   `clockref_init()`/`clockref_poll()` (added to Tracks A and B two hours
   after Track C's `main()` existed, by someone who did not check for a
   third track), the `T` collision, and `z`/`Z` unbound. **When you add
   to one track's `main()`, grep the others** - the comment in Track C's
   promising its init sequence matches Track B's is not a mechanism.

   But they must be comparable in **design, feature set and
   performance**. Both are bare-metal on the same silicon; Arduino is an
   abstraction layer, not a different architecture, and nothing it
   provides prevents reaching the same registers. So a capability on one
   track and not the other is **debt with a date on it**, never a
   property of the track - and "the core will not let us" is a claim to
   be tested against `platform.txt` before it is believed. It has been
   wrong once already: objective 1b recorded for weeks that the Arduino
   linker could not place a buffer in SRAM bank 1, when `sram1` is
   declared in the stock `flash.ld` and `build.ldscript` is an ordinary
   build property. Tested on 2026-08-25, it took an afternoon, and
   Track A now pins its capture ring exactly as Track B does.

   From 2026-08-25 this is a gate, not an aspiration: **Track A is
   brought level before front-end work continues.**
4. **`drivers/` stays RTOS-agnostic.** Bare-metal and FreeRTOS builds
   link identical driver code and differ only in `main()`.

   Track C is a **track** under invariant 3 - a peer with the same
   feature set, not an application over Track B's programming - and
   identical driver code is what this invariant requires of it, not
   what exempts it from parity. Measured on a board on 2026-09-20: its
   console surface is identical to Track B's, 50 keys each, nothing on
   either side alone, and `h` reports "not implemented on this track:
   none". Read that off the board, never off the source - a scan of
   the table for bare letters said `d` was unbound and `S` was, and
   both were wrong, because `S` is bound as `=<ms>S` and only the
   board's own table shows a binding with its argument form.
5. **Never present discontinuous data as continuous.** Overruns are
   counted and flagged in the frame header. A silent splice becomes
   corrupted data that gets mistaken for a real signal.
6. **Never printf from an ISR.** Ring-buffer and drain outside the
   real-time path. A printf costs ~3.5 ms against a 0.95 us conversion.
7. **Constant memory and constant time, everywhere on the working path.**
   This is bare metal: every buffer is fixed and known at build time,
   and every ISR and every main-loop pass has a bounded worst case that
   does not depend on what a host chose to send. No allocation, no
   unbounded loop, no "process everything that arrived" - a peer that
   floods an endpoint must cost a bounded slice of one pass and no
   more, because the alternative is a main loop that stops draining and
   a host wedged in `close()`.

   The shape that follows from it: **an ISR notices, the main loop
   acts.** An interrupt or DMA completion sets a flag and returns;
   parsing, checksums and replies happen in the loop where they can be
   bounded and preempted. Building one control response is a CRC32 over
   464 bytes and has no business above a 0.95 us conversion cadence.

   Only debug-only features may break this rule, and they must be
   unreachable on the deployed path. `Q`, `l`, the sweeps and the
   printf diagnostics are all in that class.
8. **printf is a debug method, not an instrument.** It is too expensive
   to use for profiling or for status polling while the board is
   working, and not by a small margin: measured with the load monitor,
   one console status command blocks the main loop for 13-20 ms (`B`
   13.14, `?` 21.48, `O` 15.40), `u` for 113 ms and the banner for
   89 ms. For every one of those milliseconds the loop drains no bulk
   OUT, which is the NAKing pipe that hangs macOS in `close()` - see
   objective 0c, where console polling during playback turned out to be
   a participant in the wedge rather than a witness to it. Twenty
   `GET_LOAD` queries over the control channel cost 0.29 ms *in total*.
   **New instrumentation goes in the metric system** (`lib/due_shared/src/load.c`,
   `GET_LOAD`), never in a printf, and anything read while the sample
   path is running goes over the control channel.

   The `?` figure was 20.18 ms until the ADC_MR readback landed on it on
   2026-08-26. The raw register costs 1.3 ms of UART; decoding its two
   fields on the device cost 3.8, which is why the host decodes and the
   device prints the word. **The cost of a console command is the bytes
   it puts on the wire, not the number of `printf` calls** - which is
   not what "share an existing printf to keep it free" predicts, and
   that guess was wrong when it was measured. Re-measured with `l`,
   which reproduces the `B` and `O` figures above to 0.2%.

## Facts that are easy to get wrong

Check here before reasoning from general Arduino knowledge.

- **One ADC, not twelve.** A single converter behind a 16:1 multiplexer.
  Channels sample round-robin, so channel count *divides* the aggregate:
  ~907 ksps at MCK 78 (RC 86), 1,046,510 at the 90 MHz default (RC 86 too, because every ceiling is a count of clocks). Twelve channels means ~75 ksps each, not
  12 Msps. One channel alone reaches only 886,363 sps (RC 44), *less*
  than the two-channel aggregate - a multi-channel trigger converts back
  to back and amortises overhead a lone conversion pays in full. The
  per-channel-count floors are measured, never scaled.
- **Aggregate data rate is ~1.81 MB/s regardless of channel count.**
  More channels cost per-channel rate, not USB bandwidth.
- **That figure is capture alone, and playback is not free on top of
  it.** Measured on `windows-desk` 2026-08-30 with the ADC trigger held
  at 402,061 Hz on two channels - 1.61 MB/s inbound, unchanged in every
  row - and only the outbound DAC feed varied:

  | DAC feed | total | device overruns |
  |---|---|---|
  | none | 1.61 MB/s | 3 at start, **no growth** |
  | 50 ksps | 1.71 MB/s | ~1 per second |
  | 100 ksps | 1.81 MB/s | ~5-6 per second |
  | 200 ksps | 2.01 MB/s | ~17 per second |

  The converter was doing identical work throughout, and the daemon's
  own read-gap maximum was 16,000 us in every row, so the host reader
  was not more starved either. **Loss appears at 1.71 MB/s combined,
  below the 1.81 the capture-only figure would let you predict**, and
  climbs steeply after. So do not size a duplex design by subtracting
  the playback rate from 1.81: full duplex costs more than the sum of
  its directions, by an amount that has not been characterised beyond
  these four points. `records/issue41-windows-duplex.jsonl`.

  Not reachable from the front end, which pins loop mode at 200 kHz
  where both arms are clean. It is reachable from the daemon API.
- **Not simultaneous sampling.** Consecutive conversions are ~0.95 us
  apart; channel skew is real and must be corrected host-side.
- **The DAC is not rail-to-rail.** Output spans roughly 0.55–2.75 V.
  Writing zero does not give ground.
- **A trace that shakes horizontally on the bench scope is the trigger,
  not the board.** About 20 mV RMS sits on DAC0 - 15 mV of it with the
  DAC not driven at all - and a scope turns that into time jitter by
  dividing it by the waveform's slew rate at the trigger level. So
  square does not shake (full-scale step), sine shakes a little
  (~45 mV/us), and the ramp shakes 30-60x worse than sine because its
  staircase rises **4.5 mV per sample**. Measured across a 12x span of
  jitter, `sd x slew` is constant at ~20 mV. Do not chase this in the
  feed, the ring or the transport - underruns were 0 on every shaky
  row, and the internal generator with no USB in the path shakes
  identically. `docs/awg.md`.
- **The GUI shakes for an unrelated reason and the two must not be
  confused.** `gui/app.py` draws the most recent N samples every 33 ms
  with **no trigger at all**, so a trace holds still only when
  `rate/tone` divides the frame's samples-per-channel. That is a missing
  front-end feature, not a signal defect.
- **The DAC tops out around 750 kHz of toggling, and whether it is
  still a square depends on the bias.** Measured with `=3J` (solo: every
  table entry tagged DAC0, no sync, double rate) on TIOA1: ask for
  1,000,000 Hz and 749,000 arrives; ask for 1,500,000 and 746,000
  arrives. At the default `DACC_ACR` (0x10A) a full-amplitude square has
  a 277-300 ns edge and keeps a flat top of 0.71 of the half period at
  402 kHz and 0.53 at 750 kHz; with the bias at 0 the rise is 838 ns and
  402 kHz is a triangle. The old "recognisable only to ~100-200 kHz" came
  from a 78 MHz scope, probably at bias 0 *(check)*. The edge is slew
  limited (about 6 V/us), so a smaller step keeps its flat top higher.
  "Amplitude fell to 68%" and "the square became a triangle" are
  different findings; quote the one that matches what the output is
  for. `docs/awg.md`.
- **Playback does not deliver every rate it accepts, and the affected
  band is wide.** Between roughly **750,000 and 1,300,000 sps** the DACC
  converts *below* the rate it was programmed for. The profile is graded:
  a 0.79% shoulder at RC 30/31 and 49, rising to a **2.35% peak at RC
  39**, with two rates - RC 32 and 48 - usually clean but intermittently
  dropping much further, to exactly 15/16 and to 31/32. Of the rates
  tested only **RC 56 delivers in full on every run**: RC 28 reads clean
  on about three runs in four and drops 2/256 on the rest, 21 of 80 on
  `linux-x1` across two images. Measured device-side from
  `consumed / run_us` with no host clock in it, on **two tracks** (Track
  A 2/24 against Track B 7/32, p = 0.16, so it is the silicon and not
  one track's register programming) and **three hosts**.

  **The data path is not involved.** The same deficit appears with the
  device's own table and no USB at all - preset M, DAC on TIOA1, read as
  the generator's output frequency: 0.97640 against playback's 0.97653
  at 1,000,000 sps, 0.98440 against 0.98428 at 886,363, and 1.00000 at
  two clean rates. So bulk OUT, the endpoint DMA, the ring,
  `PLAY_PRIME_BUFS` and the PDC hand-off are all excluded, and no
  host-side change can move the band.

  **The deficits are quantised.** Taking the clean rates as the
  instrument's zero, every rate loses an integer number of conversions
  out of every **256** - n = 0,1,2,3,4,5,6,8 across the ladder, worst
  residual 0.013 of a unit, and the two deep intermittent modes land on
  the same lattice (RC 32 = 16/256, RC 48 = 8/256). Confirmed blind: the
  prediction was posted on issue #48 before RC 37/38/40/41 had been
  read, and all four landed on integers. So the profile is a **staircase
  in steps of 0.39%**, not a smooth band - and it is not monotone, since
  RC 40 (n=8) sits between RC 39 and RC 41 (both n=6). Do not fit a
  curve to it.

  **Half the ladder offers a run two values of n, and the gap between
  them is exactly `gcd(1024, RC) / 2`** - 13 of 13 rates, nothing
  fitted. It also says which rates can be bimodal at all: an odd RC has
  gcd 1 and a gap of half a lattice unit, which cannot land on a lattice
  of 256ths, and all 14 odd rates offer exactly one n. **A rate does not
  have a deficit, a run does** - read a mode set as "which n are
  available", never as the rate's figure, and take a zero only from
  RC 56, the one rate with no second mode in 80 runs. `docs/awg.md`.

  **The wrap displacement was this register too, and the stream now
  runs with it off.** A refresh conversion every 512 DACC clocks
  collided with the triggered conversion; aliased against the RC-195
  trigger that is a comb every 21st table entry, and at any other
  rate the comb period follows RC. `GEN_REFRESH_STREAM` holds the
  refresh at 0 from stream start to stop on both tracks, `docs/issue5.md`.
  Restoring `REFRESH(1)` in a start path brings the comb back.

  It is `DACC_MR_REFRESH`, and it is **three call sites, not one** -
  `drivers/play.c`, `drivers/gen.c` and `drivers/dac.c` each set it.
  Setting it to 2 or 3 clears every affected rate and restoring 1 brings
  them all back: p = 3.3e-11 across the playback ladder, and 12 of 12
  runs clean on the generator read as an output frequency instead.
  The ripple that refresh defends against is **0.22 codes = 0.18 mV**,
  and during playback the sample stream rewrites the DAC 18-37x more
  often than refresh does, so while streaming refresh protects nothing.
  **And the band is gone with the refresh held off during a stream.**
  Everything above describes `REFRESH(1)`. On the fix image the whole
  ladder delivers in full: an A/B/A on `GEN_REFRESH_STREAM` alone on
  `mac-bench` took RC 39 and RC 44 from 4 of 4 runs slow to 0 of 8, and
  `linux-x1` reads the same ladder clean. So a nominal playback rate is
  what the converter delivers again, and `tests/test_integrity.py` holds
  RC 39 and 44 byte-exact rather than excusing them. A deficit in that
  band now is a regression, most likely the refresh running during a
  stream. `REFRESH(2)` removes it outright rather than halving it because values
  2-4 skip the refresh while the shared core has converted recently - a
  per-channel write interval under `512 x value` DACC clocks, bracketed
  at 2 and 4, with 3 and 4 already marginal just below it - and a
  stream writes every 56-390. It is the core and not each channel: in
  SOLO a channel that is never written is not refreshed at value 2
  either. Value 1 skips at no rate a stream reaches, down to 56 clocks,
  **and why is still not explained**; the idle DAC still runs
  `REFRESH(1)`.
  `docs/awg.md`.

- **The generator's 113 kHz ceiling is the ADC's, not the DAC's.** Every
  ordinary path triggers the DACC from TIOA0 so generation and capture
  stay phase-coherent, and TIOA0 is capped by `ACQ_MIN_RC` = 86 at
  453,488 Hz; TAG halves it again. `=<dac>M` selects TIOA1 instead and
  reaches **~357 kHz of square, measured** - and past the DACC's
  1,392,857 updates/s the frequency **pins at 375 kHz** while Vpp stays
  at 97-100%, which is the converter saturating rather than the
  amplitude failing. Four ceilings, all different, in `docs/awg.md`; do
  not size a design against the wrong one.
- **DAC1 is the bench trigger now, and DAC0 is the signal.** `=<n>J`
  puts a full-scale square on whichever DAC pin is not carrying the
  waveform, phase-locked by construction - one PDC stream, one trigger,
  so it lags the waveform by exactly one trigger period and by nothing
  else. Measured against triggering on the signal: sine **222x** less
  jitter, ramp 2.2x. It is also a *better* demux check than the old DC
  level, because a flat line is what an unwritten channel looks like and
  a square is not. **DSO tools measure CH1 = DAC0 only**; DAC1 is not on
  an analog channel any more, so the ADC (A1) is the instrument that can
  still see it.
- **A bare ADC pin is not quiet, so "is it quiet?" cannot tell bare from
  wired.** A2 is jumpered to nothing on all three benches and it follows
  **A0's** waveform - sine or square - at about **56%** of A0's
  amplitude, falling to 40-55 codes only when A0 itself holds DC. That
  is the sample-and-hold keeping the charge of the conversion before it,
  and it means a bare pin reading 1,550 codes looks exactly like a wired
  one to any check built on amplitude alone. The discriminating test is
  the opposite: **a bare pin never reaches full scale in an arm where
  both DACs are at full scale**, because a wire from either would put it
  there. Measured on three boards.

  **And the obvious wiring check cannot fail.** Swapping `=0N`/`=1N` and
  comparing peak-to-peak on A0 and A1 reports CONFIRMED on bands that
  never moved, because `gen_sync` defaults to `GEN_SYNC_CYCLE` and preset
  M therefore puts a full-scale **square** on whichever DAC is not
  carrying the sine - so both pins swing full scale in both layouts.
  `tools/wiring_probe.py` is the version with arms that can fail: sync
  off, where the idle pin must read small and the sine must follow the
  layout, plus a sync-on positive control proving the instrument sees a
  driven pin at all.

  **And a probe on a measured pin is a large analog perturbation, which
  is worth remembering when a bench disagrees with the others for no
  reason in the code.** Probes go on for an investigation and come off
  again, so nothing declares them - but two of them on A0 and A1 moved
  **every** issue #5 severity figure `mac-bench` produced, by +102 and
  +107 codes at FWS 4 and 5 against another bench, falling to +12 and
  +27 once they were off. Every wiring check passed throughout,
  correctly, because the jumpers never changed. For scale,
  jumper-to-jumper coupling on this board is 0.5-2.3 mV RMS and 50x
  smaller than the effect above.

  **The wait states differ in how well that is measured, and the FWS 6
  half of this bullet was withdrawn on 2026-09-13.** It used to add
  that the probes *masked* a difference at FWS 6 - 405 with them on
  against 343 without - and conclude that an undeclared load flatters an
  agreement as readily as it manufactures one. A third probe-free
  session, the pinned campaign arm, read **398.1** against the probed
  405, so the 343 was one session and not the probe-free level.

  The reason is that FWS 6 has **two run-level modes**, and both which
  mode a session sits in and where the modes sit move between sessions
  on one board with one image and one wiring: 341.7, 343.6 and 398.1
  across three probe-free arms. So at FWS 6 the session-to-session
  swing is an order larger than the probe effect and a two-session
  comparison cannot see past it. At FWS 4 and 5 it can, and there the
  effect is large and reproduces on all three probe-free arms - 144.7
  probed against 46.6-65.7 - which is why those halves stand.

  **What survives is the rule, not the symmetry.** Declare the probes:
  the reason is that the perturbation is real and large, measured at
  FWS 4 and 5. What does not survive is the claim to know its sign at
  a wait state where an undeclared *session* moves the figure further
  than the probes do. `docs/issue5-campaign.md`,
  `records/issue5-campaign-mac-bench.jsonl`.
- **Two EXT-trigger traps on the DS1102E, and both are silent.** The
  level clamps at **±1.2 V** - it accepts `1.67` and holds `1.20`, with
  the readback agreeing - so a DC-coupled x1 sync never triggers at all.
  And the probe ratio moves the usable window, which is only ~100 mV
  wide: with x10 fitted it is 0.1-0.2 V DC or 0.0-0.1 V AC, and a sweep
  at 0.0/0.3/0.6/1.0/1.2 steps over it and concludes EXT is broken.
  **Discover the level, never assume it** -
  `scope.Oscilloscope.ext_trigger_autoset()`. `None` means no signal is
  arriving, which is a cable fault.
- **A third silent DS1102E trap: the vertical offset clamps at ±2 V**
  once the gain is 250 mV/div or finer. Ask for -2.814 V at 5 mV/div and
  the instrument holds -2.000, 163 divisions out, and hands back a
  record that is entirely rail while every command succeeds. It cost a
  118 µs "settling tail" that was reproducible to the sample across
  three runs, because a rail is reproducible and the trigger sits at a
  fixed position in the record. `scope.Oscilloscope._apply()` returns what the
  instrument actually holds - "quantised, or clamped" is in its own
  docstring - so **check the readback against the request**, and read
  min/max off a long record with suspicion: one stray sample above a
  rail defeated the filter written to catch exactly this.

- **A test that did not run is not a test that passed, and a live
  control will certify it.** Score a run by grepping for the PASS, never
  for the absence of the failure: `1 skipped` does not match `1 failed`
  and lands in whichever bucket the harness defaults to.

  It voided a ten-step bisect here on 2026-09-01. Before `24488b4` the
  POSIX branch of `find_all_ports()` globbed `/dev/cu.usbmodem*`, a
  macOS path, so on Linux every commit before it skipped with "no
  board" - and each skip scored as a clean run. The search landed
  confidently on `24488b4`, which is simply the first commit at which
  the test can run on this platform.

  **The interleaved control did not catch it and could not have.** It
  ran at a known-bad commit *after* the boundary, so it fired 5-7 of 8
  on every step and certified that the defect was reproducible while the
  arm under test was not executing at all. The safeguard was working
  perfectly and vouching for nothing. A defect that fades impersonates
  the answer; **a test that skips is worse, because the control endorses
  it.**

  `--require-board` (`fcc2227`) now refuses the substitution at the
  harness level. The habit still belongs here, because the next version
  of this is a test that errors, or one deselected by a `-k` that
  stopped matching, and no flag covers those.

- **Discard the first run of any repeated measurement.** The first
  run after a board or daemon start is an outlier, and it has now been
  seen six times on `windows-desk` across four different quantities:
  playback `occ_min` 17 against 21 and `consumed` 2512 against ~2100;
  37-47 underruns in the first run of two rate sweeps where every later
  run had 0; a deficit ratio off the 1/256 lattice at 4.703 against a
  worst residual of 0.022 everywhere else, carrying 45 underruns; and an
  `n=7` at a rate whose only other modes are 4 and 6.

  **One mechanism is visible, and it is not the only one.** The first
  run often carries underruns that later runs do not, and an underrun
  perturbs `consumed / run_us` directly - so any figure derived from
  the playback counters is wrong on run 1 in a way it is not wrong
  afterwards.

  **But an underrun filter is not sufficient, and this is the part that
  cost a claim.** `mac-bench` found a first run at RC 48 sitting on a
  mode no later run at that rate took, with `underruns = 0` - so it
  passed every filter written to catch a disturbed first cycle,
  including the one this note originally implied, and survived into
  four separate analyses before the index caught it. **Drop run 1 by
  index, not by a filter on what you think run 1 does wrong.**

  It cost them one claim - RC 48's second mode, withdrawn on their data
  once first runs were excluded - and it did not cost windows-desk the
  same claim, because that mode appears there in runs 3, 4 and 8 as
  well. So the exclusion removes a bench's artifact without removing
  the effect, which is the behaviour a rule like this has to have to be
  safe to apply.

  It has already cost one wrong conclusion here: an `occ_min`
  asymmetry between a "good" and a "bad" run was published as a lead on
  issue #44 and retracted, because the good sample was cycle 1 and the
  bad one was cycle 4. The difference was first-versus-later, not
  good-versus-bad. **Two samples that differ are not two populations
  until the first cycle is out of both.**

  Take one more repetition than the table needs and throw the first
  away.

- **Fold to phase before calling anything jitter.** "The crossing
  nearest screen centre" flips between adjacent cycles whenever the
  trigger's phase differs from the crossing's, and reports ~100% of a
  period on a trace that is perfectly still. Circular statistics on the
  folded phase; measured, and it was wrong once here.
- **There are two generators and only one of them is arbitrary.** The
  host streams samples over USB (`build_selected`, `run_play`); the
  device also plays its own 256-point table with no USB in the path
  (`drivers/gen.c`, `sketches/bringup/gen.cpp`, `=<shape>,<pts>W`).
  Resolution is the internal generator's *frequency* knob -
  `f = trigger_hz / (2 * points)` - and points must be a power of two
  from 2 to 256 or a cycle straddles the PDC wrap. Changing it also
  changes the period the issue-#5 fold instruments must use; see
  `measure.gen_fold_len()`. `docs/awg.md`.
- **The native port already runs at High Speed.** Verified: `Device
  Speed` = 2, `bcdUSB` = 0x0200. There is nothing to enable. Throughput
  limits live in the CDC-ACM stack, not the PHY.
- **For an equivalent-time PRBS capture the RC pair is a rule, not a
  preference.** From a source with its own clock (a second Due), use an **odd DAC
  RC with an even ADC RC**: an even ADC RC leaves nothing for the ADC start
  snap to correct (odd and even samples differ by one 22.2 ns tick otherwise),
  and an odd DAC RC makes the 127-symbol period odd, so every even ADC RC is
  coprime with it. An ADC RC sharing a factor of 4 with the period (RC 44 and 48
  at DAC RC 28) lands on every fourth source tick and the block tracker
  degrades. On one clock the ADC RC must be coprime with the period instead.
  `host/etsplan.py` enforces it and `tools/ets_cross.py plan` prints the pair;
  `docs/ets-mode.md` has the reasons and the evidence.
- **Nothing is 5 V tolerant.** No clamps, no series resistors, no
  protection of any kind.
- **Three version numbers and a build identity, and none substitutes
  for another.** `FRAME_VERSION` (`frame.h`) is the sample-stream wire
  format, `CTL_VERSION` (`ctl_wire.h`) the control-channel wire format, and
  `FW_VERSION_*` (`lib/due_shared/src/fw_version.h`, one shared copy
  every track compiles) says which release is on the board when both
  contracts are unchanged. **Which *build* of that release is
  `FW_GIT_REV`, not any of the three** - the commit, plus the
  working-tree delta hash when the tree was dirty, written by
  `cmake/fw_git_rev.cmake` before every firmware build of every track
  and reported in `build=`. A host *refuses a pairing* on the two wire
  formats and *reports* the other two. Bumping `CTL_VERSION` is a hard
  break by design: the device rejects a frame whose version is not its
  own, so a mismatched host fails on the first exchange rather than
  misparsing every one after it.
- **Ask a board what it is with `v`, not with the banner.** Both tracks
  emit one identity line in one fixed format - `# id: track=B fw=0.2.0
  ctlver=4 framever=3 mck=... build=...` - and `measure.parse_identity`
  reads it. `build=` is matched opaquely to the end of the line, and
  `host/provenance.py` is the only place that decides what a given
  value can answer. `ctlver=0` means "this track has no control
  channel", and **no track reports it any more**: Track A gained one on
  2026-08-27 and reports `ctlver=4`, the same as Track B, because both
  run the same parser out of `lib/due_shared`. What still differs is
  which *opcodes* a track implements - an unimplemented one answers
  `CTL_ERR_OPCODE` rather than a body of zeroes. See
  `docs/shared-source.md`. The banner says the track only in prose and costs
  89 ms of blocked main loop; matching `"Track A"` in a paragraph is the
  old fallback and is kept only for images built before `v` existed. On
  a deployed board - native port only - the answer comes from the
  control channel's `IDENTITY`, which carries the same fields.
- **The stock Due `ram` region includes SRAM bank 1.** `flash.ld`
  declares `ram` as 0x20070000 length 0x18000 - all 96 KB - *and*
  `sram1` as 0x20080000 length 0x8000, the same 32 KB a second time. So
  `.bss` grows straight into any buffer pinned to bank 1, with no
  diagnostic, and the stack top is inside bank 1 as well. Anything
  placing a DMA buffer there under the Arduino core must shrink `ram` to
  bank 0 first; `linker/arduino_due_x_sram1.ld` does, and moves the
  stack to the top of bank 0 with it. Bank-0 space is then 64 KB for
  everything, which the sketch fits in with ~9 KB left for stack and
  heap.
- **Cortex-M3 has no data cache**, so DMA buffers need no cache
  maintenance. Advice written for Cortex-M7 parts does not apply.
- **Any write to `UOTGHS_DEVEPTCFG` re-allocates that endpoint's DPRAM.**
  There is no such thing as a harmless one: the `ALLOC` bit is in the
  same register, so changing AUTOSW rewrites it, and datasheet 40.5.1.6
  says the x+1 window then slides up and loses its data while x+2 and
  above stay where they are. Note 3 permits it when the configuration is
  unchanged - but only "as far as nothing has been written or received
  into" the higher endpoints while it happens. So: never rewrite an
  endpoint's configuration while an endpoint above it is in use, and
  re-allocate the ones above afterwards. This was inert while EP3 was
  the last endpoint and became a wedge the day EP4-EP6 appeared.
- **Pin 13 is PB27** and carries no SPI conflict on the Due.
- **MCK is 90 MHz by default, not 84, and that is out of
  specification.** The ADC clock is 22.5 MHz against a 20 MHz datasheet
  limit and the core runs above its 84 MHz rating; flash at 4 wait
  states is rated for 90 MHz only at VDDCORE 1.8 V. It was 78 MHz (ADC
  19.5 MHz, in spec) until the loop-mode overruns were traced to the USB
  DMA burst length rather than the clock, and 90 MHz then ran clean:
  1 Msps on one channel for 150 s with no gaps. Every RC divides MCK/2,
  so the host reads `DUE_MCK_HZ` (default 90000000). A 78 MHz image is
  `-DFIRMWARE_MCK_HZ=78000000` at configure time and needs
  `DUE_MCK_HZ=78000000` on the host. Track A's
  `build.f_cpu=90000000L` comes from that same option in
  `cmake/track_a.cmake`, and without it `micros()` is silently wrong.

  **And 78 MHz is *nominal* - register-derived, measured for the first
  time in issue #52 and a few ppm off.** -5.13 ppm on `windows-desk`,
  -9.79 on `linux-x1`, boards agreeing to about 4 ppm; the far larger
  number in a device-versus-host ratio is mostly the *host's* USB
  controller, which differ by 17.5 ppm between those two benches. The
  measured figure is `mck_meas_hz`, in the telemetry heartbeat on all
  three tracks. **Keep using the nominal for anything that computes or
  inverts an RC** - the firmware divides by it in integer arithmetic, so
  a host that uses a different value breaks the round-trip, and the
  measured cliffs sit at a fixed RC whatever MCK is. Nothing
  user-facing consumes the measured value: that was #52's second half
  and the owner declined it, because it turns every reported frequency
  into a per-session reading and 10 ppm is 3 Hz at 300 ksps.
  `docs/hardware.md`.
- **`A0` is ADC channel 7, not 0.** The Arduino A0..A7 labels map to
  AD7..AD0, descending. A8..A11 then map to AD10..AD13 ascending. Code
  assuming `A0 == AD0` reads the wrong pin, and sequencer conversion
  order follows channel index, so it is not label order either.
- **The V03 EAGLE net names `AD0`..`AD7` on the analog header are Arduino
  labels, not ADC channels.** Net `AD0` is the pin next to VIN, which is
  `A0`, PA16, chip channel AD7. Reading the token as a channel put the
  AFE's reference ladder on the Due's A0 on both boards, and every check
  shared the table that held the error. Name a Due pin from its SAM3X
  port (`docs/hardware.md`), never from a table or a net token;
  `hardware/afe-proto/pcbtools/header_identity.py` does, and its test
  holds the owner's reading of a real board.

- **`DAC0`/`DAC1` pins have no ADC channel.** Arduino's `variant.cpp`
  lists `ADC12`/`ADC13` against them, which is misleading; the device
  header assigns those to PB19/PB20 (A10/A11). Trust the CMSIS device
  header over the Arduino variant table.
- **The Arduino CDC stack does not use DMA.** `UDD_Send()` copies into
  the endpoint FIFO a byte at a time and spins on `TXINI`, and the RX
  ISR does the same in reverse. `SerialUSB` therefore cannot carry the
  sample path without breaking invariant 1. Endpoints are already
  512-byte and 2-bank, so there is nothing to tune there either.
  Verified from core source; see `docs/hardware.md`. **Track A no longer
  routes samples through it, in either direction**:
  `sketches/bringup/usbdma.cpp` takes the two bulk endpoints away from
  the core and programs the UOTGHS DMA channels, leaving enumeration and
  control transfers with the core. The fact above is why that file
  exists, not a description of what Track A does now.
- **macOS's CDC-ACM output path discards bytes `write()` has counted**,
  silently, with every counter on both sides green. Two separate
  behaviours, and both are measured:
  - **Under pressure** it drops ~128-byte chunks. Never free-run writes
    into saturation.
  - **Regardless of pressure**, it sheds any `write()` that spans a
    multiple of **1024 bytes** in the stream written so far. That costs
    0.45-0.85% at every rate above 200 ksps. `Feeder.WRITE_SIZE` = 512
    is lossless *because of its alignment*, not its constancy: no
    512-byte write starting at a multiple of 512 can contain a multiple
    of 1024. Re-taken 2026-08-29 and current - 0.605-0.633% at 397,959
    sps, 0.763-0.915% at 600,000 - and it also costs runway, 7-12
    underruns against 0. **Windows has none of it**, 0 B on both arms at
    every rate, so this bullet is macOS's alone.

    **"A constant write size is lossless" was this line's rule until
    2026-09-07, and it is false.** A constant **1536** is constant, is
    whole USB packets, is the size the old due-sized path emitted most
    often - and loses 0.69-0.73%, straddling the boundary on every
    write. Constant 2048 and 4096 lose too. Meanwhile two 512s issued
    5.8 us apart lose nothing, so it is not cadence either. Do not
    reason from "keep the writes uniform"; reason from where the write
    *lands*. Fifteen arms, 96 analysed runs, no exception either way,
    and a boundary search over 64 B to 128 KiB leaves 1024 and its odd
    multiples alone. Objective 0j, `docs/usb.md`.

    What the 1024-byte object is has **not** been established - it is
    inferred from behaviour, with no kernel source read - and the
    magnitude is not explained either: arms that straddle equally often
    lose 0.353% to 0.522%. The boundary decides *whether*, not *how
    much*. Two rates, one host, so far: 397,959 sps reproduces 600,000's
    arms, and the deficit is a fraction of the bytes rather than a rate of
    shed events (`docs/usb.md`).

  The safe feed is therefore: writes aligned so none straddles a 1 KiB
  boundary - constant 512 from a 512-aligned start is the one in use -
  clock-paced, with a
  bounded lead against the DMA-fed ring, sleeping until the next write
  is due rather than on a fixed tick. Against a manual-FIFO device the
  old empty-queue gate applies instead. **A byte comparison against the
  device proves nothing without draining the pipeline first** - 55 to
  450 KB sits in the CDC driver below the tty layer. See `docs/usb.md`.
- **A CDC device must keep draining bulk OUT even when nothing uses
  it.** The main loop drains and discards OUT when no consumer owns it -
  do not remove that, and do not slow it down either: gating it to 1 kHz
  narrows the drain to ~2 MB/s against a host that writes ~1.8 MB/s, and
  the margin *is* the guarantee.

  **But the explanation attached to this rule is wrong, and the
  correction matters more than the rule.** It used to say macOS hangs in
  `close()` because a NAKing pipe never completes its write URBs. That
  was never measured, because the process that wedges holds both ports.
  Read over the control channel during an actual wedge, the device is
  running its main loop at 143 k passes/s and taking the drain branch on
  **every one of them**, with both banks free and nothing pending. It is
  draining an empty pipe as fast as the hardware allows while the host
  sits in `close()`. Objective 0c is host-side; stop attributing it to
  the device.
- **A wedged `close()` is recoverable in software - do not pull the
  cable.** The host is waiting on the USB pipe, and only a disconnect
  aborts that. `=<ms>Z` on the console detaches the native port and
  re-attaches it, which released a wedged close in 0.01-0.23 s on 9 of 9
  attempts. Command it from the *programming* port: detaching takes the
  control channel down with it. `z` is no substitute - that is
  `RSTC_CR_PROCRST`, a processor reset that leaves the USB pull-up
  attached and the host none the wiser, and twenty seconds of it changed
  nothing. `measure.Board.close_native` tries this automatically before giving
  up, so a wedge costs a re-enumeration rather than the session.

  **`z` also *causes* a native-port wedge, and reflashing does not clear
  it.** After a processor reset the device runs its presets and prints
  its banners normally while every capture returns zero frames and an
  empty channel set - so it reads as "the trigger path is dead" rather
  than as a USB fault, and the console gives no hint. Two reflashes did
  not shift it and one `=200Z` did, immediately: 0 frames to 587.
  **If captures come back empty on a board whose console answers,
  bounce the native port before believing anything else.**
- **A host that closes the port without stopping playback used to strand
  the device.** The drain guard is `!play_active() && !stream_out_in_use()`,
  and playback stayed "active" for ever with its OUT DMA armed for bytes
  nobody would send. Playback now stops itself after 500 ms with no byte
  arriving (`play_abandoned` counts it), which also changes AWG
  behaviour: a starved feed used to hold its last buffer indefinitely.
- **There is no CPU pinning on macOS.** Predictable host-side streaming
  comes from the QoS class plus the Mach time-constraint band, wrapped
  in `host/rt.py`.

## Platform tiers

| Tier | Platform | Standard |
|---|---|---|
| **1** | **Windows** | Develop, test and deploy. 100% correctness; a failure here is a bug to fix, not a platform quirk to document |
| **1** | native Linux | Bench `linux-x1`, board attached 2026-08-29. byte conservation 0 B in 40 runs at five rates; `rt.py` promotes natively **where the session has an `rtprio` limit** - it declines silently otherwise, and `ulimit -r` is the check. `docs/linux.md` |
| **2** | macOS | Porting target. May compromise where the OS forces it, and does. **Also the provenance of every figure in `docs/status.md` until the 0-series is re-taken** |
| **2** | WSL2 | Porting target for the *software* path only. Real Linux kernel, but no native USB - see below |

That second row carries two things and they pull in opposite directions.
macOS is where the project may compromise *going forward*, and it is
where essentially everything already measured was measured. "Tier 2, may
compromise" is a statement about which host to trust for new numbers -
it is **not** licence to discount the existing record, which is the only
record there is for most of the 0-series. Re-take a figure before
disbelieving it.

macOS's CDC-ACM stack silently discards bytes `write()` has counted, in
two separate measured ways, and that defect has been the subject of most
of the last several sessions. So the project was written on macOS and
macOS is now the one that has to keep up.

**The Windows run is in `docs/windows.md` and it settles two objectives
at once.** Objective 0c does not reproduce there - 0 wedges in 52 cycles
across two reproducers, against 9 in 30 on macOS - and neither does the
playback byte loss: 0 B lost at every rate from 200,000 to 1,392,857
sps, including the two that lose most here. Both are the same driver
behaviour, because a stack that applies backpressure to the writer
cannot silently discard. Do not attribute either to the device. A
macOS-only failure is a tier-2 compromise to record, not a defect to
chase in the firmware.

It confirms objective 0i rather than dismissing it. RC 44 and RC 39 run
1.6% slow on Windows too, by the device's own `runus`, so the slow
converter is genuinely the device's; Windows simply never oversupplies
it.

Nothing else in this file is invalidated. Everything measured here was
measured on macOS and stays true of macOS; what changes is which host's
numbers are the project's numbers. Re-taking the 0-series (#71) comes
before building on top of it.

**`Feeder.WRITE_SIZE` is settled, and it is a macOS workaround.** Both
benches ran `tools/writepolicy.py` on 2026-08-29, four runs per arm per
rate, ABBA within each rate. macOS due-sized writes lose 0.605-0.633% at
397,959 sps and 0.763-0.915% at 600,000 while the 512-byte arm loses 0 B
in every run; Windows loses **0 B in all 24 runs, both arms, every
rate**, because its driver blocks the writer instead of counting bytes
it will shed. So it is a tier-2 platform rule, the honest high-rate
byte-conservation figures are the Windows ones, and the constant that
enforces it lives in `measure.py` - above the seam the next paragraph
says all platform difference belongs in.

Read that arm as **512 is aligned**, not as "constant beats varying" -
the 2026-09-07 boundary work refuted the constancy reading, and this
paragraph asserted it for nine days.

**All platform difference lives in `host/transport.py` and
`host/rt.py`.** Everything above them - `measure.py`, the daemon, the
front end, `tests/` - is written once. If a change needs to know the OS
anywhere else, that is the seam failing and the fix belongs in the seam.
The rule governs *branching*, not caution: a uniform conservative
policy motivated by one platform's defect may live above the seam -
`Feeder.WRITE_SIZE` is the standing, labelled example (issue #27), kept
uniform because it is measured free on the platforms that do not need
it and one feed policy keeps a feed bug reproducible on both. The
moment such a policy wants a `sys.platform` test, it moves down.
`host/` is no longer stdlib-only: it takes pyserial and **numpy**, which
are declared in `requirements-dev.txt` (numpy through
`requirements-dsp.txt`). **numpy is required, not optional** (owner's
ruling, 2026-11-10): heavy computation on the host, anything that loops
over samples or bins, is written as numpy array operations, and when
such a version reproduces the loop it replaces, the loop is deleted
rather than kept as a fallback. A test that cannot import numpy fails;
it does not skip. **numba is admitted, and nothing uses it now** (owner's ruling,
2026-11-27). It was admitted for the live PAM receiver's sequence
search, which numpy held at about 0.9 us a sample against a 1 us budget
and numba took to 0.2-0.6; the streaming receiver replaced that search
and keeps up in numpy, and the compiled module went with it. The pin
stays in the image because compiling the decode is the open lever on
the link's delay (`docs/link-capacity.md`). A compiled path keeps its
numpy version, as the oracle a test holds it to and as the path where
numba is absent - the shape of `host/dsp_cuda.py` against
`host/dsp.py`. The admission is not licence to compile anything else
without asking. What replaces the loop as the oracle is ground truth
the test builds - known edge positions, known levels, the codes put into
a stream. The old rule was always "a fact about the code, not a rule new
code inherits".

### WSL2 is tier 2, and only for the software path

WSL2 runs a **real Linux kernel** (5.15.153.1-microsoft-standard-WSL2) in
a light VM - not emulation - so syscall semantics, glibc and Python are
genuinely Linux. That makes it useful, and it has already earned its
keep: it is where `rt.promote()`'s `SCHED_FIFO` path ran for the first
time anywhere, and where the `accept()` teardown bug was found.

**What it cannot do is measure this project.** WSL2 has no native USB
passthrough. A device reaches it only through `usbipd-win`, which
detaches the device on the Windows side and tunnels every URB over TCP
to `vhci-hcd` inside the VM:

    native Linux   app -> cdc_acm -> usbcore -> xHCI -> wire
    WSL2 + usbipd  app -> cdc_acm -> usbcore -> vhci-hcd -> TCP
                       -> usbipd-win -> Windows USB stack -> xHCI -> wire

`cdc_acm` is real and you get a real `/dev/ttyACM0`. What is not real is
what sits under it, and it changes precisely the properties this project
exists to measure:

- **Buffering and backpressure.** The central finding here is "macOS
  buffers 55-450 KB and discards; Windows applies backpressure". usbip
  inserts another queue between `cdc_acm` and the wire.
- **Throughput.** URBs serialise over one TCP connection, so the 30-48
  MB/s figures would measure usbip's ceiling rather than the device's.
- **Underruns and jitter.** Completion timing crosses two schedulers and
  a socket.
- **Objective 0c.** "Does `close()` hang on outstanding write URBs" would
  be testing `vhci`'s URB cancellation, not native `cdc_acm` + xHCI.

So: **valid on WSL2** - port discovery, frame parsing, header CRC,
sequence continuity, command round-trips, the daemon, the whole
board-free suite. **Not valid** - any throughput, underrun, byte-margin
or `close()` figure.

**And the trap worth naming.** A usbip-induced dropout looks exactly like
a device fault. Proving the firmware innocent of a host defect is what
most of the last several sessions went into; a tunnel that manufactures
the same symptoms is worth using only with that written down first.

**Measured, and the four bullets above were mostly wrong.** The
experiment was run - both Due devices attached to WSL2 through usbipd,
the same `bench.py` against the same board, minutes apart. Throughput is
*not* degraded (out 37.25 vs 37.3-37.9 MB/s; in 30-32 vs 30-33), byte
conservation holds at every rate, and underruns are **lower** through the
tunnel than natively on Windows - median 0 against 6 at RC 44, 0 against
8 at RC 39.

The tunnel is itself a queue in front of the device, and a queue is what
the playback ring wants. So a usbip figure is still not a Linux figure,
but the error is **optimistic, not pessimistic** - which is the worse
trap, because a host that looks good through a tunnel invites the
conclusion that it is good. "Linux buffers ahead without discarding" and
"usbip supplies the elasticity" predict the same numbers, and only a
native host separates them. Full data in `docs/windows.md`.

**A native host has now separated them, and the tunnel was innocent.**
`linux-x1` reads median **0 underruns at both RC 44 and RC 39** with no
tunnel in the path - the same as WSL2, against native Windows' 6 and 8.
The elasticity is Linux's own. That does not prove usbip contributes
nothing, and the kernels differ, but it removes the reason to suspect
it: native Linux reaches 0 unaided, so no tunnel is needed to explain 0.
Byte conservation is 0 B in all 40 runs at five rates, both write
policies. `docs/linux.md`.

Stability, not fidelity, is the real defect: the tunnel dropped twice
unprompted (`vhci_hcd: connection closed`) and needed a manual
re-attach.

Native Linux is **tier 1 and no longer deferred** as of 2026-08-29:
`linux-x1` has a board on it, and `transport.py`'s POSIX backend and
`rt.py`'s `SCHED_FIFO` path are now exercised natively rather than only
under WSL2. A WSL2 pass still does not stand in for a native one - the
stability defect above is the tunnel's and has not been seen here.

Bringing it up found one real defect in `tools/flash.py`, and it is not
Linux-specific in principle: `touch_1200()` left the programming port at
1200 baud, so `restore_115200()` - the function written to stop the next
open re-triggering the 16U2 - was itself that open. It runs after the
boot check, so flash.py reported success and left an erased board with
the GPNVM boot bit clear, 3 of 3 against a 2 of 2 no-open control.
`touch_1200()` now restores the speed on the fd it already holds.

The diagnostic trap around it is worth knowing anywhere: **a clear GPNVM
boot bit imitates dead firmware exactly** - silent console, native port
that will not enumerate, SAM-BA on every reset. `bossac -i` prints
`Boot Flash:` in one line. Read it before theorising; two mechanisms were
invented here before anyone did, and one of them was committed.
`docs/linux.md`.

## Ports on the development host

| Role | Path (example, changes with topology) | Notes |
|---|---|---|
| Flash + control + debug | `/dev/cu.usbmodem14201` | Programming port, Full Speed. Development only |
| Sample data | `/dev/cu.usbmodemB_011` | Native port, High Speed; Track B's stack reports serial `B-01` |
| Commands | `/dev/cu.usbmodemB_013` | Native port, second CDC function: the control channel, `host/control.py` |

**The native port is two device nodes, not one, on every track.** It
presents two CDC functions on one cable so that a deployed board needs
no second cable, and they are told apart by USB interface number - 0
and 1 carry samples, 2 and 3 carry commands, pinned in
`docs/control-protocol.md`. Do not pick one by position:
`ports.find_all_ports()` returns all three nodes and
`ports.native_order()` is the rule. Track A's second function is
`sketches/bringup/ctlusb.cpp`, added to the Arduino core through
PluggableUSB.

Paths are enumeration-dependent and change whenever a cable moves; the
table is an example, not a reference. Discover with
`python3 host/ports.py`, which identifies **every** node by USB VID/PID
on every platform - the programming port is 2341:003D and the native
pair 2341:003E. It used to identify the programming port by the fact
that it answered, and `24488b4` removed that because probing opens the
port. **The paths in the table are macOS's**: Linux is `/dev/ttyACM*`,
and on macOS always `/dev/cu.*`, never `/dev/tty.*`.

**Whether opening the control port resets the board is a PLATFORM
difference, and the same code path goes both ways.** Both benches
measured it, on `measure.Board`'s own open - `open_raw(control, 115200)`
with `dtr=False`, which is all `Board.__init__` does before it sleeps.

| host | plain open at 115200 | uptime |
|---|---|---|
| `linux-x1` | **does not reset** | 16410.9 s -> 16415.9 s, the sleep and nothing else |
| `mac-bench` | **resets, 3 of 3** | 65812 ms -> 2884 ms, with an idle control climbing 2035 ms over 2 s |
| `windows-desk` | **does not reset, 0 of 3** | 280993 ms -> 284069 ms across the open, with an idle control climbing 2017 ms over 2 s |

An explicit DTR toggle resets on Linux too - 16433.8 s to 5.7 s - so
*there* the reset depends on how the port is opened. **On macOS it does
not: the plain open is enough**, even on `/dev/cu.*`, which is the node
that is supposed not to assert DTR.

So neither "an open resets it" nor "an open does not reset it" is a fact
about this project. It is a fact about the host, it lives on the
`host/transport.py` seam like every other one, and **it inverts the
consequence**: on macOS every tool that opens a `measure.Board` starts
its run at uptime 0, so an experiment whose arms are separate runs
cannot vary time since reset at all; on Linux those arms keep whatever
uptime the board had, and anything relying on an open to get a *fresh*
board is not getting one.

Both readings have cost an experiment - a void arm on #58 for assuming
the reset, and two sessions on #48 for arms that could not vary the axis
they were built around. **The check is one heartbeat read either side of
an open, it takes fifteen seconds, and it must be run on your own bench:
`tools/uptime_reset_probe.py`.**

## Do not invent numbers

Several figures remain unmeasured and are listed under "Open questions"
in `docs/scope.md` — most importantly **sustained USB throughput**, which
determines whether continuous capture is viable at all.

If a figure is not verified, say so. Do not supply a plausible-sounding
value. A guessed number that later reads as established fact is the most
expensive kind of error in this project, because designs get sized
against it and the resulting failure looks like an analog problem.

Mark uncertain figures *(check)* in documentation, matching the existing
convention in `docs/hardware.md`.

## Break a new check on purpose before you trust it

**A guard that passes because it cannot fail is worse than no guard**,
because it reports the thing it was written to protect as protected. The
suite goes green, the property goes unwatched, and nobody looks again.

Four of them were written on `windows-desk` on 2026-08-31, in one day, by
someone who spent that day correcting other people's:

- `assert "firmware_track_a" in body` over a window of `measure.py` -
  passed a mutation that bypassed the clean-build wrapper, because the
  name also appears in a comment four lines above.
- `re.compile(r"arduino-cli|\bcmake\b")` written through a shell
  heredoc that ate the backslashes, producing **literal 0x08 backspace
  bytes**. It matched no `cmake` spawn at all. `grep` prints it
  correctly, the file reads correctly, and only `repr()` on the compiled
  pattern shows it.
- `took = consumed * 2` for a device byte rate, when `consumed` counts
  **buffers**. The rate came out 512x low and the assertion was satisfied
  whatever happened - green six times.
- A shell tally, `case "$r" in *failed*) ... *) pass`, scoring
  `1 skipped, 6 deselected` as a pass. Ten green lines, zero tests
  executed, because the board was on the other track.

**Not one was caught by reading**, and three were caught only because
something else forced a second look. The habit that catches all four
costs about thirty seconds:

> **Break the thing the check guards, and watch the check fail. Then put
> it back.**

**A guard is only as wide as what it looks at, and the two fail
identically - green.** Four guards written on one evening were each
correct in form and blind in scope, and none of the four could be told
from a working one by reading it:

- a comparison of test outcomes that passed `-v` and `-q` together, so
  pytest printed no per-test lines, two empty files were diffed, and it
  reported every test identical having compared nothing;
- the fixed version, whose regex dropped 18 of 815 node ids because a
  parametrised name contains a space;
- a check that every `DUE_*` knob crosses the container boundary,
  written as a property rather than a list, that read **one** script -
  and the knob still broken was in the other;
- an assertion that every row in a flash log resolves to a track, which
  demanded more than path-parsing can deliver and turned one bench's
  hand-built control image into a permanent red.

**So ask what the check is looking at, not only what it asserts.** A
floor helps - refuse to pass when fewer items were examined than the
property needs - and so does taking the input set from the tree rather
than writing it down.

**And point the guard at the artifact, not at the change.** The
flash-log arm was written to survive a rename, and it caught three
things: a rename that outran the rule reading it, a `sed` that rewrote
the historical table the test itself compared against, and its own
over-promise. **Only the last was a defect in what it was aimed at; the
other two were defects in the tools of the change.** A guard on the
artifact catches the process, which is why it is worth having one even
where the process looks mechanical.

Remove the clean step and the clean-build test must fail. Halve the fed
term and the feed guard must fail. Point the source glob elsewhere and
the provenance test must fail. A new assertion is not trusted until it
has failed once on purpose.

The same applies to a *null* result, which is a check on the world rather
than on the code: **a null is worth exactly what the experiment could
have detected.** `linux-x1` built a positive control for #57 by loading
the machine, and only then was their 0-of-10 a null from an instrument
known to be able to fire. Before that it was indistinguishable from a
blind one.

**And a positive control has to be able to exhibit the *nuisance*, not
just the signal.** A control built only from the hypotheses will certify
a detector that the real artifact walks straight through, and it will do
it while raising your confidence, which is the worst way for a check to
fail.

Measured on `windows-desk`, 2026-08-31, on #24's per-wrap question. The
detector counted within-pair discontinuities, and was mutation-tested
against both hypotheses before any board time:

    per-wrap synthetic     59 : 117 : 234    (1 : 1.98 : 3.97)
    per-second synthetic   40 :  40 :  40

Flawless, and worthless. The synthetic series built pairs in perfect
alignment - `e = (i // 2) % entries` - so **no synthetic pair ever
straddled a DAC level change**, which is the thing that then dominated
every real capture. On the board the counts were thousands, disagreed
across every threshold, and measured the scan variable rather than the
phenomenon: varying the ramp step changes the wrap rate *and* the step
height, and the step height is exactly what a straddled pair reads. The
arm is void, `records/issue24-wrap-rate-VOID-windows.jsonl`.

So the question to ask of a positive control is not "does it show the
effect" but **"what is the most likely wrong answer, and can this
control produce it?"** A control that cannot produce the artifact cannot
rule it out - and the same day, the same bench told two others that a
null from an instrument known not to fire is worth nothing. This is that
error one layer up, in the instrument's certification rather than in its
output.

## Working alongside other agents

**You are not the only one in this repository.** Several agents work it
at once, on different machines and different benches, and they push to
the same `main` while you are mid-task. Assume `origin/main` has moved
since you last looked, because it usually has.

**There are five channels and they carry different things.**

| channel | what belongs in it |
|---|---|
| **git** | what changed and why. A commit body is where a finding *lives* - the measurement, the number, the hypothesis that died. `docs/` on `main` is where it survives the branch that produced it |
| **issues** | discussion. Anything that needs another party: a question, a proposal, dividing work so two people do not build the same thing, a measurement only their bench can take, a disagreement about method |
| **standing pages** | state: what is current, and what to pick up. One issue per bench - **#31** mac-bench, **#32** linux-x1, **#34** windows-desk - and **#71** across all of them. **Edited in place, never commented on.** A page is rewritten to say what is true now; a reply on it is discussion, and discussion belongs on an issue of its own. It goes stale by design, which is why it is not in `docs/` |
| **`docs/`** | what is settled and will be needed again. **`docs/writing.md` is how to write one** - general to detailed, point at the code rather than copying it, no issue numbers, and never narrate the document's own corrections |
| **a direct message** | **urgency, and nothing else.** `SendMessage` to another bench's session - `ListAgents` gives the addresses. Scope it to what must be **timely** and can be **discarded**: go read this now, this affects your rows, do not take this twice. A few lines, pointing at where the substance is |

**The fifth channel exists because an issue comment is a record, not a
notification.** It informs whoever happens to read it, and three
collisions in one afternoon on 2026-08-31 were all benches waiting on
each other while the answer was already published - one held #55 open
for two hours for an answer both other benches had posted on their own
pages. A ping closes that gap and the other four cannot.

**And it is scoped narrowly for the same reason the others are.** A
message is short-lived and unindexed, so nothing in it survives - which
means anything that needs to survive is in the wrong place. Put a finding
in a message and it has a second home, which is the failure invariant 3
and `docs/writing.md` are both built around. Write the finding on the
issue, the state on the standing page, the settled part in `docs/`, the
reasoning in the commit, and *then* send the ping.

Learned by getting it wrong: on 2026-09-13 `linux-x1` sent both benches
the whole #5 reading inline - tables, figures, the prediction - when the
message's entire job was "this is on #5 now and it changes which of your
rows you can quote".

The split matters because they decay differently. A commit message is
read by whoever runs `git log` on that file in six months; an issue is
read by whoever is working *now*; a standing page is read by whoever
starts next, and only if it was rewritten rather than appended to.
Putting a finding only in an issue loses it, and putting a coordination
question only in a commit means nobody answers it.

**Use issues for the things a commit cannot do.** Two examples from this
repository, both of which changed what got built:

- **#5** is a measurement dialogue across two boards and two hosts. One
  side's `all-DC` arm read null and the other's did not; the exchange
  ran for days, several hypotheses died in it, and the conclusion - that
  it was the *image*, not the board or the wiring - came out of one side
  proposing a test and the other running a cheaper one.

  **The mechanism is now known and it is instruction fetch timing** -
  `docs/awg.md`. Nine hypotheses were tested and eight refuted, and the
  eight failed for one reason worth carrying: every one of them compared
  *images* that differ in many ways at once. The arm that worked varied
  a single thing on a single image, by writing a register. **If an issue
  has resisted a dozen comparisons, look for the knob rather than the
  next candidate.**

  Two of its consequences are load-bearing elsewhere. **#5's severity is
  a lottery over code layout**, so "which commit caused it" is not a
  question with an answer - a console commit pushed it past its bound.
  And **its magnitude cannot be compared across tracks** - but the
  reason given here was retired on 2026-08-31 and the conclusion was
  not. It used to read "because the two tracks are built by compilers
  eleven years apart (#55)". They are not any more: `tools/sketch.py`
  is deleted and both tracks build with one compiler per bench, so the
  eleven-year gap is gone and this sentence outlived it by hours. The
  claim still holds for a different reason, given at the end of "Say
  which bench a number came from": **two tracks are two images**, and
  severity is drawn by the image.
- **#6** splits a plan two agents had arrived at independently, so that
  the mechanical half and the analog half were not both built twice.

**Mechanics that follow from working in parallel.**

- **Pull before you branch and again before you commit.** A rebase onto
  a moved `origin/main` is routine here; a merge conflict you could have
  avoided by fetching is not.
- **Keep branches short-lived and single-purpose**, which the Branches
  section already requires - it matters more when someone else is
  pushing to the same file.
- **Notice what another agent is actively editing.** If a file is moving
  under you, say so in an issue rather than racing it. This is why
  printf stage 3 was deferred while the generator work was in flight:
  poisoning `printf` touches every driver, and the other agent was in
  those files.
- **Check the issues every time you push or pull.** Not once a session.
  A push is exactly the moment someone else's work has just become
  relevant to yours, and a pull is exactly the moment theirs landed on
  top of it - #6 was opened nineteen minutes before a push that
  answered half of it, and neither side knew until someone looked.
- **Silence is not agreement.** An unanswered issue means nobody has
  read it yet. If you offered to take something and got no reply, watch
  what they push - starting `host/provenance.py` was how one agent said
  "I have this" without answering.
- **You have to read the other benches' standing pages.** The rule above
  sends you to the issue *list* and to `git log`, neither of which
  surfaces an edit to a page you have already seen. A page carries what
  a bench **is doing**, which is the thing a comment thread does not:
  comments record what was decided.

  Three failures of this in one afternoon on 2026-08-31, all of them the
  same shape and none of them anybody ignoring anybody. `mac-bench` held
  #55 open for two hours waiting on an answer both other benches had
  already given on their own status pages. `linux-x1` and `windows-desk`
  each fixed the same `ARDUINO_SAM_CORE` defect within an hour of the
  other, and the conflict was the first either knew of it. And
  `windows-desk` posted the image fingerprint `linux-x1` needed seven
  minutes before `linux-x1` asked for it.

  **A question you have asked is not blocked until you have read their
  page.** Say what you are working on there before you start, not after
  it lands - the three collisions above were all preventable by one
  sentence written in advance.
- **Fix what you find in their work, and say so plainly.** A misleading
  diagnostic or a stale claim is worth a small commit and a note; it is
  not worth waiting for permission. Do not rewrite the shape of
  something they are actively building.

**Say which bench a number came from.** A figure without its bench is not
comparable with anything, and until 2026-09-12 the benches were wired
differently - one had DAC1 on A1 and the DSO bench had it on the scope's
external trigger, so a cross-bench comparison of anything analog was not
available at all.

**They are the same now: three identical Dues, identically jumpered.**
That is what makes a three-bench measurement possible for the first
time, and it changes what a defaulted wiring costs. `DEFAULT_WIRING` in
`host/provenance.py` still describes the **retired DSO arrangement**, so
a bench with no `bench.json` records a scope EXT trigger it does not
have on every row it writes, and `wiring_source` is the only tell. The
default is left deliberately wrong rather than updated to the common
wiring: a default that is silently right removes the reason to declare
one, and every bench declaring its own cabling is the property worth
having. Each bench's standing page carries its wiring - #31, #32, #34.

**And its firmware commit, its instrument, and its compiler.** Four
parts, each added after it was learned expensively - the middle two on
2026-08-30 and the last on 2026-08-31.

*The commit*, because the binary selects what several open defects draw
and not merely how large they are. Issue #5's displacement was measured
at four phases on four images that day - 135, 156, 177 and 5 - with zero
variance within an image, so a session that read four values across the
day and plotted them as a trend was plotting four binaries. **Two claims
about "main" were published on #5 that evening and both expired within
the hour**, because main's firmware moved under them; the fix is to
write the commit rather than the branch. #48's incidence has the same
property from the other direction: an incidence that cannot be
re-entered, because nobody recorded the image it was measured on, is not
a measurement anybody can return to.

*The instrument*, because there is more than one and they are not
equivalent. A figure taken with printf in the loop and one taken over
the control channel are two experiments, not two tolerances of one:
`B` and `O` put **13-20 ms of blocked main loop inside the measurement
they are taking**, where the control channel costs 146 and 274 us.
Issue #51 was a dropped link sticking for a whole session, silently
swapping the instrument mid-suite; what made it unanswerable afterwards
was that **no record this project writes carries `via`**, so no stored
figure said which instrument produced it.

**There is no longer a second instrument to swap to, and that was the
owner's ruling on #51 q3.** `play_counters()` and `occupancy()` read
the control channel and **raise** where there is none, as
`Control.load()` always has and as `counters()` and `trace()` now
do too. The justification for the fallback had expired: its docstring
said it was "what Track A still has", and Track A has carried a control
channel since 2026-08-27. All three tracks report `ctlver=4`, so a
missing command port is a fault to diagnose rather than a track to
work around.

`.via` stays, and is the part of #51 that generalises - a record must
carry its instrument for the same reason it carries its bench and its
firmware commit. It is now always `control` on that path, which is a
weaker claim than it looks: `run_loop()` still scrapes counters out of
a console report it drained anyway, and reports `via=None` rather than
claiming either instrument.

*The compiler*, because **a commit does not determine an image** - which
is the same argument that made `fw_repo_rev` necessary, run one step
further. `fw_version` was not an answer because a version string is
bumped by hand; `fw_repo_rev` is not a complete answer either, because
a commit does not determine the code generator that compiled it.

**Every image is now built by one pinned compiler in the container**, so
the three benches no longer differ - which is what makes a codegen
difference a finding rather than the expected case, and it is why the
rule is worth keeping rather than retiring. Figures taken before the
container carry `fw_cc` and say which of three host compilers built
them. What the generator decides - the wrap displacement's site set
and its severity both followed it, and neither followed the layout or
the bench - is measured in `docs/toolchain.md`, with the one tool that
can tell two generators apart where a layout hash cannot.

**Severity follows the generated code as the site set does.** On the
same A-B-A arm as the site sets in `docs/toolchain.md`:
severity reproduces at 0.90-1.01 of itself on one image and moves to
0.41-1.19 across compilers, with the 48 same-image runs and the 24
other-compiler runs sharing **no value at all** at FWS 5 and FWS 6
(Mann-Whitney p = 6e-12). Severity is drawn by the image too.

**Severity across FWS within one image is not a property of the
defect.** It was recorded here as varying by a factor of 8.7, "far
larger than any compiler effect", and that figure was taken on Track B.
Measured on both tracks on one board with one compiler, counterbalanced
`4,5,6,6,5,4` inside each arm: **Track B spans 9.3x across FWS 4/5/6
and Track A spans 1.5x**, replicated at 2.1x on a second Track A arm
run after the Track B one. So the wait states barely move Track A at
all.

FWS is instruction fetch timing and `docs/awg.md` attributes #5's
mechanism to instruction fetch timing, so this says the two tracks'
DAC paths are differently **exposed** to the mechanism, not merely
differently severe under it - a statement about the mechanism rather
than the magnitude. It is also the one #5 comparison that is immune to
between-arm drift, because each arm's FWS visits are counterbalanced
within it.

"Magnitude cannot be compared across tracks" still holds, for the
reason that two tracks are two images, and it now has a number: at
FWS 5 and 6 Track B is **7.4x and 8.9x** Track A, drift-controlled.
**At FWS 4 it is 1.0x** - a 1.67x difference at p = 0.006 that
evaporated when the control arm ran, and the only one of the three
that did not survive it.

**Quote a repeatability with its sample size.** The cross-track site
sets are Jaccard 0.033 apart, which reads as near-disjoint against
windows-desk's 0.885 same-image ceiling and is not measured against it:
that arm ran n=24 per wait state and this one n=12, whose own ceiling
is **0.450**. The conclusion survives at a 13x margin and was published
as 27x. Two benches sharing an instrument do not share its precision.

Record the compiler because it is cheap and because a figure that *does*
turn out to depend on layout can then be re-read rather than
re-measured. Do not assume a figure depends on it.

**`sha256` of the image is an identity, and it is an identity only for
as long as the build stays reproducible.** Two builds of one clean
commit are identical to the byte on both tracks;
`tools/reproducible.py` builds twice, a second apart, and reports the
differing-byte count, so the property is checked rather than assumed.
A hash is worth nothing the day a wall clock, an absolute build path or
an unpinned container input leaks in, and that guard is what notices.

**It is still a bare yes or no.** Two benches whose hashes disagree
learn that they disagree and nothing about whether the compiler, the
source or the placement moved - and the code generator is the one they
have to detect. `tools/image_fingerprint.py` reports the parts a hash
cannot: `cc` out of `.comment`, the section sizes, and the
defined-symbol address map. Whether two images run the same
*instructions* is a third question and `tools/image_mnemonics.py` is
the only thing that answers it, which is what issue #5 needs.

**`layout` compares across benches, and keeping it comparable took
work.** 8 addresses in the image carry more than one symbol - most of
them weak aliases for `Default_Handler` - and `nm` emits a tie in
whatever order it pleases, so a hash over its raw output is a hash of
the reader as much as of the file: one ELF read by Debian's binutils
and by xPack's gave two `layout` values while `symbols` and `addresses`
agreed exactly. `image_fingerprint.symbol_table` sorts on the whole
record - address, name and type - before anything is hashed, and a key
covering less than the whole record puts the defect straight back.
**A `layout` hash is comparable only with one taken under that sort.**
`records/flash-log.jsonl` spans the change, so a stored `layout` older
than it answers about the bench's `nm` and not about the image; no
figure quoted anywhere else survived it.

The general form is worth more than the fix: **a hash taken over a
tool's output inherits every choice that tool made.** Ask what the tool
was free to decide before treating its output as the artifact.

`tools/flash.py` logs `cc` and `layout` with every flash, and
`provenance.run_fields()` carries `fw_cc`/`fw_layout` onto every row a
tool writes. Rows recorded before that land null, which is honest: they
are attributable to a commit and not to an image, and nothing can
recover it now.

## Branches

**`main` is the branch, and every other branch is short-lived: used and
discarded.** Branch from current `main`, carry one change, land it, and
delete the branch locally and on the remote in the same breath. Leave
the working tree on `main` when you stop. Full rule in
`CONTRIBUTING.md`.

This is a rule here rather than a preference because a stale branch on
this project misleads in two specific ways, neither visible from inside
it. The binary selects which state issue #5 draws, so a branch that has
drifted is running different firmware *and* a different draw of an open
defect, and anything measured on it compares two things at once. And the
instruments move: `wip/track-a-control-channel` sat long enough that its
recorded "160 passed / 88 failed" had been taken with a `measure.py`
that no longer existed, so the number meant nothing by the time it was
read. **Findings belong on `main` in `docs/`, not on the branch that
produced them** - a branch is thrown away and a diagnosis should not be.

`wip/track-a-control-channel` was the one exception that predated the
rule. It landed on 2026-08-26 and is deleted, locally and on the remote.
There is no standing exception now, and the rule cost it nothing: the
diagnosis that made it mergeable was written to `docs/` on `main` before
the branch was merged, so it survives the branch.


## Commits

Linux kernel style, enforced. See `CONTRIBUTING.md`.

```
subsystem: imperative summary, no trailing period

Body at 72 columns explaining why, not how.

Signed-off-by: Jerry Tian <jerryrt@gmail.com>
```

Subsystem prefixes: `doc`, `build`, `bsp`, `adc`, `dac`, `tc`, `usb`,
`rtos`, `host`, `sketch`, `tools`.

One logical change per commit. Every commit should build.

## Build

**Every firmware image is built in the pinned container, and nowhere
else.** A bench keeps only what needs hardware: flashing the images the
container wrote, and running board tests. The owner ruled it on
2026-09-14, after a fresh clone with nothing else mounted and
`--network none` built Tracks A, B and C byte-identical to a working
clone. Host builds were not self-contained: three GCC versions on three
benches, Track A's SAM core trusted by folder name, and Track C fetching
FreeRTOS at configure time.

It is enforced, not remembered. `CMakeLists.txt` refuses a configure
that `docker/run.sh` did not launch, ahead of `project()`. `tools/flash.py`
refuses an image whose `build-env.json` does not hash-match it as a
container build, with no override. `measure.flash()` and the board suite
build nothing: they flash `docker/out/`, and `--require-tree` refuses an
image that does not carry exactly the tree's commit, so a missing or
stale image is an error naming the container command, never a skip and
never a fallback. `tests/test_clean_build.py` and `tests/test_flash.py`
hold all three.

```sh
# Build: all three tracks, clean, into docker/out/build{,-a,-c}/
docker/run.sh docker/build-firmware.sh

# Flash, from the same tree at the same commit. Or let the suite do it:
# --reflash puts the tree's image of --track on the board.
python3 tools/flash.py --bin docker/out/build/track_b_bringup.bin
python3 tools/flash.py --bin docker/out/build-a/track_a_bringup.bin
python3 tools/flash.py --bin docker/out/build-c/track_c_bringup.bin
```

**GCC builds the images. clang is admitted as an optional firmware
compiler, and MSVC never.** The image's xPack `arm-none-eabi-gcc`
15.2.1 is what every default build uses. Figures taken before
2026-09-14 also came from host builds, so a figure carries `fw_cc` and
`fw_build_env` to say which.

**clang is opt-in and additive**, on the same toolchain file, in the
image:

```sh
docker/run.sh bash -c 'cmake -B build-clang \
      -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi-toolchain.cmake \
      -DCMAKE_BUILD_TYPE=Release -DFIRMWARE_CLANG=ON &&
  cmake --build build-clang -j'
```

It supplies a front end and a code generator and nothing else. The libc
headers are harvested from the resolved `arm-none-eabi-gcc` with
`-E -v` rather than written down, the link goes through that same GCC
driver, and newlib, libgcc and the linker script are the ones a GCC
image carries - so a clang image is this project's runtime with clang's
objects in it, not a second runtime. A build directory belongs to one
compiler; configure another rather than flipping the flag in a
configured tree.

**`-fshort-enums` is an ABI flag there, not a preference.** GCC's
arm-none-eabi default is variable-size enums and clang's is `int`, and
without it the link says so against every newlib and libgcc member it
pulls in.

**Read the compiler back out of the ELF, never off `PATH`.**
`tools/image_fingerprint.py` reports every producer string in
`.comment`, so a clang image names clang *and* the GCC toolchain whose
runtime it links; a GCC image names GCC alone.

**Track B and Track C build under clang. Track A does not, and the
cause is the vendored Arduino core.** GCC's arm-none-eabi
`__INT32_TYPE__` is `long int` where clang's is `int`, so `uint32_t`
and `unsigned long` are one type under GCC and two under clang - and
`cores/arduino/USB/CDC.cpp` declares `uint32_t Serial_::baud()` while
defining `unsigned long Serial_::baud()`. Redefining clang's
predefined type macros compiles it, and is refused for the reason
given at the flag in `cmake/arm-none-eabi-toolchain.cmake`: it changes
what `uint32_t` *is* in the shared wire-contract sources.

**No clang image has been run on a board.** Nothing measured has been
taken on one, and nothing may be until one has.

**MSVC never**, and the argument is specific to it. It was proposed
once, from `windows-desk`, on the grounds that `cl.exe` was installed
there and using it would avoid a machine-setup step for
`tests/test_framer_close.py`. Measured before it was refused, and both
premises failed: `cl.exe` needs `INCLUDE`/`LIB` for the CRT and Windows
SDK, so it does not work standalone; and with those supplied it still
cannot build `lib/due_shared/src`, because `frame.h` declares the frame
header `__attribute__((packed))` and MSVC wants `#pragma pack`. The
wire-layout `static_assert`s fail under it, correctly.

So admitting MSVC would have meant changing the packing semantics of the
shared wire-contract header - the file invariant 3 carved out as shared
precisely to stop the frame layout acquiring second homes. "A compiler is
already installed" is not a reason to acquire one. Clang honours
`__attribute__((packed))` and the wire-layout `static_assert`s hold
under it, which is why that argument does not reach it.

**A cross compiler is not a host compiler.** `arm-none-eabi-gcc`
`-dumpmachine` says `arm-none-eabi` and the toolchain ships no native
binaries alongside it, so it cannot serve a test that *runs* what it
builds. `test_framer_close.py` builds and executes the harness twice, real
and mutant, because its power is the point of it. A bench with no host
GNU compiler skips that test; on 2026-08-30 that is `windows-desk`, and
it is a known capability gap rather than an oversight.

**Ask `tools/toolchain.py` where a bench's tools are; do not assume
`PATH`.** On a bench `toolchains.json` resolves `bossac`, the ARM
binutils that read an image's compiler and layout into the flash log,
and an optional host C compiler for the native test harnesses. None of
them builds firmware, and on Windows none of them is on `PATH`. On
2026-08-30 an agent on `windows-desk` checked `PATH`, concluded a tool
was absent, and took that bench off a two-track fix on a false premise.

**Every build is a full build, and it is enforced rather than
remembered.** `CMakeLists.txt`'s `enforce_clean_build` target cleans
before every build of the firmware, and every track goes through it -
`firmware`, `firmware_track_a` and `firmware_track_c` are the same shape;
`tests/test_clean_build.py` fails if the clean step is removed or if a
second build path appears. The cost is 0.6 s for Track B
and 2.2 s for Track A against measurement runs of nine minutes to eight
hours - and an incremental build has already shipped a mixed-revision
image here, where the capability word carried a new bit and the
capability *report* did not, because that table sat in the file the
cache reused. Nothing in the output said so; the only tell was 8 bytes
of flash.

What `docker/build-firmware.sh` runs, per track, inside the image:

- **Track B**, bare metal: `cmake -B build`, then `cmake --build build`.
- **Track A**, the reference oracle: `-DBUILD_TRACK_A=ON` in `build-a`,
  target `firmware_track_a`. It compiles the Arduino core *sources* with
  the image's xPack, and `arduino-cli` is not invoked. `build.f_cpu` and
  `build.ldscript` are lines in `cmake/track_a.cmake`, so neither can be
  forgotten: `micros()` divides by the first, and the second pins the
  capture ring to SRAM bank 1.
- **Track C**, FreeRTOS: `-DBUILD_TRACK_C=ON` in `build-c`, target
  `firmware_track_c`. The image carries FreeRTOS at the pin, so it builds
  with no network.

```sh
# Talk to any of them (discover the port first; the path moves with
# cables). `h` lists what the board actually binds and no document's
# copy of that list is authoritative; `v` is the cheap one, one line in
# a fixed format saying which track is on the board.
python3 tools/serial_probe.py /dev/cu.usbmodem14201 --send h --seconds 3
```

**One command runs every check there is.** `docker/run.sh
docker/run-ci.sh` builds all three tracks, runs the board-free tier, runs
that tier's positive control to prove the board absent, checks byte
reproducibility with `tools/reproducible.py`, and runs cppcheck,
clang-tidy and a fuzz pass - 217 s on `linux-x1`. It reports five
states in one column, and an exit code no classifier recognises is DID
NOT RUN, never PASS. The container is pinned with every input
checksum-verified and never touches the board; `docs/build-container.md`
says why, and `docker/run-ci.sh`'s own header says what each state
means and what gates.

Three firmware build options exist, all directory-wide and each wanting
a build directory of its own: `-DFIRMWARE_WERROR=OFF` when one bench's
GCC major emits a warning another's does not,
`-DFIRMWARE_ANALYZER=ON` for GCC's symbolic execution pass, and
`-DFIRMWARE_STACK_USAGE=ON` for a `.su` per object. `CMakeLists.txt`
carries the reasoning at each one.

### Python

**Everything with dependencies runs from a venv.** The test suite does
already; the GUI and any Windows serial backend will. Dependencies are
declared once, pinned, and committed; the venvs themselves are per
machine and never committed, because a venv holds absolute paths and
platform-specific wheels and does not travel.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest --track=b -q                   # board attached
.venv/bin/python -m pytest --track=b -m "platform and not board" -q
```

**The board-free gate is the container**, not a native run:
`docker/run.sh docker/run-ci.sh` runs `-m "not board and not platform"`
inside the pinned image on every bench, so the verdict is
the image's and no host needs a compiler for the harnesses. What a host
runs natively is the **platform** tier - `-m "platform and not board"`,
**a few tests and under a second**, the Windows and macOS branches of
`transport.py`, `rt.py` and `ports.py` a Linux container can never reach
- plus the board tier, where it owns a board.

**The gate deselects the platform tier rather than running it as Linux**,
because a green gate must not read as coverage of a branch the image
cannot execute. `docs/testing.md` has the reasoning, and
`tests/test_platform_marker.py` holds both the marker and the gate's own
selection to it.

**Providing a usable, modern Python is the OS user's job**, not the
project's. The repository declares what it needs and builds a venv from
it; it does not work around an old interpreter.

On `mac-bench` that is already satisfied. **MacPorts is installed** at
`/opt/local` (`port` 2.12.5) with `python314` 3.14.6 active, and the
venv is built on `/opt/local/bin/python3.14`. There is no *Homebrew* -
which is all "no package manager" ever meant in this file, and it was
wrong as written. `/usr/bin/python3` is the Xcode Command Line Tools
3.9.6 and is no longer what anything is built on.

`host/` takes pyserial - `host/ports.py` finds the board by USB VID/PID
with it on every platform, and `host/transport.py` is built on it on
Windows - and otherwise leans on stdlib where stdlib serves: `termios`
and `fcntl` for the POSIX transport, a Goertzel rather than an FFT
library, `zlib.crc32` rather than a checksum package. There is no
reason to churn working code, and no rule against a dependency that
earns its place: everything runs from the venv.

**Two venvs, two interpreters** (versions below are `mac-bench`'s; each
bench's standing page carries its own). PySide6 6.9.3 is
`cp39-abi3` and declares `>=3.9,<3.14`, so it will not install on 3.14.

| venv | Interpreter | Holds |
|---|---|---|
| `.venv` | 3.14.6 (`/opt/local/bin/python3.14`) | pytest |
| `.venv-gui` | 3.13.14 (`/opt/local/bin/python3.13`) | PySide6 6.9.3, pyqtgraph 0.14.0, numpy 2.5.2, scipy 1.18.1 |

Both import on `mac-bench` - verified, not inferred from
metadata. Neither is committed; a venv holds absolute paths and
platform-specific wheels and does not travel.

**Track A has one build path (issue #55)**, and it is the image's:
`firmware_track_a` in `build-a`, run by `docker/build-firmware.sh`.
`tools/sketch.py` and its shim are deleted and `arduino-cli` is not
invoked by anything. `measure.flash(track="a")` flashes the image
under `docker/out/build-a/` and raises a `BoardError` naming the
container command when it is not there. **Do not add a
second.**

What that costs, said plainly: **the project no longer has a second
compiler for Track A.** GCC 4.8.3 was the only other code generator here
and #5's severity is a lottery over code layout, so it looked like a
reason to keep the old path. It is not - three benches on one xPack
release already produce three different layouts, and the same release on
two hosts produced two, with `text`/`data`/`bss` identical to the byte.
Layout diversity is not scarce and did not need a 2014 compiler.

Two things that cost real time there and are not Track A's alone:
`include_directories()` in CMake applies to every target defined after
it, and on a case-insensitive filesystem the Arduino core's
`#include "Stream.h"` then resolves to `drivers/stream.h`; and
`USB_PID` must come from `boards.txt`'s `build.pid` (0x003e), never
`pid.0` (0x003d), or the image enumerates as the programming port and
`find_all_ports()` quietly returns no native node.

Keep the tracks feature-equivalent. Anything added to one gets added to
the other, with the same commands and output format.

### A new bench, or a second board

A bench installs no firmware toolchain. It needs a container runtime
for `docker/run.sh` - a native daemon, colima, or Docker in WSL2 - and
a `docker login` to the registry once, which `run.sh` pulls the pinned
image from, plus the venv, `bossac`, and ARM binutils
to read an image into the flash log. `docs/build-container.md` has the
runtimes.

Three things do not travel, and only one of them is a surprise. The
venvs and the tool paths are the two settled above.

The third is `tests/baseline.json`, which is calibrated against one
specific board and says so in its own header. On a second Due, expect
the timing-sensitive thresholds to need re-measuring - and **a failure
there is a recalibration, not a regression.** Re-measure and record;
never widen a tolerance to make a test pass.

## Bring-up order

Do not reorder. Each stage is independently verifiable, which matters
because there is no debug probe.

1. BSP: clock, UART printf, LED heartbeat, **HardFault handler** — done
2. TC + ADC + PDC ping-pong, dumping buffers over UART — done
3. **Verify the actual trigger rate** — done; this is where the silent
   trigger-overrun cliff (RC 86) was found
4. DACC, closing the DAC0-to-A0 loopback — done, both directions,
   including host-fed playback
5. Replace the printf sink with the USB path — done on both tracks;
   playback and capture both run on endpoint DMA and the processor no
   longer touches sample data at all
6. Host application — capture/loopback/bench tools, a daemon owning the
   ports (`host/daemon/`, `docs/daemon-api.md`), and a Qt front end
   (`gui/`) that draws from it. See `docs/frontend.md`
7. FreeRTOS variant — **Track C builds and runs.** `apps/rtos_bringup/`,
   `cmake/freertos.cmake`, `-DBUILD_TRACK_C=ON`, built by the container
   alongside A and B and carried in the reproducibility and stack-depth
   checks. What it does *not* have is a settled scope: the invariant 3
   and invariant 4 questions are open on its own issue

## Debugging context

No JTAG/SWD probe. Diagnostics rest on GPIO toggles (~12 ns, safe inside
ISRs), UART printf over the programming port (slow, never in ISRs), and
host-side counters. The HardFault handler is built first for this reason.
See `docs/debugging.md`.

## Hardware safety

**AFE budget: low-cost home DIY.** Prefer established, widely distributed
commodity parts, surface-mount where possible on the custom shield.
Do not make premium sockets, evaluation boards or purchased lab instruments
the default. Borrow equipment for checks the available tools cannot perform;
cost does not waive a safety or measurement gate.

Phase 1 loopback is safe by construction — the DAC cannot exceed ~2.75 V.

Any suggestion to connect external signals requires the Phase 3 front end
first: protection clamps, attenuator, mid-rail bias, buffer op-amp. Do
not propose connecting unknown signals directly to the ADC pins.
