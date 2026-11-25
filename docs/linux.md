# Native Linux: bring-up on `linux-x1`

`CLAUDE.md` carried native Linux as **tier 1, deferred** - "No host,
nothing measured. Not a claim until a Linux machine has a board on it" -
for the whole project. This is that machine. Everything here is
first-time-on-Linux unless it says otherwise, and it is written as
bring-up rather than as validation: a figure counts once it is taken,
not because the platform is nominally tier 1.

| | |
|---|---|
| Bench | `linux-x1` |
| Host | Ubuntu 26.04 LTS, kernel 7.0.0-30-generic, i5-8265U, 15 GiB |
| Python | 3.14.4 (suite), 3.13.13 via brew (GUI) |
| Toolchain | apt `arm-none-eabi-gcc` **14.2.1**, cmake 4.2.3, ninja 1.13.2 |
| Track A | `arduino:sam` 1.6.12 - the core **sources**, compiled by the image's own arm-gcc. `arduino-cli` is not invoked |
| Wiring | `DAC0->A0 only, DAC1 and A2 unconnected`, since 2026-09-21 |
| Board | Track B, `Due Scope B` / `B-01`, three nodes |

**The three-pin layout (`DAC0->A0, DAC1->A1, A2 bare`) is retired on
this bench as of 2026-09-21.** DAC1 no longer reaches any ADC pin.
Confirmed electrically with `tools/wiring_probe.py`, 3 rounds, ~197k
samples per capture, round 0 dropped by index: A0 tracks DAC0 in every
arm (peak-to-peak ~2771-2783 driven, ~27 at DC). A1 and A2 never track
DAC1 - in the discriminating arm (DAC0 held DC, DAC1 carrying the full
sine, sync off) A1's peak-to-peak is 36.5, the same tiny magnitude as
A2 (37.5) and A0 itself at DC (27.5), not the ~2700 a wired DAC1 would
produce. Instead both float at a fixed fraction of **A0**, stable
across three conditions where DAC1's own output changes completely:
A1/A0 0.296-0.299, A2/A0 0.559-0.561, with A1's edge fraction tracking
A0's shape rather than an independent source in every arm. That is the
sample-and-hold coupling `CLAUDE.md` documents for a bare A2 at ~56% of
A0, extended to A1 at its own ~30% - passive crosstalk, not a driven
pin. `tools/wiring_probe.py`'s own verdict reads NOT ANSWERED because
it still checks the retired layout's positive control (A1 >= 2000);
that is the old check meeting new wiring, not a defect in the data.

**Why this is not just "A1 read small because DAC1 was quiet."** The
three conditions behind the A1/A0 ratio vary DAC1's own commanded
output completely - DC, then a full-scale square, then a full-scale
sine - while A0's own state also changes between them. A pin still
carrying even an attenuated live path to DAC1 should show DAC1's own
waveform on top of whatever it picks up from A0; instead A1's
peak-to-peak and edge fraction track **A0 alone** in all three,
regardless of what DAC1 is doing. That is what separates "genuinely
disconnected" from "a still-connected but poorly-coupled pin", which
one arm cannot.

**Cross-bench note, added after `mac-bench`'s review of this page.**
Their own connectivity check (`d151e69`) ran the same layout/sync arms
on two boards and reports A1/A0 in the same 0.29-0.30 band. They
flagged, correctly, that a numeric match between "three conditions on
one board" and "the same style of check on two other boards" is
corroboration, not a second independent proof of disconnection - both
a bare pin's residue and a hypothetical weak DAC1 leak are small next
to A0's own swing, so the prior on the two landing in a similar range
is looser than three boards agreeing usually implies. Read the
cross-board match as support that the coupling ratio is a property of
the board layout rather than a bench-specific fluke; the disconnection
argument for *this* board rests on the three-condition invariance
above, on its own.

Declared in `bench.json`, which is gitignored per `host/provenance.py`.
The prior layout was the same cabling as `macos` and `windows-desk` and
not the DSO bench's; whether those benches adopt the new layout is
tracked on issue #32.

## `flash.py` left every board erased here, and the cause is its own last line

