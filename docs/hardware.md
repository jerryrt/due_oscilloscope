# Hardware Reference

Target: **Arduino Due**, Atmel/Microchip **SAM3X8E**, ARM Cortex-M3
rated 84 MHz — **run at MCK 90 MHz in this project, out of specification**
(MCK 78 MHz, in spec, is a build option; see "Operating point" below).

Figures marked *(verified)* were read from this development host or are
unambiguous. Figures marked *(check)* need confirmation against the
SAM3X8E datasheet before code depends on them.

## CAD reference for the owner's board

Use the **[V03 KiCad PCB](../hardware/reference/arduino-due/v03/Arduino-DUE-V03.kicad_pcb)**
for the Due discussed in this build. On 2026-11-01 the owner reported
DUE R3 silkscreen, an AMS1117 regulator, a separate inductor and six-pin
IC2, with no IC5 found. V03 has the corresponding six-pin LM2734Y IC2
and separate L4; V02g uses an MPM3610 at IC5. V03 specifies NCP1117 at
IC4, so AMS1117 is a reported substitution. The observations support the
power-layout match, not full electrical or dimensional equivalence.

The [reference index](../hardware/reference/arduino-due/README.md) records
the observations and paths. V02g is retained under `v02g/` for comparison;
these observations do not relabel the other benches' boards or historical
measurements. Both native PCBs have embedded 2D footprints. V03 now has
119 individually assigned component bodies: 18 from the supplied STEP
assembly, 91 standard KiCad package bodies and 10 simplified special parts.
The assembly board size and six mounting-hole centers match its source;
the initial 18-model preview passed the owner's first visual inspection.
The expanded population has not yet been inspected by the owner. This is
a mechanical visualization, not physical fit qualification;
the [model record](../hardware/reference/arduino-due/models/README.md) lists
sources, approximations and the ten items left bare (fiducials and NM
parts, including BR1). V02g has no 3D assignments.

## Core

| Item | Value |
|---|---|
| Core | Cortex-M3, 84 MHz, **no FPU**, **no data cache** |
| Flash | 512 KB |
| SRAM | 96 KB, split 64 KB + 32 KB across two banks |
| NVIC priority bits | 4 (16 levels) *(check)* |
| Logic level | 3.3 V — **not 5 V tolerant** |

No data cache is a genuine simplification: DMA buffers need no cache
maintenance, unlike Cortex-M7 parts such as the SAME70.

### Code runs from flash, and what that costs is measured

There is no copy-to-RAM step and there could not be one: 512 KB of flash
against 96 KB of SRAM, of which the capture ring already takes a whole
32 KB bank. Execute-in-place is the only option at this size, as it is
on essentially every Cortex-M part.

`SystemInit` sets **4 flash wait states** for MCK 78 MHz. Two mitigations
are on and the register readback proves it rather than the datasheet:
`fmr0=00000400` has **SCOD clear**, so the *sequential code
optimization* is enabled, and **FAM clear**, so the controller is in
**128-bit access mode**. Wait states are therefore paid per stalling
flash access, not per instruction.

`Q` prices this directly, in ns per call, counterbalanced 4,5,6,6,5,4 in
one session with the first visit to each wait state dropped by index:

| | FWS 4 | slope per wait state | in MCK cycles |
|---|---|---|---|
| empty loop | 38 ns | **0.0 ns** | **0** |
| `millis()` | 333 | 51.5 | 4 |
| `micros()` | 933 | 77.0 | 6 |
| `stream_service()` | 1,436 | 147.5 | ~11.5 |
| `ctl_service()` | 2,372 | 244.0 | 19 |

**Every slope is a whole number of MCK cycles**, and the cost is linear
in FWS to within 0.5 ns for 11 of the 13 rows - so a wait state buys
exactly one cycle on each flash access that leaves the sequential path.
A function's slope counts those accesses: 19 for `ctl_service()`, 4 for
`millis()`.

**The empty loop is the evidence that the optimization works.** It costs
the same 38 ns at FWS 4, 5 and 6. If every fetch paid wait states, a
tight loop would slow down with them; it does not notice them at all.

**But the cost on real code is not small.** Extrapolating the measured
slope to a hypothetical zero-wait-state fetch - which is outside the
range the part permits, so it is an extrapolation and not a reading -
wait states are **27% to 62%** of these functions' time at FWS 4.

**None of it reaches the sample path**, which is what invariant 1 is
for: the PDC writes the buffer and USB DMA reads it, the ADC handler
sets a flag and returns, and the 0.95 us conversion cadence is about 74
MCK cycles of headroom against a handler that does nothing. Flash speed
sets the main loop's pass rate, not the throughput.

What it does reach is issue #5 - `docs/awg.md` attributes the DAC
displacement to instruction fetch timing, and the same 4-to-6 change
that leaves the empty loop untouched moves that artifact by **10.9x**.

`records/fws-cost-linux-x1.jsonl`, `linux-x1`, Track B at `1b2a2d1`.

## USB ports

Both ports are exposed and serve different roles. Verified on this host:

