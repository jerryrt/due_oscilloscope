# Windows validation

First validation of this project on a host other than macOS, run
2026-08-25 on Windows 11 Pro 26200 against a second, previously unused
Due. Everything below was measured on that machine; nothing is carried
over from the macOS figures.

Two things came out of it. The board behaves the same everywhere, and
**macOS's CDC driver is the cause of two separate open objectives** -
the `close()` wedge and the playback byte loss are one behaviour seen
twice.

## The bench moved, and every figure below belongs to the retired one

Windows development and test happen on this host from 2026-09-12. The
machine everything below was measured on is gone, so a Windows figure in
this document is attributable to a host that no longer exists: re-take
it here rather than carrying it across. The hosts differ in the OS
edition, in the board, and - once this one is provisioned - possibly in
the code generator, which is the axis that decides a measurement.

**The name `windows-desk` carries over, and the machine under it does
not.** `provenance.run_fields()` stamps `bench` onto every row a tool
writes, so two fields have to separate the two machines' rows: `host_os`,
which reads Windows 11 Pro 26200 for the retired one and Windows 10 Home
19045 for this one, and `fw_cc` once a compiler has built firmware here.
A row carrying neither is attributable to the name only. The board is in
a worse position: no record in this tree identifies a board by its
programming port's USB serial, so the Due on this desk cannot be matched
against the retired bench's by any means the repository offers.

| | retired bench | this host |
|---|---|---|
| host | Windows 11 Pro 26200 | Windows 10 Home 19045, `DESKTOP-N9MGNON` |
| board | a second, previously unused Due | programming port serial `1344847493935140A666` |
| native port | both CDC functions, `SER=B-01` | one CDC function and an HID composite |

Windows itself, as found on 2026-09-12, carries `git` and nothing else
this project uses. No interpreter but the Microsoft Store stub, so no
venv; no ARM toolchain, no CMake, no Ninja and no Visual Studio to
bundle them; no `Arduino15` tree, so neither `bossac` nor the core
sources Track A compiles; and no host GNU compiler, so the framer seam
test cannot build and run its harness. `tools/toolchain.py` is what
answers this question afterwards, and it answers it about the build
rather than about `PATH`.