This took two wrong diagnoses to reach, and both are kept because the
route matters more than the answer.

**The symptom.** `tools/flash.py` writes, verifies, resets, watches the
native port come up, reports success - and the board is in SAM-BA with
`Boot Flash: false` moments later. Every tool that then opens the console
finds silence and no native port, which reads exactly like firmware that
will not boot.

**Wrong diagnosis 1: "opening the programming port erases the board."**
Committed, documented and pushed before it was tested. The claim was that
Linux has no callout node, that the tty layer raises DTR and RTS in
`tty_port_open()`, and that on the Due those are the 16U2's RESET and
ERASE. Measured afterwards, **all four arms survive**: DTR alone, RTS
alone, both, neither - the board answers `v` every time, and six
consecutive pyserial opens at library defaults answer six times. The
`transport.py` branch it produced was reverted.

**Wrong diagnosis 2: "`-R` in the same bossac invocation races the GPNVM
write."** Tested before writing this time: `-e -w -v -b file -R` against
`-e -w -v -b file` then a separate `-R`, three reps each. **Both set the
bit, 6 of 6.** bossac's arguments were never the problem.

**What it actually is.** `touch_1200()` leaves `/dev/ttyACM0` configured
at 1200 baud, and `restore_115200()` - the function written specifically
to stop the next open re-triggering the 16U2 - is on Linux the open that
triggers it. `os.open()` applies the tty's stored termios, still 1200,
and the kernel drives the modem lines before pyserial can set the speed.
It runs *after* `wait_for_boot()`, so the boot check passes, flash.py
prints success, and the erase lands on the way out.

Measured, with a control:

| arm | after bossac | after the one open |
|---|---|---|
| `restore_115200()` | running (3/3) | **SAM-BA (3/3)** |
| same wait, no open | running (2/2) | **running (2/2)** |

**The fix is at the source**: `touch_1200()` sets the speed back to
115200 on the fd it already holds, so the stored termios is never left at
1200 and the next open is ordinary. Three full `tools/flash.sh` runs end
with the board **running** where they previously ended dead every time.
It is not a platform branch - leaving sane line coding behind is right
everywhere, and it is what `restore_115200`'s own docstring always asked
for.

**What is *not* true**, and was asserted here in an earlier version of
this file: there is no erase-on-open in general. An ordinary console open
is harmless. What is dangerous is exactly one open - the first one after
a 1200-baud touch - and the precise trigger condition inside the 16U2 was
not isolated here.

**The lesson.** `restore_115200`'s docstring already described this
symptom in one sentence - *"presents as the board mysteriously restarting
whenever a tool attaches"* - and it was read only after two mechanisms
had been invented, one of them committed. The cheap readings that would
have ended it: `bossac -i` prints `Boot Flash:` in one line, and the
function's own docstring names the failure. *Ask what state the board was
left in before blaming the transport.*

### Other things that are true and useful

- **Linux has no callout node.** `/dev/ttyACM0` is the only node; there
  is no `cu.*` to prefer. Opening it resets the board over NRSTB, which
  is documented and harmless.
- **A clear GPNVM boot bit imitates dead firmware exactly** - silent
  console, native port that will not enumerate, SAM-BA on every reset.
  Read `bossac -p <native> -i` before diagnosing anything else.
- **`bossac -b 1` is not the spelling.** `-b` takes an optional
  *attached* value, so `-b 1` parses `1` as a stray positional and exits
  "extra arguments found". Use `--boot=1`.
- **`find_all_ports()` returns as soon as the programming port is
  found** and does not wait for the native pair, so a call inside the
  ~1 s re-enumeration window returns `(ttyACM0, None, None)`.

## Byte conservation: Linux is Windows, not macOS

`tools/writepolicy.py`, same design and same arms as the 2026-08-29
macOS and windows-desk runs - four runs per arm per rate, ABBA within
each rate. `records/writepolicy-linux.jsonl`,
`records/writepolicy-linux-rc44-39.jsonl`.

| rate | const | due-sized |
|---|---|---|
| 200,000 sps | 0 B | 0 B |
| 397,959 sps | 0 B | 0 B |
| 600,000 sps | 0 B | 0 B |
| 886,363 sps | 0 B | 0 B |
| 1,000,000 sps | 0 B | 0 B |