| | Programming port | Native port |
|---|---|---|
| Device path (example; moves with cables) | `/dev/cu.usbmodem14201` | `/dev/cu.usbmodemB_011` |
| USB ID | `2341:003d` | `2341:003e` |
| Bridge | ATmega16U2 | SAM3X UOTGHS (on-die) |
| `Device Speed` | 1 = Full Speed *(verified)* | **2 = High Speed** *(verified)* |
| `bcdUSB` | 0x0110 *(verified)* | **0x0200** *(verified)* |
| `bMaxPacketSize0` | 8 *(verified)* | 64 *(verified)* |
| Interfaces | class 2 + class 10 (CDC-ACM) | class 2 + class 10 (CDC-ACM) *(verified)* |
| Role in this project | Flashing, printf debug | Sample data streaming |

The native port **already enumerates at High Speed**. There is no switch
to enable; the Arduino core does not force Full Speed. Any throughput
shortfall lives in the CDC-ACM stack above the PHY, not in the PHY.

Device paths are enumeration-dependent and change whenever a cable
moves; discover them with `python3 host/ports.py`. The programming port
has a serial number (`1344A47403035101C8E8`) and can be matched on it.
The Arduino core's native port reports no serial; Track B's bare-metal
stack reports `B-01`, which is why its node enumerates as
`usbmodemB_011`.

Always use `/dev/cu.*`, never `/dev/tty.*`, for host-side serial clients
on macOS. The native port ignores baud rate entirely (CDC).

**Linux has no callout node**, so `/dev/ttyACM0` is the only node and
there is no `cu.*` to prefer. Opening it asserts DTR and RTS, and on
the Due that is the documented NRSTB reset. It is **not** an erase:
measured on `linux-x1` with DTR alone, RTS alone and both, the board
survives every arm and answers `v`. A Linux bench that keeps landing
in SAM-BA has a boot-bit problem, not a modem-line problem - see
`docs/linux.md`.

### CDC endpoint configuration *(verified from core source)*

Read from `arduino:sam@1.6.12`. The endpoints are **already optimally
sized and banked**; there is no gain available from reconfiguring them.

| Item | Value | Source |
|---|---|---|
| `EPX_SIZE` | **512** | `system/libsam/include/uotghs_device.h:37` |
| `EP0_SIZE` | 64 | `uotghs_device.h:36` |
| Bulk IN / OUT packet size | **512 bytes** | `EP_TYPE_BULK_IN/OUT`, `uotghs_device.h` |
| Bulk IN / OUT banking | **2 banks** (double-buffered) | `UOTGHS_DEVEPTCFG_EPBK_2_BANK` |
| Descriptor (HS config) | 512 | `CDC.cpp:75-76`, `_cdcInterface` |
| Descriptor (other-speed) | 64 | `CDC.cpp:92-93`, `_cdcOtherInterface` |

The 64-byte figures belong to `_cdcOtherInterface`, the
`other_speed_configuration` descriptor reported for the Full-Speed
fallback. The active High-Speed configuration uses 512 throughout.

### The Arduino CDC path does not use DMA *(verified)*

`UDD_Send()` in `system/libsam/source/uotghs_device.c` spins on `TXINI`
and then copies into the endpoint FIFO **one byte at a time**:

```c
while (UOTGHS_DEVEPTISR_TXINI != (UOTGHS->UOTGHS_DEVEPTISR[ep] & ...)) {}
for (i = 0, ptr_dest += ul_send_fifo_ptr[ep]; i < len; ++i)
        *ptr_dest++ = *ptr_src++;
```

The only references to the UOTGHS DMA registers in the whole core are two
lines in `USBCore.cpp` that zero `UOTGHS_DEVDMACONTROL`. **The built-in
USB DMA is never used.**

Consequence: `SerialUSB` makes the CPU touch every sample byte, with a
blocking spin-wait per packet. That is incompatible with this project's
zero-copy invariant, so the Track B data path must drive UOTGHS DMA
directly rather than build on the core's CDC. See `docs/architecture.md`.

## ADC

| Item | Value |
|---|---|
| Resolution | 12-bit |
| Converters | **One**, behind a 16:1 input multiplexer |
| Channels on Due headers | 12 (A0–A11) |
| Aggregate rate | **976,744 sps at MCK 84; ~907 ksps at the MCK 78 operating point** *(measured, see below)* |
| Max ADC clock | **20 MHz** *(datasheet Table 46-28)* |
| Input range | 0 V to ADVREF (3.3 V). No negative, no overvoltage |

```
ADCClock = MCK / ((PRESCAL + 1) x 2)
PRESCAL = 1  ->  84 MHz / 4 = 21 MHz     (ABOVE the 20 MHz datasheet max)
```

### Measured ceiling *(this board)*

Swept the TC compare value with two channels enabled, counting completed
PDC buffers against a synchronised microsecond window:

| TC RC | Trigger Hz | Aggregate sps | Ratio |
|---|---|---|---|
| 88 | 477,272 | 954,544 | 1.000 |
| 87 | 482,758 | 965,516 | 1.000 |
| **86** | **488,372** | **976,744** | **1.000** |
| 85 | 494,117 | 988,234 | **0.500** |
| 84 | 500,000 | 1,000,000 | **0.500** |