The WSL2 distro on the same host is a different inventory. It runs a
Docker Engine daemon under systemd - not Docker Desktop, which is one
way to get a daemon into WSL and not the only one - and so the pinned
build container and its whole board-free check set run there before
anything Windows-native exists. That is where this bench's software path
lives. It is not where its measurements can live: WSL2 reaches a board
only through `usbipd`, whose error is optimistic (see "WSL2: tier 2, and
what that buys" below), so anything that opens a serial port waits for
the Windows-native steps.

### Restoring it

| step | why this way |
|---|---|
| The build container, in WSL2: `docker login` to the registry, then `docker/run.sh docker/run-ci.sh` | Needs no host toolchain, no host Python and no board, and delivers all three firmware tracks and every board-free check. It is the only place firmware is built. `docs/build-container.md` says what it will not do - flashing and the board tier are among it |
| A real Python, then `.venv` from `requirements-dev.txt` | Windows-native, because this is what opens a port. The board-free tier runs before any build tool exists, which separates a host fault from a toolchain one |
| `.venv-gui` from `requirements-gui.txt`, on an interpreter below 3.14 | PySide6 pins itself there, which is why the front end has its own |
| ARM GNU 14.3.rel1 mingw-w64, unpacked to the path `toolchains.json` already searches | For its binutils: `tools/flash.py` reads each image's compiler and layout with `readelf` and `nm`. Nothing builds firmware on this host |
| `arduino:sam` 1.6.12 | Provides `bossac`, in `AppData/Local/Arduino15`. The Arduino IDE is one way to install it; a standalone `arduino-cli core install arduino:sam@1.6.12` is another, and is what this host used |
| MSYS2, for a host GCC | Optional, and it closes a gap the retired bench had: the framer seam test skipped there for want of a compiler that can run what it builds |
| The three images, copied from the WSL container into `docker/out/` | `measure.flash()` raises and names the container command when one is missing, and refuses one that does not carry this tree's commit - see the route below |

`CLAUDE.md` has what a new bench must expect of `tests/baseline.json`:
it is calibrated against one board, and a timing failure there is a
recalibration to measure and record.

### The board, as found and as it runs now

As found, the board carried an unrelated Arduino sketch: the native port
presented one CDC function and an HID composite with a keyboard and a
mouse collection, and the programming port answered nothing at 115200.
Nothing in this tree presents HID. A board in that state types into
whatever window has focus, so it was reflashed before anything was read
into its silence.

All three tracks now run this project, flashed from Windows-native
Python and each matched to its flash-log row by commit. The native port
presents its two CDC functions. **Its COM numbers move on every
reflash** - enumerate with `host/ports.py` rather than reusing a number.

**The wiring is verified electrically, not by eye**:
`tools/wiring_probe.py`, `records/wiring-verify-windows-desk.jsonl`.
DAC0 reaches A0 and DAC1 reaches A1, and A2 is bare. The probe's own
docstring says why peak-to-peak alone cannot show this - the default
sync square puts full scale on both DAC pins in both layouts - and what
a bare A2 reads instead of nothing.

### A container image onto a Windows-native flash

Every image is built in the pinned container, which runs in WSL2, and
the board is flashed only from Windows. The route between them:

1. In the WSL clone, whose `origin` is this checkout, fetch and check
   out the commit being flashed, then run `docker/run.sh
   docker/build-firmware.sh`. `FW_GIT_REV` follows `HEAD`, so a records
   commit on top moves every hash.
2. Empty this checkout's `docker/out/build/`, `docker/out/build-a/` and
   `docker/out/build-c/`, then copy into them - the `.bin`, the `.elf`
   and `build-env.json` per track. The destination is a copy target and
   not a build directory, so nothing there empties it on its own: when
   an artifact is renamed the old name stays, beside a manifest that no
   longer lists it. `tools/flash.py` refuses an image whose
   `build-env.json` does not hash-match it as a container build, and
   reads the ELF for `cc` and `layout`.
3. Check this checkout out at the same commit, with a clean tree.
   `measure.flash()`, and so the board suite's reflash, passes
   `--require-tree`, which refuses an image stamped with any other
   commit or delta.
4. `tools/flash.py --bin docker/out/build/track_b_bringup.bin --port
   <programming port>`, or let the suite reflash the track it wants;
   then `v` and `provenance.firmware()`.

Plain copies give the files new mtimes, so the stale-image check has
nothing to refuse.

**Two pre-flight guards stand between a leftover and the board, and they
do not cover the same ground.** `check_image_is_tree` compares the
image's stamp against the tree's, so it sees only a leftover built from
a different commit. `check_container_built` asks whether the manifest
beside the image records that exact basename, so it sees one from any
commit - including a copy of the tree's own image under a name the
build no longer produces, which walks straight past the stamp. Emptying
the destination is what stops a leftover being there to refuse at all.

Whether opening a port resets the board is a per-host fact, and on this
host **it does not**: `tools/uptime_reset_probe.py`, three repetitions
at `1b2a2d1` on Track B, uptime climbing through every open of the
control port - `records/issue48-control-open-no-reset-windows-desk.jsonl`.
That is `linux-x1`'s behaviour and the opposite of `mac-bench`'s, so an
experiment here whose arms are separate runs keeps whatever uptime the
board had, and nothing that relies on an open for a fresh board gets
one.


## The headline

| Claim | macOS (design) | Windows | |
|---|---|---|---|
| Playback byte conservation, 200 k - 1.39 M sps | loses 0.45% - 2.25% | **0 B at every rate** | conserved |
| Playback underruns, up to 1,218,750 sps | `under=0` | **`under=0`** | matches |
| Capture continuity, 453,488 sps | gapless, 1.83 MB/s | **gapless, 1.82 MB/s** | matches |
| Loop tone amplitude | 1371 +/- 2 codes | **1370.8** | matches |
| OUT via endpoint DMA | 26.6 MB/s, *byte-perfect withdrawn* | **37.6-37.8 MB/s, 0 B deficit** | higher, and conserved |
| IN via endpoint DMA | 32.0 MB/s (single run) | **29 median, 26.4-34.0 over 9 runs** | no difference worth claiming |
| Duplex, aggregate | 8.55 + 8.40 = 16.95 MB/s | **47.7-48.5 MB/s** | ~2.8x |
| Objective 0c close wedge | ~1 cycle in 3 | **0 in 52 cycles** | does not occur |

## Objective 0c does not reproduce here

The prediction on record was: *if this is macOS's CDC-ACM close path,
the same firmware and the same soak should not wedge on Linux or
Windows.* It held.

| Run | Cycles | Wedges | Worst close |
|---|---|---|---|
| `tools/soak0c_portable.py`, close while playing | 40 | **0** | 0.002 s |
| Close with a write actively in flight | 12 | **0** | 0.002 s |

macOS, same firmware: 9 wedges in 30 cycles with the POSIX reproducer,
6 in 25 with the portable one.

**The clean soak on its own would have been a false pass, and this is
the part worth keeping.** Windows does not survive the backlog - it
never builds one. Measured rather than assumed:

- A 256 KB write returns in **0.193 s**. The DAC drains 256 KB in
  0.218 s at that rate, so `usbser.sys` is pacing the writer at the
  device's consumption rate rather than buffering.
- The device reports `in=261120` of 262,144 written when the call
  returns - about **1 KB outstanding**, against the 55-450 KB macOS
  leaves sitting below the tty layer.
- `close()` then takes **0.000 s**, because there is nothing to dispose
  of.

That is a different condition, not a passing grade on the same one. So
the condition was built deliberately: a slow DAC rate, a 4 MB write from
a writer thread, and `close()` from another thread one second in, while
the write was still blocked. The device counted **`in=430080`** during
that second - 430 KB against 400 KB/s expected, so the write was moving
data at full rate when the close hit it. Twelve cycles, no wedge.

**The mechanism is the same one that prevents the byte loss.** macOS
buffers and then loses; Windows applies backpressure and cannot. 0c and
objectives 0a/0b/0i/0k are two symptoms of one driver behaviour, not two
faults.

## Playback byte conservation

`tools/bench.py --only play --policy design`, using the design's own
feed policy from `host/measure.py` `Feeder`: whole 512-byte packets,
clock-paced against a 20 KB lead. 4 MB per rate.

| RC | sps | deficit | under |
|---|---|---|---|
| 195 | 200,000 | 0 B | 0 |
| 130 | 300,000 | 0 B | 0 |
| 98 | 397,959 | 0 B | 0 |
| 65 | 600,000 | 0 B | 0 |
| 44 | 886,363 | 0 B | 0 |
| 39 | 1,000,000 | 0 B | 0 |
| 32 | 1,218,750 | 0 B | 0 |
| 28 | 1,392,857 | 0 B | 15 (0.4%) |

Only RC 28 underruns, and it is past the 1.383 Msps DACC limit the
design itself states.

**This confirms the mechanism proposed for objective 0i.** RC 44 and
RC 39 run **1.6% slow** here too, by the device's own `runus` - so the
slow converter is real and is a property of the device. But no bytes are
lost at those rates, because Windows never oversupplies. Oversupply plus
shedding is the right diagnosis, and closing the loop on the device's
own consumption is the right fix; Windows simply does it in the driver.
(`docs/usb.md` records 1.58% and 2.35% for these two. The first agrees,
the second does not, and is worth re-deriving.)

## A correction to the IN figure, wrong in two ways

This document first reported IN at **34.14 MB/s** against the design's
32.0, as "+7%". Both halves of that were unsound; the macOS review
caught the first.

**The clock started late.** `t0` was taken after `board.cmd()` had slept
0.4 s and read the console, during which the device was already
streaming into a host buffer megabytes deep. Those bytes counted toward
`total` while their time did not count toward `elapsed`.

The fix is a bounded discard window before the clock starts - and the
first attempt at it is worth recording as a mistake in its own right:
"drain until nothing has arrived for 200 ms" **never terminates during a
flood**, because the device never goes quiet. It hung. A fixed settle
window both empties the backlog and skips the startup transient, and it
terminates whatever the device is doing.

**And one run was never a figure.** With the clock fixed, nine runs give
26.36, 27.46, 27.82, 27.88, 28.96, 28.98, 28.99, 31.79, 34.02 - median
**28.96**, spread **26.4 to 34.0**. The original 34.14 sits at the top of
that distribution. `docs/status.md` already records this counter's
run-to-run spread as 35-59% on macOS, and the same caution simply was
not applied here.

So **IN is not measurably different between the two hosts**, and the +7%
should never have been written. OUT and duplex survive the correction:
OUT is 37.6-37.8 MB/s across runs with 0 B deficit, duplex 47.7-48.5
MB/s aggregate, and both sit far outside the spread.

Same failure as the underrun rate in issue #5 - a number quoted before
the sample was big enough to separate a difference from noise.

## Objective 0h: WRITE_SIZE is a macOS workaround

`Feeder.WRITE_SIZE = 512` is the fix for the macOS byte loss - "whatever
is due, capped at 16 KB" lost 0.45-0.85% above 200 ksps and a constant
512 lost nothing. Whether that is a property of the device, of the
protocol, or of one host's driver was never established. It is the
driver's.

Swept with the project's own `Feeder` through `run_play(drain_s=1.5)`,
four write policies against six rates:

| write policy | deficit, all six rates |
|---|---|
| 512 (current policy) | **0 B** |
| due-sized, capped at 16 KB (the legacy path) | **0 B** |
| 1536 (the size that loses most on macOS) | **0 B** |
| 16384 | **0 B** |

24 runs, not one byte lost. Confirmed at volume on the worst rate on
record: **23.48 MB through the legacy path at RC 39, deficit 0 B.** The
same run loses about 516 KB on macOS.

**The policy still earns its place, for a different reason.** Underruns
depend on write size here even though bytes do not - 16384 B roughly
doubles them against 512 B at every rate:

| RC | sps | under @ 512 | under @ 16384 |
|---|---|---|---|
| 195 | 200,000 | 0 | 3 |
| 98 | 397,959 | 0 | 9 |
| 65 | 600,000 | 0 | 15 |
| 44 | 886,363 | 6 | 20 |
| 39 | 1,000,000 | 10 | 23 |
| 28 | 1,392,857 | 21 | 37 |

Constant 512 remains the right default. The reason written beside it -
byte loss - is a macOS reason; off macOS the reason is ring stability,
and the two should not be confused, because a future host that pages the
first will not necessarily page the second.

## Capture and the full loop

`tools/loop.py`. Capture at 453,488 sps/ch, two channels, 5 s:

```
frames 2240  seq 0..2239 (expected 2240)
seq_gaps 0  dropped 0  bad_crc 0  resyncs 0  inconsistent 0
declared rate 453488 Hz/ch  payload 9.10 MB (1.82 MB/s)
```

Full loop, HOST -> DAC -> jumper -> ADC -> HOST, one channel, three
consecutive runs:

| sps | aggregate amplitude | per-window (40 ms) | spread | outside +/-2 | seq_gaps | under |
|---|---|---|---|---|---|---|
| 453,488 | **1371.2** | 1371.2 - 1371.3 | **0.1 codes** | 0 of 19 | 0 | 0 |
| 200,000 | 1370.7 | 1370.6 - 1370.8 | 0.1 codes | 0 | 0 | 0 |

The design's 1371 +/- 2 in every 40 ms window, met at both rates.

### Two measurement traps this run fell into

Recorded because both produced a confident wrong answer first.

**Underruns must be measured with a prompt stop.** Leaving playback
running while the counters drain adds a tail: the device empties the
ring and then repeats buffers until told to stop, which is a fixed
**~0.46 s** at every rate. That reads as 4% of transitions at 200 ksps
and 24% at 1.39 Msps and is entirely the harness. The tell was that
`under` scaled as 177:570:1339 against rates of 1:3:7 - a constant time,
not a rate-dependent fault. Byte conservation needs the opposite (a
drain, since a prompt stop discards what is in flight), so the two
questions need two runs. `tools/bench.py` now does both.

**Goertzel windows must hold a whole number of tone cycles.** 8192
samples at 453,488 Hz is 18.08 cycles of a 1001 Hz tone; the leftover
fraction leaks differently in every window and produced a +/-5 code
ripple that was the measurement, not the signal.

**And the window must use the tone actually emitted, not the one
requested.** Fixing the window length left a residue - the per-window
level sat ~4 codes under the whole-run aggregate at 453,488 sps while
agreeing exactly at 200,000 - and this document previously recorded that
as possibly ADC track-and-hold settling, open and undemonstrated. It was
neither. `build_waveform` picks a whole-sample period, so the DAC emits
`sps / round(sps / tone)`: exactly 1000.000 Hz at 200,000 sps, but
1001.077 Hz at 453,488, because 453.488 rounds to 453. `run_loop`
computed that correctly and then returned only the stream, so `main()`
analysed at the requested 1000.0 and reintroduced the very leakage the
whole-cycle fix had removed.

Checked against a mathematically perfect 1371-code sine, before touching
the board:

| sps | per_cycle | real tone | at real tone | at requested tone |
|---|---|---|---|---|
| 200,000 | 200 | 1000.000 Hz | 1371.00, 0 of 40 outside +/-2 | same |
| 453,488 | 453 | 1001.077 Hz | 1370.95, 0 of 17 outside | **1366.00-1367.53, 17 of 17 outside** |

On the board after the fix: aggregate 1371.2, windows 1371.2-1371.3,
spread 0.1 codes, none outside +/-2. `host/loopback.py` never had this
because it passes the tone `build_waveform` handed back.

Found by the macOS team reviewing PR #3, and findable only because the
number it was supposed to be had been written down.

## Platform notes

**The native port presents both CDC functions.** Objective 8's transport
enumerates correctly here: `COM11` at interface `.0` (samples) and
`COM12` at `.2` (commands), both reporting `SER=B-01`. This is the first
time that has been seen anywhere but macOS.

**pyserial does not surface `MI_00` on Windows.** Win32's `DeviceID`
carries it, but pyserial's `hwid` reads
`USB VID:PID=2341:003E SER=B-01 LOCATION=1-5:x.0`. The `is_sample()`
check in `tools/soak0c_portable.py` therefore matches nothing and falls
through to the location sort, which happens to order `.0` before `.2`.
Correct by luck. `tools/bench.py` sorts on `LOCATION` deliberately.

**With blank flash, SAM-BA appears on the native port.** The programming
port is the wrong place to look after an erase: the SAM3X boots ROM
SAM-BA, which enumerates as `03EB:6124` on native USB rather than
through the 16U2, and `bossac --port=COM7` reports "No device found" on a
board sitting in the bootloader waiting. `tools/flash.py` now detects
SAM-BA first and flashes it with `-U true`.

**Real-time promotion changes nothing.** `host/rt.py` is Mach-specific,
so every figure here was measured on an ordinary thread. Raising the
process to `HIGH_PRIORITY_CLASS`, the thread to
`THREAD_PRIORITY_TIME_CRITICAL` and the timer to 1 ms leaves the
underrun counts unchanged within noise. Worth stating carefully: the
first attempt at this experiment used ctypes without `argtypes`, the
calls silently failed, and it read as "priority made no difference" -
the same conclusion, reached invalidly. `restype`/`argtypes` on
`GetCurrentProcess`/`SetPriorityClass` are not optional; a 64-bit HANDLE
truncates to `c_int` without them.

## Porting host/ to the seam, and the two bugs it exposed

`host/` was POSIX-only: raw termios, `os.read`/`os.write` on a bare fd,
and `select.select` to wait on the sample and console ports together.
All of that now sits behind `host/transport.py`, so `measure.py`, the
daemon, the front end and `tests/` are written once and run everywhere.
`host/rt.py` gained the Windows and Linux promotions beside the Mach
one.

The POSIX backend is the original code **moved, not rewritten**. This
project's measured history depends on exact write semantics - "a
constant 512 bytes per write()" is the macOS byte-loss fix, and "one
blocking write" is part of objective 0c's condition - so a rewrite that
merely looked equivalent would invalidate every figure taken there.

Porting it found two real defects. Neither is Windows-specific; macOS
was hiding both.

### The settle window overran the device's ADC ring

`run_loop()` issued the `L` command and then **slept 0.2 s without
reading**. The device starts capturing the moment it takes the command,
and its ADC ring is four 4 KB buffers - 16 KB, or 20 ms at 800 KB/s. So
the host spent ten ring-fulls not reading, and the device dropped frames
it had already numbered.

Measured before: `overrun_count` 33-35 per run and a lost frame in three
runs out of four. After draining during the settle instead of sleeping
blind: **0 lost frames in four runs, overrun 0-10**, and playback still
byte-exact.

macOS never showed it because its CDC driver buffers 55-450 KB below the
tty layer and absorbed the burst. **The device was overrunning there
too** - the host just never saw the consequence. This is a real fix for
both platforms.

The settle itself has to stay. Removing it entirely starts the feed
before the device has armed playback, and the device then receives 6-20
KB less than the host sent - a byte-conservation failure, and far worse
than the overrun it was meant to cure. Measured, not assumed.

Frames read during the settle are deliberately discarded, so a run's
first analysed sequence number is no longer zero. `settle_frames`
records how many, because "starts near zero" is how a stale capture is
caught and that check has to tell the two apart.

### Windows gives a COM port 4 KB of receive buffer

At the full in-spec capture rate of 1.82 MB/s, 4096 bytes is **2.2 ms**
of headroom; the measured worst case between reads is 5.4-7.6 ms. The
port now asks for 4 MB.

And `wait_any` **drains as it polls** rather than asking `in_waiting`
and sleeping. Polling does not empty the driver buffer; only reading
does. Asking while a writer thread holds the GIL lets the buffer back
up, the device's bulk IN stops being consumed, and the ADC ring overruns
on the board - a host-side stall that arrives looking like a device
fault, with the device's own overrun counter as the only clue. That
change alone took `overrun_count` from 33-204 to a steady 33-35 before
the settle fix took it to 0-10.

### A test that pinned one OS's naming

`test_native_port_offers_both_functions` asserted the two CDC functions
report interfaces `(1, 3)`. On Windows they report `(0, 2)`, and both
are right: a CDC-ACM function spans **two** interfaces, a Communications
one carrying the notification endpoint and a Data one carrying bulk.
macOS's IOKit names the data interface because the BSD callout node
hangs off it; Windows' `usbser` names the comm interface because it
binds the function there. The test now asserts the structure the
contract actually specifies - samples first, commands one whole function
later - instead of one host's choice of which half to name.

## Toolchain

Everything Track B needs was already on the machine; nothing was
downloaded. Locations resolve from `toolchains.json` with no
`toolchains.local.json` - see `docs/toolchain.md`.

| Component | Version |
|---|---|
| `arm-none-eabi-gcc` | 14.3.Rel1 (ARM, mingw-w64) |
| `cmake` / `ninja` | 3.31.6, bundled with Visual Studio 2022 |
| `bossac` | 1.6.1-arduino |
| `arduino-cli` | bundled in Arduino IDE 2.x |

Track B builds clean: 19/19 objects, no warnings under `-Wall -Wextra`,
27,868 B text / 116 B data / 73,020 B bss.

## What runs here now

After the transport port, the project's own tooling runs on Windows -
not just the pyserial harnesses written for the first pass.

| | Result |
|---|---|
| `host/ports.py` | control COM7, native COM11, command COM12, ordered by interface |
| `host/receive.py` | 1783 frames, 0 CRC bad, 0 seq gaps, 1.825 MB/s; A1 flat at 2053-2062 |
| `host/loopback.py` | A0 1371.9 codes, A1 0.7 codes |
| `host/daemon`, `--fake` and against the board | runs; the socket is TCP, so nothing there was POSIX-bound |
| `tests/`, no hardware | 96 passed |
| `tests/ --track=b -m smoke` | 108 passed, 2 skipped |

`loopback.py`'s own per-window series oscillates 1364.3 <-> 1376.9 in a
regular beat, which is objective 0f's sampling beat and not a property
of this host - the project's own tool shows it too.

## Track A on Windows

First run of the oracle on this platform. It builds (63,612 bytes),
flashes, and reports itself:

```
# id: track=A fw=0.1.0 ctlver=0 framever=3 mck=78000000 adcclk=19500000 ...
```

`ctlver=0` was correct of that image, which predates Track A's control
channel: the native port presented one CDC function, so
`find_all_ports()` returned no command node. Track A reports `ctlver=4`
and presents both functions now, so a run of this section repeated
today reads differently - see `docs/shared-source.md`.

| Suite | Result |
|---|---|
| `--track=a -m smoke` | **89 passed, 21 skipped, 0 failed** |
| `--track=a` (full) | **198 passed, 19 failed, 24 skipped** (10m51) |

The 19 failures are the same three classes as Track B's 11, and nothing
new:

- **~10 assert a byte deficit exists** (`assert 0 > 0`, `assert 0 > 20`,
  "the loop never retuned"). Track A conserves bytes on Windows too, so
  the closed-loop tests have no oversupply to correct.
- **~6 are missing instrumentation** (`assert None`) - the carrier and
  rate-trace tests need what objective 1c says Track A does not have.
- **The rest are underrun thresholds** at the top rates.

**`arduino-cli upload` cannot flash a Due on Windows.** The sam core's
recipe does the 1200-baud touch and then points bossac at the
programming port with `-U false`. That works on macOS, where ROM SAM-BA
answers through the 16U2's UART; here the erased chip brings SAM-BA up
on the *native* port as `03EB:6124`, so bossac reports "No device found
on COM7" **having already erased the board**. Measured: it wiped Track B
and left nothing behind. The fix was to route the upload through
`tools/flash.py`, which knows where SAM-BA is and which board it belongs
to, rather than letting arduino-cli flash; `measure.flash(track="a")` is
that route.

One test was skipped rather than fixed:
`test_playback_counters_describe_one_run_not_several` reads its identity
off the `O` occupancy line, and Track A has no `O`. That is objective 1c
and not a defect, so it skips with that reason - the same way the
control-channel and load-monitor tests already do.

## WSL2: tier 2, and what that buys

Run under WSL2 Ubuntu 24.04, kernel 5.15.153.1-microsoft-standard-WSL2,
Python 3.12.3. **No board was attached.** WSL2 is tier 2 for the software
path only; native Linux is tier 1 *deferred* and has never run at all.
See CLAUDE.md's tier table for why the two are not the same claim.

### What it established

| | Result |
|---|---|
| `transport` backend selection | `_PosixPort`, `WINDOWS=False` |
| `rt.promote()` unprivileged | reached `SCHED_FIFO`, refused for want of privilege, degraded correctly |
| `rt.promote()` privileged | **`sched=fifo:10`**, `sched_getscheduler` returns 1, priority 10 |
| `ports.usb_interfaces()` / `native_nodes()` | `{}` / `[]` with no devices - no crash |
| `toolchains.json` under WSL2 | resolved `cmake` at `/usr/bin`; the rest absent, as expected |
| daemon suite | **47 passed in 44 s** after the `accept()` fix, from 1 failed in 188 s |

Two of those are worth more than the rest. The privileged `SCHED_FIFO`
run is the first execution of that path **anywhere** - it is where a
`NameError` had been found by inspection rather than by running, on
exactly the branch meant to degrade gracefully. And the `accept()` bug
was found here and nowhere else, because it needs a kernel whose
`close()` does not wake a blocked `accept()`.

### What it cannot establish, and why

WSL2 has no native USB passthrough. A device reaches it only through
`usbipd-win`, which detaches the device on the Windows side and tunnels
every URB over TCP to `vhci-hcd` in the VM:

```
native Linux    app -> cdc_acm -> usbcore -> xHCI -> wire
WSL2 + usbipd   app -> cdc_acm -> usbcore -> vhci-hcd -> TCP
                    -> usbipd-win -> Windows USB stack -> xHCI -> wire
```

`cdc_acm` is the real driver and you get a real `/dev/ttyACM0`. What is
not real is everything under it - and it is exactly the layer this
project measures:

- **Buffering and backpressure.** This document's central finding is
  "macOS buffers 55-450 KB and discards; Windows applies backpressure".
  usbip inserts a further queue between `cdc_acm` and the wire.
- **Throughput.** URBs serialise over one TCP connection, so the 26-48
  MB/s figures here would measure usbip's ceiling and not the device's.
- **Underruns and ring occupancy.** Completion timing crosses two
  schedulers and a socket.
- **Objective 0c.** "Does `close()` hang on outstanding write URBs" would
  be testing `vhci`'s URB cancellation rather than native `cdc_acm` and
  xHCI.

So through usbip: port discovery, frame parsing, header CRC, sequence
continuity, command round-trips and the whole board-free suite are worth
running. **No throughput, underrun, byte-margin or `close()` figure taken
that way is a Linux figure.**

**The trap, named so it cannot be walked into quietly.** A usbip-induced
dropout looks exactly like a device fault. Most of the last several
sessions went into proving the firmware innocent of a host defect;
introducing a tunnel that manufactures the same symptoms is worth doing
only with that written down first.

### Measured, and the prediction above was wrong

The four bullets above were reasoned from the architecture. The
experiment was then run - `usbipd-win` 5.3.0, both Due devices bound and
attached to WSL2, the same `tools/bench.py` against the same board,
minutes apart - and **it refutes most of them.**

`vhci_hcd` and `cdc_acm` bind exactly as described, `/dev/ttyACM0/1/2`
appear, and `host/ports.py` discovers and orders all three unaided.
pyserial reports interface numbers in `location` here (`1-2:1.0`,
`1-2:1.2`), unlike macOS.

| Measurement | Windows native | WSL2 via usbip |
|---|---|---|
| out-dma | 37.30-37.91 MB/s, 0 B deficit | **37.25 MB/s, 0 B deficit** |
| in-dma | 30.24 / 31.94 / 32.98 MB/s | **30.26 / 32.19 / 32.48 MB/s** |
| play RC 65 conservation | 0 B, `under=0` | **0 B, `under=0`** |
| play, deficit at RC 44/39/32/28 | 0 B | **0 B at every rate** |

**Throughput is not degraded.** The claim that URBs serialising over one
TCP connection would cap throughput is simply false at these rates - the
two hosts are indistinguishable on both directions.

**Byte conservation holds.** 0 B at every rate tested.

And the underruns go the *other* way. Five runs per rate, matching the
Windows sample so a single run is not compared against a five-run median:

| RC | sps | Windows native | WSL2 via usbip |
|---|---|---|---|
| 44 | 886,363 | 6,5,7,6,7 - median **6** | 0,0,0,0,0 - median **0** |
| 39 | 1,000,000 | 7,12,6,9,8 - median **8** | 0,4,0,0,0 - median **0** |
| 28 | 1,392,857 | ~21-23 | 4,55,0,4,5 - median **4** |

### So the real risk is the opposite of the one predicted

The warning above was that usbip would manufacture symptoms that look
like device faults. It does not. What it does is **flatter the host**:
the tunnel is itself another queue in front of the device, and a queue is
exactly what the playback ring wants. Windows' `usbser.sys` applies
backpressure and gives the ring no elastic store beyond its own 32 KB;
add a TCP queue and the ring stops running dry.

Which means the numbers are still not Linux numbers - **but for the
opposite reason.** They are not pessimistic, they are optimistic, and
the confound cannot be resolved here: "Linux buffers ahead without
discarding" and "usbip's queue supplies the elasticity" predict the same
result and only a native host can separate them. If the first is true,
Linux is the best of the three platforms for this workload. That is worth
knowing and is not yet known.

**One real defect, and it is stability not fidelity.** The tunnel dropped
twice unprompted - `vhci_hcd: connection closed`, then `stop threads`,
`release socket`, `disconnect device`, and Windows put the device back
from `Attached` to `Shared`. Both times needed a manual re-attach. It is
not a board reset: opening and closing both the console and the native
port deliberately did not reproduce it.

So WSL2 stays tier 2, and the reason in the tier table stands - just not
the reasoning that was written under it. A usbip figure is not a Linux
figure. It is now known to be optimistic rather than pessimistic, and
that is a worse trap, not a better one: a host that looks good through a
tunnel invites the conclusion that it is good.

## What was not measured

- **Native Linux**, at the time of this run: no Linux machine had a
  board on it, and the POSIX backend and the `SCHED_FIFO` path were
  exercised only under WSL2, whose USB results carry nothing. `linux-x1`
  has had a board since 2026-08-29 and is tier 1; `docs/linux.md` is
  that bench, and a WSL2 pass still does not stand in for a native one.
- **macOS after the port.** The POSIX backend is the original code
  moved, not rewritten, but no Mac has run it since. That is the one
  thing the review of this branch most needs.
- **Track A on Windows.** Only Track B was built and flashed.
- **The second channel pair.** DAC1 -> A1 is objective 3; the loop was
  validated on one channel, which is what the waveform targets.
- **The Qt front end.** Needs its own venv and PySide6; not installed
  here. `tests/test_gui.py` skips for that reason, not a platform one.
- **Long soaks.** The longest run was 5 s. Nothing here says anything
  about thermal drift or hour-scale stability.
- One board, one machine, one USB topology.