**0 B in all 40 runs, both arms, every rate, `under=0` throughout.**

macOS loses 0.605-0.633% at 397,959 and 0.763-0.915% at 600,000 on the
due-sized arm. Linux loses nothing on either arm, which is the Windows
result. So `Feeder.WRITE_SIZE` is confirmed a **macOS-only** workaround
on a third platform, and `tests/helpers.py`'s
`BUFFERING_HOST = sys.platform == "darwin"` is now *measured* for Linux
rather than inferred from `not darwin`. The five tests it skips here are
correctly skipped.

## The WSL2 ambiguity is resolved, and the tunnel was innocent

`CLAUDE.md` flagged this explicitly and said only a native host could
settle it:

> "Linux buffers ahead without discarding" and "usbip supplies the
> elasticity" predict the same numbers, and only a native host separates
> them.

The WSL2 run had **lower** underruns than native Windows at the top of
the ladder - median 0 against 6 at RC 44, 0 against 8 at RC 39 - and that
was read as the tunnel's queue flattering the device, "optimistic, not
pessimistic, which is the worse trap".

Native Linux, no tunnel:

| | RC 44 | RC 39 |
|---|---|---|
| native Windows | 6 | 8 |
| WSL2 via usbip | 0 | 0 |
| **native Linux** | **0** | **0** |

The elasticity is **Linux's own**, not usbip's. The WSL2 underrun
figures were not optimistic after all.

Stated carefully, because this is one bench: it does not prove usbip
contributes nothing, and the kernels differ (7.0.0 native against WSL2's
5.15). What it removes is the *reason to suspect* the tunnel - native
Linux reaches 0 unaided, so no tunnel is needed to explain 0.

Note also that Linux beats native Windows here: Windows conserves bytes
but still underruns 6-8 times at these rates, and Linux does not.

## Suites

| suite | result |
|---|---|
| Track B, board attached | **505 passed, 1 failed, 16 skipped, 1 xfailed** (8:47) |
| GUI (`.venv-gui`, offscreen) | **100 passed** (23 s) |
| Track A, board attached | **502 passed, 5 failed, 17 skipped, 1 xfailed** (8:55), twice - all five are issue #33 downstream, and pass in isolation |

The failure is
`test_control.py::test_stream_stats_says_what_the_console_says[b]` -
`ring_overflow` 292 from the control channel against 332 from the
console. It **passes 3/3 standalone**, so it is context-only, the same
class as the `test_the_fanout_cost_is_recorded_per_frame` failure
documented on macOS. Not a Linux defect.

The xfail is issue #5's gate, drawing +13.5 codes at phase 156, inside
the recorded range.

### Track A's five failures were #33, and there is no separate Linux defect

Recorded here first as five reproducible Linux-only failures, and
separately as a wedge that "did not reproduce". They are one thing.

**All five pass in isolation on a healthy board** - `test_contract`
3 of 3, `test_channels` 11 of 11 - and the earlier "reproduces in
isolation" reading was taken while the board was already wedged, which
made it worthless. In the full suite they fail because the board has
wedged earlier in the run and everything main-loop-served is dark from
that point: the refusal text the harness looks for, the sweep rows, the
stream window.

windows-desk settled the attribution by running all five **by name** on
their bench and passing 7 of 7, which is what made this falsifiable
rather than a suspicion about `drain_console`.

So the entry is: **issue #33**, Track A stops servicing under sustained
host-fed playback.

### #33 characterised from this bench

Feeder self-limits (pyserial blocking writes with a `write_timeout`) and
liveness is PING on the **command** node, which resets nothing - the
console lives on the programming port and closing that drops DTR, which
is NRSTB and looks exactly like a recovery.

**It is a hang, not starvation.**

| step | PING |
|---|---|
| armed, before feed | alive |
| immediately after the flood | dead |
| +10 s, +20 s, +30 s, +60 s idle, console untouched | dead, dead, dead, dead |
| after NRSTB | alive |

Two minutes of complete idle does not clear it. Only a reset does.