**Maximum aggregate is 976,744 sps**, not the nominal 1 Msps - about
2.3% short. Per conversion that is 1.024 us, or ~21.5 ADC clocks at
21 MHz, against the ~20 usually quoted.

Settings used: `PRESCAL=1`, `TRACKTIM=0`, `SETTLING=0`, `TRANSFER=1`.
Relaxing tracking to suppress crosstalk lowers this further.

### Operating point: MCK 90 MHz by default, 78 MHz in spec

The project runs the master clock at **90 MHz**, which is out of
specification twice over: the ADC clock is 22.5 MHz against a 20 MHz
datasheet limit, and the core is 7% over its 84 MHz rating (flash at 4
wait states is rated for 90 MHz only at VDDCORE 1.8 V). It ran at 78 MHz,
in spec, until the loop-mode overruns were traced to the USB DMA burst
length and not to the clock (`docs/status.md`). Measured at 90 MHz:

| Quantity | MCK 78 (old reference) | **MCK 90** |
|---|---|---|
| One channel, floor | RC 44, 886,363 sps | RC 44, 1,022,727 sps (RC 43 refused) |
| Two channels, floor | RC 86, 453,488 per channel | RC 86, 523,255 per channel (RC 85 refused) |
| One channel, 1 Msps | - | RC 45, 150 s, 0 gaps, 0 CRC errors *(session log only, no record; check)* |
| DC noise | 0.87 codes, 10.40 bits | 0.80 codes, 10.53 bits *(one session, no record; check)* |

The floors sit at the same RC because the TC and the ADC both scale
with MCK. **Not yet measured at 90 MHz:** crosstalk and settling,
the issue #5 displacement, and runs past 150 s *(check)*. Nothing here
says the silicon holds the margin across temperature or supply; that is
what out of specification means. `-DFIRMWARE_MCK_HZ=78000000` builds the
in-spec image, and the host then needs `DUE_MCK_HZ=78000000`. The text
below is the 78 MHz analysis and its figures stand for that image.

**78 MHz is nominal, and it has now been measured.** Everything below
this paragraph, every rate the board reports, and the `mck=78000000`
field in the identity line are *register-derived*: what the PLL and
prescaler settings should produce, never what the crystal does. Issue
#52 built the instrument - the board counts USB start-of-frame markers
against its own clock and reports `mck_meas_hz` in the telemetry
heartbeat, on all three tracks - and measured it on three benches with
unrelated crystals:

| bench | board vs UTC | that bench's host controller |
|---|---|---|
| `windows-desk` | **-5.13 +/- 0.33 ppm** | -18.80 +/- 0.23 |
| `linux-x1` | **-9.79 ppm** (chrony-disciplined, authoritative) | -1.99 |
| `mac-bench` | retired as a source - `timed` applies a constant correction and the probe was not atomic | - |

So MCK is 78 MHz to within about 10 ppm, the boards agree with each
other to about 4 ppm, and **the large number anyone reads off a
device-versus-host ratio is mostly their own USB controller**, which
differ by 17.5 ppm between these two. A ratio taken against one host is
not a measurement of the board.

**The nominal stays, everywhere a divisor is computed.** A ppm-level
error cannot be corrected by changing the divisor - the divisor is an
integer - and the firmware reports its sample rate as
`(SystemCoreClock / 2) / RC`, integer arithmetic on the nominal. So any
host that turns a rate into an RC, or an RC back into the board's
reported rate, must use the same nominal or the round-trip breaks. **RC
is the board's real unit and the measured cliffs sit at a fixed RC
whatever MCK is.**

What changed instead is that the board no longer *asserts* an exact
figure it has never checked: the rate-sweep header prints `MCK 78000000
Hz nominal`, and the identity line's `mck` field is documented as
nominal at its single home in `lib/due_shared/src/console.c`. The field
name itself is wire contract and cannot carry the label.

**Reporting measured rates to a user was considered and deliberately not
built** (owner's decision, 2026-09-01). It would make every reported
frequency a per-board, per-session *reading* rather than a constant, and
at ~10 ppm the error is about 3 Hz on a 300 kHz sample rate - far below
what this instrument resolves. It also depends on whether the clock
drifts with temperature, which is issue #18's question. Revisit it
there, not here.

**At 90 MHz, two boards on `linux-x1`, 2026-12-12** (Track B,
`a8e20973`). Rate error is a property of the 12 MHz crystal, so it does
not depend on the MCK chosen. `tools/clock_stability.py`,
`records/clock-stability-linux-x1.jsonl`:

| quantity | dut1 | dut2 |
|---|---|---|
| against UTC, mean of 15.9 days' uptime | **-7.1 +/- 0.2 ppm** | **-10.3 +/- 0.2 ppm** |
| against UTC, 8-minute runs (the host drifts, see below) | -4.0 to -5.1 | -7.2 to -8.2 |

The long figures divide uptime by the time since the USB re-enumeration
at boot in the kernel log; the uncertainty is when in that half second
the board started. dut2 against dut1, by a tone from one board's DAC
sampled by the other's ADC:

| averaging time | dut2 against dut1, settled run | the method's floor |
|---|---|---|
| 1.1 s | 1.5 ppb (upper limit) | 0.50 ppb |
| 9 s | 0.68 ppb | 0.20 ppb |
| 18 s | 0.56 ppb | 0.08 ppb |
| 146 s | 1.7 ppb | 0.01 ppb |

Allan deviation, both crystals together. The difference read -3.126,
-3.133 and -3.151 ppm in three runs within 40 minutes, against -3.200
over the 15.9 days. Starting a capture on an idle pair moves it by about
0.035 ppm over some four minutes.

**Two and a half hours, the same evening** (`69736a66`, five half-hour
captures a few seconds apart, the first dropped by index; stopped early
by choice, `tools/clock_stability.py night`):

| quantity | four captures |
|---|---|
| dut2 against dut1 | **-3.131 ppm**, spread 0.014 ppm |
| Allan deviation, 18 s | 0.50 to 0.70 ppb |
| Allan deviation, 146 s | 1.4 to 2.4 ppb |
| Allan deviation, 585 s | 2.2 to 5.5 ppb, from three stretches a capture |

Averaging helps up to about 10 to 20 s and then the slow drift takes
over. The first capture moved from -3.096 to -3.132 ppm over its half
hour and the later ones show no such start, so the shift belongs to an
idle pair beginning to stream. A half hour's figure against UTC is
chrony's error, not the board's: dut1 read -7.0 to -10.2 ppm and dut2
moved with it, and the four joined end to end read -8.2 and -11.4. Use
the 15.9-day figures.

**A host clock is not a ppm reference for minutes.** Both boards' rates
against the laptop moved together by 1 ppm between runs while their
difference moved 0.02, so what moved is common to both: most likely the
laptop's own crystal, warming under load. That cause is not proven - a
load step inside one run did not show. Quote an absolute error from days,
or against a better reference. The chip's temperature stayed within a
degree throughout, so **nothing here measures temperature dependence.**

The V03 bill of materials names the 12 MHz part `KX-7 20pF`, the
ordinary commodity family. Its maker's sheet (Geyer, 2009) gives +/-30
ppm at 25 C as standard and +/-10 to +/-50 to order, a further +/-50 ppm
over -20 to +70 C, and +/-5 ppm of ageing in the first year. Both boards
sit well inside the standard grade; two samples cannot show which grade
was fitted, nor that the part is Geyer's.

The crystal and Table 46-22 leave very little choice. `FIN` must be
8-16 MHz, so with a 12 MHz crystal `DIVA` can only be 1, making
`PLLA = 12 MHz x (MULA+1)` a multiple of 12 within 96-192 MHz. With the
master clock prescaler at /2, MCK is therefore a multiple of 6:

| MULA | PLLA | MCK | ADC clk (/4) | Verdict |
|---|---|---|---|---|
| 12 | 156 MHz | **78** | **19.5 MHz** | **in spec** |
| 13 | 168 MHz | 84 | 21.0 MHz | 5% over |
| 14 | 180 MHz | 90 | 22.5 MHz | 12.5% over, MCK over rated 84 |

80 MHz, which would give exactly 20.0 MHz, is unreachable: it needs
`DIVA = 3` and an `FIN` of 4 MHz, below the 8 MHz minimum.

### What the in-spec clock costs, measured

| Quantity | MCK 84 (out of spec) | **MCK 78 (in spec)** | Ratio |
|---|---|---|---|
| ADC clock | 21.0 MHz | 19.5 MHz | 0.929 |
| ADC aggregate ceiling | 976,744 sps | **906,738 sps** | 0.928 |
| DACC ceiling | 1,539,704 conv/s | **1,423,890 conv/s** | 0.925 |
| GPIO set+clear pair | 107.29 ns | 115.87 ns | 1.080 |

**Spec compliance costs 7.2% of sample rate.** That is far cheaper than
the alternative of keeping MCK at 84 and dividing harder: `PRESCAL = 2`
gives a 14 MHz ADC clock and drops the aggregate near 650 ksps, a third
of the rate.

Both converters scale linearly with MCK, which settles what limits them:

- ADC: 21.5 clocks per conversion at both clocks, so it is ADC-clock
  limited.
- DACC: 54.6 MCK cycles per conversion at 84 MHz and 54.8 at 78, so it
  is **MCK-limited rather than analog-limited**. Its rate can be traded
  directly against master clock.

The trigger compare value at the cliff is **RC 86 at either clock**,
because the timer clock and the ADC clock scale together. `ACQ_MIN_RC`
is therefore correct without reference to MCK.

### Build requirement

`micros()` in the Arduino core divides by `F_CPU`, a compile-time
constant, so a clock change that the build does not know about silently
skews every timing measurement. Track A is built in the build image,
with every other track:

```sh
docker/run.sh docker/build-firmware.sh
```

`build.f_cpu` and `build.ldscript` are lines in `cmake/track_a.cmake`,
so neither can be silently forgotten.

The firmware prints both values at start-up and warns if they disagree,
so a stale build property is caught immediately rather than corrupting
results quietly.

### Measured against the datasheet

Checked against `docs/datasheets/Atmel-SAM3X-SAM3A-Series-Datasheet.pdf`
(11057B, 28-May-12).

| Parameter | Datasheet | Measured / used | Verdict |
|---|---|---|---|
| ADC `fS` sampling frequency | 0.05 to **1 MHz** (Table 46-28) | 976,744 sps | within spec, 97.7% |
| ADC `fADC` clock frequency | 1 to **20 MHz** (Table 46-28) | **21 MHz** | **out of spec by 5%** |
| ADC `IBCTL` | "00 below 500 kHz, **01 between 500 kHz and 1 MHz**" (§46.7) | never set (00) | **not per datasheet** |
| Feature summary | "16-channel 12-bit 1Msps ADC" | - | consistent |

**Two problems, both ours.**

The ADC clock is over the maximum. `PRESCAL = 1` gives
`84 MHz / 4 = 21 MHz`, and the datasheet ceiling is 20 MHz. An earlier
version of this document said "~22 MHz max", which was wrong and is what
justified the choice. The prescaler is coarse:
`ADCClock = MCK / ((PRESCAL+1) x 2)`, so the options either side are
21 MHz (`PRESCAL=1`, out of spec) and **14 MHz** (`PRESCAL=2`, in spec).

Running fully in spec therefore caps the aggregate near **650 ksps**, not
976,744. The measured ceiling is real and reproducible, but it is
achieved 5% outside the guaranteed operating range, and that has to be a
deliberate decision rather than an accident.

`IBCTL` (in `ADC_ACR`) is also left at reset. The datasheet directs
`IBCTL = 01` for sampling above 500 kHz, which is where this project
operates. Not setting it does not stop conversions, and the loopback
linearity looks clean, but it is outside the documented configuration.

### DAC: the datasheet says very little

| Source | Statement |
|---|---|
| Feature summary | "One 2-channel 12-bit **1MSPS** DAC" |
| §45.2 DACC Embedded Characteristics | resolution, channels, triggers, PDC, FIFO - **no conversion rate** |
| §46.9 12-bit DAC Characteristics | startup time and current, **no output impedance** and **no maximum sampling rate**. The 30 ohm output impedance nearby is the temperature sensor's (Table 46-37) |

So the only rate figure for the DAC anywhere is the headline 1 MSPS, and
it is not qualified as per-channel or aggregate, nor backed by an entry
in the electrical tables.

Measured here: **1,539,704 conversions/s aggregate**, which is 154% of
that headline. In TAG mode conversions alternate between channels, so
per channel it is 770 ksps - comfortably under 1 MSPS. The most likely
reading is that the headline figure is per channel and that the shared
conversion engine saturates near 1.54 Msps, but the datasheet does not
say so.

The measurement itself is independently confirmed: driven at a 3 MHz
trigger, the emitted tone appears at 3007 Hz, and 1,539,704 / 512 =
3007.2 Hz exactly. A tone at the trigger rate would have been 5859 Hz,
which measured 2.2 codes against 860.6. So the saturation is real and
`ENDTX` was counting genuine conversions, not merely PDC transfers.

### Trigger overrun is silent

**`ADC_ISR.GOVRE` and `RXBUFF` both read zero while half the triggers are
being dropped.** When a trigger arrives before the ADC is ready it is
simply ignored: no flag, no counter, no error. The failure is a clean 2:1
decimation that looks like correctly acquired data at half the rate.

The only way to detect it is to compare the measured conversion rate
against the configured one. Firmware must therefore refuse a trigger
period below the measured floor rather than trusting status bits, and
the host should verify the rate independently. See `docs/protocol.md`.

Channels convert **round-robin, not simultaneously**. Consecutive
conversions are ~1.02 us apart (measured), so in a 12-channel sequence A11 lags A0
by roughly 10.5 us. The skew is deterministic and correctable in host
DSP, but this is not simultaneous sampling and must not be treated as
such for phase measurements.

### Channel numbering *(verified from the device header)*

**The Arduino `A0..A7` labels map to ADC channels in DESCENDING order.**
Bare-metal code assuming `A0 == AD0` reads the wrong pin.

| Label | Pin | Channel | | Label | Pin | Channel |
|---|---|---|---|---|---|---|
| A0 | PA16 | **AD7** | | A6 | PA3 | AD1 |
| A1 | PA24 | **AD6** | | A7 | PA2 | AD0 |
| A2 | PA23 | AD5 | | A8 | PB17 | AD10 |
| A3 | PA22 | AD4 | | A9 | PB18 | AD11 |
| A4 | PA6 | AD3 | | A10 | PB19 | AD12 |
| A5 | PA4 | AD2 | | A11 | PB20 | AD13 |

`AD14` is PB21 (digital pin 52). `AD8`/`AD9` are PB12/PB13, not broken
out as analog labels.

This also affects skew correction. The sequencer converts enabled
channels in ascending *channel index* order, so a full sweep runs
`A7, A6, ... A0, A8, A9, A10, A11` - **not** label order.

Also note: `DAC0` (PB15) and `DAC1` (PB16) have **no ADC channel**. The
Arduino `variant.cpp` lists `ADC12`/`ADC13` on those rows, which is
misleading; the device header puts AD12 on PB19 and AD13 on PB20. The
CMSIS device header is authoritative.

Useful register bits:

- `ADC_EMR.TAG` — puts the channel index in `ADC_LCDR[15:12]`, making the
  stream self-describing at no cost. Enable it.
- `ADC_MR.USEQ` + `ADC_SEQR1/2` — arbitrary channel order or repeats.
- `ADC_MR.TRGSEL` — hardware trigger source (TIOA outputs, PWM, external).
- `ADC_MR.FREERUN` — **avoid** for anything feeding an FFT; its rate
  jitters with the ADC state machine and smears spectral bins.
- `TRACKTIM` / `SETTLING` / `STARTUP` — the crosstalk-versus-throughput
  knob, see below.
- `ADC_ISR.GOVRE`, `ADC_OVER` — overrun detection. Must be surfaced to
  the host, never silently dropped.

### Multiplexer crosstalk

One shared sample-and-hold means residual charge from the previous
channel contaminates the next. With high-impedance sources this is
severe and presents as noise. Mitigations are buffering each channel
with an op-amp, or raising `TRACKTIM` — but raising `TRACKTIM` was
expected to cut aggregate throughput: at ~30 cycles/conversion the
aggregate would fall to about 700 ksps, i.e. ~58 ksps/channel across
twelve channels. *(check)* **Measured 2026-08-26, it does not fall at
all.** `TRACKTIM(15)` with `SETTLING(3)` sustains every rate from rc 200
to rc 86 — 390 to 907 ksps aggregate — with `govre=0`, no overrun frames
and rates identical to `TRACKTIM(0)` to the sample, while ADC_MR read
back from the peripheral carries the field. `TRACKTIM` sets a *minimum*
tracking time and the converter is idle for longer than that at every
rate here; at rc 86, where the minimum would have to lengthen the cycle,
the hardware declines to. So this is not a usable knob on tracking in
this design, and not a throughput cost either. See `docs/awg.md`,
"Neither TRACKTIM nor SETTLING moves it".

That tradeoff was expected to be the determinant of the real
per-channel rate, ahead of USB bandwidth. On the measurement above it is
not a tradeoff at all: the converter's own 20-clock conversion sets the
ceiling, and `ACQ_MIN_RC` is where it lands.

**Measured baseline** (DAC0->A0, DAC1->A1 loopback, one channel held at
mid scale while the other swings full range):

| Case | Bleed |
|---|---|
| DAC1 held, DAC0 swung full range | **+/-1 code** |
| DAC0 held, DAC1 swung full range | **+/-1 code** |

Against a 2747-code full swing that is about 0.04%, indistinguishable
from LSB dither, and both tracks agree.

**This does not retire the crosstalk risk.** The measurement was taken
under the most favourable conditions available: maximum `TRACKTIM` and
`SETTLING`, software-triggered single conversions with milliseconds
between them, and a DAC output driving the pin directly, which is a
low-impedance source. Crosstalk bites when tracking time is short and the
source impedance is high. What this establishes is a clean baseline and
the absence of any gross wiring or analog fault - not that the fast
configuration will behave.

## DAC

| Item | Value |
|---|---|
| Resolution | 12-bit |
| Channels | 2 (DAC0, DAC1) |
| Output range | **578 mV to 2771 mV** *(scope on the pin; `calibration.json`)* |
| Drive | Output impedance not specified by the datasheet; the AFE loads the pin with at most 0.1 mA (AFE requirement AW-5) |

**Issue #5 lives on this pin.** Once per DAC table wrap one sample read
from a DAC output is displaced by up to ~80 codes, which is -49 dB
against full scale where the part is specified at -64 to -80 dB THD. It
is an AWG defect and does not affect ordinary ADC inputs. See
`docs/issue5-impact.md` for what it bounds and `docs/awg.md` for the
investigation.

The non-rail-to-rail output surprises everyone. `analogWrite(DAC0, 0)`
produces about 578 mV on this board, not ground.

Measured through the DAC0->A0 loopback, both tracks agreeing to within
+/-2 ADC codes:

| DAC code | Measured through the loop | Theory at ADVREF 3270 |
|---|---|---|
| 0 | **546 mV** | 1/6 x 3270 = 545 mV |
| 4095 | **2760 mV** | 5/6 x 3270 = 2725 mV |
| Usable span | 2214 mV, i.e. 2747 ADC codes | 2180 mV |

> **These are the loop's numbers, not the pin's, and the difference is a
> measurement in its own right.** A scope on the same pin reads
> **578-2771 mV** (`calibration.json`), which is 32 mV higher at the
> bottom: the loop folds the *ADC's* offset into what it reports as the
> *DAC's* span. Use the scope pair for anything absolute - an output
> stage designed against the bottom of this column would be designed
> against 32 mV that belongs to the other converter.
>
> The theory column also used to divide by 3.3 V. ADVREF is measured at
> **3270 mV** by two independent routes agreeing to 0.1 mV, so the
> nominal endpoints move with it.

Linearity is excellent: 171-172 ADC codes per 256 DAC codes, consistent
to within a couple of codes across the whole range. So the part matches
the 1/6-to-5/6 rule closely, and any output stage can be designed against
these numbers rather than against the datasheet's typicals.

### Measured update-rate ceiling *(this board)*

Swept with the DACC on its own timebase (TC0 channel 1, TIOA1) and the
achieved rate counted from `ENDTX` completions, which needs no help from
the capture path:

| TC RC | Trigger Hz | Measured conv/s | Ratio |
|---|---|---|---|
| 28 | 1,500,000 | 1,500,022 | **1.000** |
| 24 | 1,750,000 | 1,533,364 | 0.876 |
| 21 | 2,000,000 | 1,539,704 | 0.769 |
| 14 | 3,000,000 | 1,539,704 | 0.513 |

**The DACC saturates at about 1,539,700 conversions per second.** Beyond
that the measured rate is flat regardless of trigger frequency, so it is
a hard ceiling rather than a gradual degradation.

In TAG mode one trigger yields one conversion, so that figure is the
total across both channels: 1.54 Msps on a single channel, or 770 ksps
each when both are driven.

Note it is **57% higher than the ADC's 976,744 sps ceiling**. Generation
is not the bottleneck in a loopback.

Caution when adding a second TC channel: each channel has its own
peripheral ID. `ID_TC0` is TC0 channel 0 and `ID_TC1` is TC0 channel 1,
so clocking only `ID_TC0` leaves channel 1 dead and TIOA1 never toggles.

Two efficiency features worth using:

- `DACC_MR.WORD` — PDC transfers 32-bit words carrying two samples,
  halving DMA transaction count.
- `DACC_MR.TAG` — bits [13:12] of each half-word select DAC0 or DAC1, so
  a **single** PDC stream drives both channels.

### The two loopback jumpers do not couple into each other

`DAC0->A0` and `DAC1->A1` run side by side on every bench, and the
question of whether one bleeds into the other has an answer rather than
an estimate. Driving one DAC hard and holding the other at DC, against a
control where both hold DC — same capture, same channel, one variable —
puts the coupled component at **0.5 to 2.3 mV RMS**:

| DAC1 carries | its own sd | coupled into a quiet A0 |
|---|---|---|
| the `=<n>J` trigger square, one edge per trigger | 1377 codes | **0.58 codes = 0.47 mV** |
| the generator's 256-point square | 1377 codes | 2.88 codes = 2.3 mV |
| the generator's sine | 973 codes | 1.49 codes = 1.2 mV |

Quadrature-subtracted against the DC control, first round dropped by
index. The worst of them is **0.21% of the aggressor** and sits an order
of magnitude under the **15-20 mV RMS that is on an undriven DAC0 pin
anyway**, so it adds well under a percent to the noise already there in
quadrature. The DC offset it induces is 0.16 mV. Nothing in this project
measures at that level: the issue-#5 displacement at FWS 6 is about 30
codes on a single sample, fifty times the coupled figure.

**Edge rate does not predict it, which was the obvious guess and it is
wrong.** The trigger square toggles roughly 128 times more often than
the generator's square table and couples **five times less**. Both are
negligible, so the ordering costs nothing here, but do not reason from
"more edges, more coupling" to a bench with longer or differently
dressed wires. No mechanism is offered; a mean shift would have
supported a coherent-sampling explanation and there is none.

**What does look like crosstalk on this board is the multiplexer, not
the wiring.** A bare A2 follows A0's waveform at about 56% of its
amplitude — the sample-and-hold keeping the charge of the previous
conversion in the round robin. That is a far larger effect than anything
between the jumpers, and it is the first suspect when one channel seems
to show another's signal.

**It follows the conversion order, not the pin order, and that is
measured rather than reasoned.** The sequencer converts enabled channels
by ascending index and wraps, so three channels convert A2, A1, A0 —
`drivers/acq.c` says so at the mask — and A2's predecessor is A0. The
lever is `=<n>N`, which swaps which DAC the generator drives:

| arm | A0 p-p | A1 p-p | bare A2 | A2 tracks |
|---|---|---|---|---|
| sync off, gen → DAC0 | 2788 | 55 | **1547** | 55.5% of A0 |
| sync off, gen → DAC1 | 55 | 2786 | **36** | **1.3% of A1** |

When A0 goes quiet, **A2 collapses from 1547 codes to 36 while A1 is
swinging full scale** — and **A1 is the pin physically between them on
the header**. So the channel that is adjacent contributes nothing and
the one that converts immediately before contributes 56%. Physical
proximity is refuted as the mechanism; conversion order is not.

Two things follow. A bare pin's reading is a property of **which channel
converted before it**, so changing the channel count or the enabled set
changes what it shows. And this is a second, independent reason the
jumper geometry above does not matter: the pin whose wire runs nearest
is the one contributing 1.3%.

It is the same fraction on all three benches, which is what a property
of the part rather than of a desk should look like:

| bench | bare A2 / driven A0 |
|---|---|
| `linux-x1` | 55.5% (55.4-55.6) |
| `mac-bench` | 55.4% (55.2-55.5) |
| `windows-desk` | 56.4% (56.2-56.5) |

Nine driven rounds each out of `tools/wiring_probe.py`, first dropped by
index. Each bench's own spread is two or three tenths of a point and the
three sit within one point of each other, so the figure is the
converter's and not a cable dress's.

Coupling measured on `linux-x1`, Track B at `1b2a2d1`, the container
image; `records/crosstalk-trigger-square-linux-x1.jsonl` and
`records/crosstalk-dac1-into-a0-linux-x1.jsonl`. One bench, one cable
dress, and the part cannot produce a faster edge than the 789-938 ns
DAC step that was driven. The multiplexer figure above is three benches;
`records/wiring-verify-*.jsonl`.

## Timer Counter

Nine channels (3 blocks x 3). A TIOA output can trigger both the ADC and
the DACC, which is how generation and capture are kept phase-coherent.
See `docs/architecture.md`.

## DMA engines

Three independent movers, which is what makes real parallelism possible:

1. **PDC** — per-peripheral, attached separately to ADC and DACC.
   Pointer/counter pairs with a next-pointer for gapless chaining.
   Counters are **16-bit**, capping a single buffer at 65535 transfers.
2. **UOTGHS built-in DMA** — the USB device has its own per-endpoint DMA
   with **linked-list descriptors** (`DEVDMANXTDSC`, `DEVDMAADDRESS`,
   `DEVDMACONTROL`). A circular descriptor chain ships buffers with no
   CPU involvement at all.
3. **DMAC** — a separate 6-channel central controller. Present on the
   SAM3X8E (smaller SAM3 parts lack it). Free for mem-to-mem work.

## On-board LED

Pin 13 = **PB27**. Unlike the Uno, the Due's SPI lives on the ICSP
header, so PB27 carries no SPI conflict and is genuinely free.

```c
PMC->PMC_PCER0 = (1u << ID_PIOB);   /* clock PIOB  (check ID in sam3x8e.h) */
PIOB->PIO_PER  = PIO_PB27;          /* PIO controls the pin */
PIOB->PIO_OER  = PIO_PB27;          /* output */
PIOB->PIO_SODR = PIO_PB27;          /* on  */
PIOB->PIO_CODR = PIO_PB27;          /* off */
```

Available immediately after reset with one PMC write and no clock
configuration. See `docs/debugging.md` for how it is used.

## The Arduino core and this project do not compose silently

Track A runs on the Arduino core but programs the ADC, the DAC, the
timers and the USB endpoints itself. The core does the same to the same
registers, on its own schedule, and **where the two overlap the core
wins quietly**. Three instances in one week, each found by a measurement
or by output that could not be true, never by reading the sketch:

- **`analogRead()` against `ADC_EMR_TAG`.** `acq_init()` turns TAG on so
  the streaming path can demultiplex; `analogRead()` reads LCDR without
  masking it and returns `tag|value` - `A0 = 24584` on a 12-bit
  converter - and the tag says the value came from the channel the
  sequencer happened to finish last. `acq_read_one()`/`acq_read_pair()`
  replace it.
- **The core rebuilding endpoint configuration.** It re-enables each
  endpoint's interrupt and clears AUTOSW at every bus reset and
  `SET_CONFIGURATION`, which stalls a DMA transfer in flight for good.
  `usbdma_keepalive()` exists to notice and undo that.
- **`serialEventRun()`.** The core calls it after every `loop()` and it
  polls `available()` on all four hardware UARTs to dispatch a
  `serialEvent()` handler. This sketch opens one and defines no handler,
  so it was ~1.5 us of an 8.6 us pass - **17%** - spent outside `loop()`
  where the profiler cannot reach. The symbol is weak; the sketch
  defines its own empty one.

**The rule that follows: where a sketch reaches past the abstraction to
a peripheral, it must stop using the abstraction for that peripheral.**
Half-and-half is the state that fails, because the core's half is
written against assumptions the sketch has already invalidated.

CLAUDE.md's "Arduino is an abstraction layer, not a different
architecture" is right and this is its corollary. Nothing above was
prevented by the core - each was fixed by taking the register, which is
also why "the core will not let us" stays a claim to be tested rather
than believed.

Track B has none of these by construction: there is no second party
programming its peripherals.

## Safety notes

- **No input protection exists.** No series resistors, no clamp diodes,
  no 5 V tolerance on any pin. 5 V on an input can destroy the SAM3X8E,
  often partially — one dead channel, board otherwise working, which is
  a miserable failure to diagnose.
- A scope touches unknown signals by definition, so protection must be
  built in hardware (Phase 3), not relied upon as operator discipline.
- Phase 1 loopback is exempt: the DAC cannot exceed ~2.75 V, so the
  jumper is safe without any protection circuitry.

## Development host topology

The topology changes whenever cables move (it has, more than once), so
check with `system_profiler SPUSBDataType` rather than trusting a
snapshot here. Two measured facts survive any topology:

- Hub chains do not measurably limit throughput at this project's
  rates: moving the native port from behind two chained hubs to a root
  port changed IN by under 1% and OUT not at all.
- The Due should be the only active device on its chain when
  benchmarking absolute ceilings.