**Duration-governed, which confirms windows-desk's bisect on a second
host.**

| dac_hz | bytes at stall | time |
|---|---|---|
| 200,000 | 1,317,888 (2574 x 512) | 5.2 s |
| 397,959 | 2,590,720 (5060 x 512) | 5.2 s |
| 600,000 | 3,890,176 (7598 x 512) | 5.2 s |

Time constant over a 3x rate span, bytes linear in rate, and the byte
count repeats **to the byte** across runs. An earlier version of this
file said "it is not duration alone" on the strength of `--mb` values
read as durations; that is withdrawn.

**The threshold is feed-policy-dependent, and that is probably why the
two benches disagree.** `bench.py`'s paced `design` feeder wedges at
about 2.6 s of data on this host while the unpaced blocking feeder
survives to 5.2 s - same board, same rate, same machine. windows-desk
reads 6.4/8.6 s with the paced feeder. So "the threshold" is a property
of the feeder as much as of the device, and a single number should not
be quoted without saying which feeder produced it.

**The clock starts at the first byte, not at arm.** Arm, wait 3 s, then
feed: stalls after 5.2 s *of feeding*, byte-identical to the no-delay
run.

**It is not a HardFault.** The console was held open *through* the stall
- every earlier read here was taken after an open that resets the board,
so a dump could never have been seen. Zero console bytes across 25 s
spanning the stall, and `fault.cpp` prints `*** HARD FAULT ***` with a
register dump over polled UART before `blink_forever()`.

**Root cause, found and fixed (`a7ef102`).** The playback-status block
writes a record on bulk IN once per `PLAYSTAT_MS` while `play_active()`,
and its comment claimed the write was bounded - "SerialUSB.write returns
short rather than spinning when no bank is free". It is not. On this
core `Serial_::write()` reaches `UDD_Send()`, whose first statement is

    while (TXINI != (UOTGHS->UOTGHS_DEVEPTISR[ep] & TXINI)) {}

an unbounded spin, which `docs/hardware.md` already records from the
same source. `availableForWrite()` cannot serve as the guard either - it
returns the constant `EPX_SIZE - 1` whatever the banks are doing. So a
host that feeds bulk OUT and stops draining bulk **IN** fills both banks
and the main loop spins there until the board is reset. Testing TXINI
first makes it bounded; a dropped record is something the host already
tolerates, because it differences whichever records arrive.

Before: hangs at 1,317,888 B / 5.2 s, 3 of 3. After: 8,030,720 B over
20 s, no stall, 2 of 2, and windows-desk's own reproducer lands on their
Track B control's figures. Track A suite goes from 502 passed / 5 failed
to **506 passed / 1 failed**, the remainder being the documented
`test_awg_ladder_play_only[a-32]`.

### Track B already knew, which is invariant 3 working

`drivers/usb_cdc.c`'s `ep_fifo_write()` carries the guard this bug
needed, written first, on the oracle track:

    /*
     * No spinning. If no bank is free the host is not draining,
     * and blocking here is precisely the failure that wedges the
     * Arduino CDC path.
     */
    if (!(UOTGHS->UOTGHS_DEVEPTISR[ep] & UOTGHS_DEVEPTISR_TXINI))
            break;

Byte for byte what Track A now does, **with the failure mode named in
the comment**. Track B's own playback-status block then says
"usb_cdc_write never spins - it gives up when no bank is free", and
unlike Track A's version of that sentence it is true of its own code.

So the two tracks carried opposite claims about one hazard: Track B's
correct and demonstrated, Track A's asserted and false. The oracle was
right and had been for as long as the file existed - nobody was
comparing the two lines. That is invariant 3 delivering exactly what it
promises, and it is worth knowing that the *comments* diverge as well as
the register programming.

### Why it looked platform-specific, and mostly was not

Worth writing down, because the framing cost time.

**It is not a Linux bug.** windows-desk opened #33 from Windows. This
bench found the *cause*, not the defect.

What genuinely differs between hosts is the **threshold**, and it is set
host-side by how deep the IN direction buffers before the host stops
draining it, plus how the feeder is paced:

- `host/transport.py` requests `RX_BUFFER` of 4 MB on Windows and
  nothing on POSIX, which takes the kernel tty default. A deeper buffer
  stalls later.
- Feed pacing moves it on one host: `bench.py`'s paced feeder wedges at
  about 2.6 s here where an unpaced blocking feeder survives to 5.2 s.

That gives Linux 5.2 s against Windows' 6.4-8.6 s - the same order,
which is what one firmware defect modulated by buffer depth should look
like. **Scheduler differences are not implicated.**

**Why it went undiagnosed everywhere is not platform at all: the failure
destroys its own evidence.** Console, control channel and `GET_LOAD` are
all main-loop-served and die with the loop, so the device goes dark
while still enumerating; and the natural next move - kill the process,
or open the console to look - resets the board and erases the state.
Diagnosis needed an observer that outlives the loop it watches, which is
what the TC-interrupt stall watchdog was: it caught the loop in this
stage with `CFSR` clean. **The missing instrument was the whole problem,
and the platform was incidental.**

**One hypothesis killed, recorded so it is not re-run.** The DPRAM
re-allocation hazard - `usbdma_keepalive()` rewriting EP2/EP3 while the
control channel's EP4-6 sit above them - is **already handled**.
`ep_apply_autosw()` calls `ctlusb_realloc_endpoints()` after its
`DEVEPTCFG` write, and the other two calls in that path (`ep_take`,
`ep_reset_fifo`) write `DEVEPTIDR`/`DEVIDR` and `EPRST` only. The file
knows about the hazard and says so.

Idle endpoint telemetry, for whoever reads this state next:

    # usbdma mode in=0 out=0 rebuilds=0 dtr=0
    # ep2(OUT) CFG=00003066 AUTOSW=0  ep3(IN) CFG=00003166 DEVIMR=00005008

`DEVIMR` bit 14 is `PEP_2`, so the core's interrupt on the sample OUT
endpoint is live at idle - which is what `usbdma_keepalive()` takes away
once playback arms. Whether the core wins it back under flood is the
open measurement.

**The blind spot, and the instrument it wants.** Everything observable
here is main-loop-served, so PING, `GET_LOAD` and the console all go dark
together and nothing can say *why* the loop stopped. The cheap fix is
timer-interrupt telemetry that survives the stall: a TC ISR increments a
counter, `lib/due_shared/src/load.c` already counts main-loop passes,
and the ratio read after recovery proves the loop stopped while
interrupts did not - no live transmission and no printf from an ISR, so
invariant 6 holds. Not built: it is a change to every track.

`rt.py`'s `SCHED_FIFO` path works natively - `sched=fifo:10`, policy
confirmed with `sched_getscheduler`. It had only ever run under WSL2
before. Without an `rtprio` limit it declines cleanly with an accurate
message rather than pretending.

**And declining cleanly is what made it invisible here for weeks.**
`promote()` reports and never raises, which is right - a measurement
must run identically with and without it - so the only difference
between a promoted run and an unpromoted one is a string nothing was
reading. The `limits.d` grant below was in place, `ulimit -r` read 0,
and every timing figure this bench produced was taken unpromoted while
the tier table said it promotes natively.

The cause is that PAM applies a limit **at login**, and a long-lived
session keeps whatever it started with - so installing the file changes
nothing until a new session exists. On an agent bench, where one session
can outlive the change by weeks, that gap is the normal case rather than
the corner.

**So read the limit, do not assume the file.** `ulimit -r` must report
the granted priority, not 0, and `promote()` in a worker thread must
return `sched=fifo:N` - `tests/test_rt_promote.py` holds that note
against `sched_getscheduler` and `sched_getparam`, so a claim the
scheduler did not apply fails rather than passes. Both take seconds and
neither can be answered by looking at `limits.d`.

## Two documented figures reproduce independently

From `s` on a third board-and-host, which is worth more than either
existing bench re-running it:

| Quantity | Recorded | `linux-x1` |
|---|---|---|
| DAC output span | 546-2760 mV | **547-2766 mV** |
| ADC linearity | 171-172 codes / 256 DAC codes | **~172.3** |

## Setting up the next Linux box

`toolchains.json` needs **no new entry**: `bossac`, and apt's binutils
at `/usr/bin` for reading an image into the flash log. Firmware is
built in the container, on the native Docker daemon. What is not in
the docs and was needed here:

1. **`dialout` group.** `/dev/ttyACM*` is `root:dialout 0660`; without it
   every open is `EACCES`. Takes effect at next login (`sg dialout -c`
   bridges the current one).
2. **ModemManager** probes every new `ttyACM` and sends AT commands at
   the board. Ignore ours by VID/PID with `ID_MM_DEVICE_IGNORE=1` on
   2341:003d, 2341:003e and 03eb:6124, rather than disabling the service.
3. **`rtprio` is 0 by default**, so `rt.py` cannot promote. A
   `limits.d` entry fixes it **at next login**, which is a new session
   and not the running one - check `ulimit -r` rather than the file, for
   the reason above.
4. **The bench scope needs a udev rule too.** The Rigol DS1000 series
   (1ab1:0588) is `root:root` on the libusb node and `/dev/usbtmc0`, and
   `scope.py` opens it through libusb, so every open is `Access denied`.
   `SUBSYSTEM=="usb", ATTR{idVendor}=="1ab1", ATTR{idProduct}=="0588",
   MODE="0660", GROUP="plugdev"` fixes the access (reload and trigger
   udev, or replug). The kernel's own `usbtmc` driver then holds the
   interface and the claim fails as `Resource busy`; `UsbTmc` detaches it.
   The DHO804 (1ab1:044d) needs the same rule with its own product id.
5. **The GUI needs a second interpreter.** PySide6 6.9.3 is
   `>=3.9,<3.14` and Ubuntu 26.04 ships only 3.14, which is not in the
   archive as a lower version; brew's `python@3.13` is what this bench
   uses. `requirements-gui.txt` then installs **unchanged** - the pins
   resolve on Linux/3.13 as they do on macOS/3.13 and Windows/3.12.

### Which bossac, and the sequences that boot

Two builds are in use and they are not argument-compatible. Both flash
through the **programming port** (`2341:003d`, the 16U2). `tools/flash.py`
drives both with one chain: the write, then `--boot=1`, then `-R`, three
calls, with `-U` given its value attached (`-Ufalse`), the one spelling
both read. It tries the native SAM-BA node first and the programming port
after it. 1.6.1 takes the native node and 1.9.1 does not, so 1.9.1 fails
that first attempt and succeeds on the second.

| bossac | sequence | notes |
|---|---|---|
| **Arduino 1.6.1-arduino** (Arduino's package index lists its URL and SHA-256) | the 1200-baud touch, then `bossac --port=ttyACM0 -U false -e -w -v -b IMG -R` | writes the boot bit and resets in one call. An image under about 8 KB crashes it (SIGFPE); real images are 40 KB or more |
| **apt `bossa-cli` 1.9.1** | `--arduino-erase -e -w -v IMG`, then `--boot=1`, then `-R`: **three calls** | `--arduino-erase` is its own touch. The boot bit and the reset stay in separate calls, because 1.9.1 sets the bit when it finishes the call and a reset inside that call can land first |

The reset goes over the programming port in both. Check the result the
same way each time: `v` answers on the console, and `2341:003e` is on
the bus. `bossac -i` prints `Boot Flash:` for the first of three GPNVM
bits and says nothing of the other two, so it cannot stand in for that
check.

Measured on `montreal5` (Ubuntu 26.04, apt 1.9.1-3ubuntu6, and
1.6.1-arduino) with the pinned `7ccc732` Track B image and the three
tracks at `f707d23`: each sequence above booted every time it was run.
`dmesg` shows whether a touch fired - `03eb:6124` appears on the native
port - which the touch's own return value does not.

### flash.py's boot-bit failures are explained

All three `Boot Flash: false` boards here came through `tools/flash.py`
- two of them from the Track A upload wrapper of the day, which
delegated to it - and none from a direct bossac run. That is not a
coincidence and not bossac: it is `restore_115200()` erasing the board
after the boot check, as measured above. The fix in `touch_1200()`
removes it.
