# due_oscilloscope

A 12-bit oscilloscope and signal generator built on the Arduino Due
(Atmel SAM3X8E, Cortex-M3), streaming samples over USB to a host for
FFT/DSP and visualisation. **MCK runs at 90 MHz, not the Due's usual
84, which is out of specification** (ADC clock 22.5 MHz against a 20 MHz
limit); every RC in this project divides 45 MHz because of it. The
78 MHz in-spec build is retired.

The board does acquisition and generation only. All signal processing and
rendering happens on the host, where numpy/scipy are available and the
missing FPU on the Cortex-M3 stops mattering.

## Documents

| Document | Contents |
|---|---|
| [docs/scope.md](docs/scope.md) | Goals, phases, targets, non-goals |
| [docs/hardware.md](docs/hardware.md) | SAM3X8E and Due facts, measured USB topology |
| [docs/toolchain.md](docs/toolchain.md) | the compilers, the Arduino core sources, and what a bench still installs |
| [docs/build-container.md](docs/build-container.md) | The pinned build container: how to run it, the checks it carries, what it will not do, and what a bench gives up without it |
| [docs/architecture.md](docs/architecture.md) | DMA datapath, timebase, buffering |
| [docs/protocol.md](docs/protocol.md) | Host streaming frame format |
| [docs/awg.md](docs/awg.md) | Both generators, shapes, resolution, and why a trace shakes |
| [docs/measurement-suite.md](docs/measurement-suite.md) | How a figure earns the word baseline, and what is still missing |
| [docs/debugging.md](docs/debugging.md) | Probeless bring-up strategy |
| [docs/dac-open-ended-montreal5.md](docs/dac-open-ended-montreal5.md) | The DAC and the noise/SINAD loop with a Rigol scope on the pins, and how much of the noise the probes add |
| [docs/rtos.md](docs/rtos.md) | Bare-metal and FreeRTOS integration |
| [docs/usb.md](docs/usb.md) | Measured transport ceilings and host I/O policy |
| [docs/testing.md](docs/testing.md) | On-hardware pytest suite: design, and what it found |
| [docs/control-protocol.md](docs/control-protocol.md) | Control over the native port's second CDC function |
| [docs/shared-source.md](docs/shared-source.md) | What the tracks share, and why the wire contract is one of them |
| [docs/issue5.md](docs/issue5.md) | The wrap displacement: the defect, its cause and the chain of evidence, and what the chase teaches |
| [docs/issue5-impact.md](docs/issue5-impact.md) | What the displacement costs the instrument |
| [docs/issue5-campaign.md](docs/issue5-campaign.md) | The three-bench protocol for measuring the displacement, and how to read it |
| [docs/ets.md](docs/ets.md) | Equivalent-time sampling: the math, and the edge resolution this hardware can give |
| [docs/ets-mode.md](docs/ets-mode.md) | ETS PRBS capture and eye: how to run it, the DAC/ADC RC pairing rule, what has been measured, the tools, the limits and the plan |
| [docs/link-capacity.md](docs/link-capacity.md) | Bits per second across the DAC -> ADC wire, on one board and from one board to another, why two clocks carry half, and the live PAM4 to PAM64 link between two boards |
| [docs/rf-link.md](docs/rf-link.md) | Radio and optical link options for the Due, none built: what the converters allow, the 27 MHz and 915 MHz designs, existing protocols and other media |
| [docs/sdr-shield.md](docs/sdr-shield.md) | HF I/Q transceiver shield, nothing built: decisions, why not VHF, mixer chips, related devices, test signals and modes, rules, a Pi-hosted standalone box. Its scripts are in `hardware/sdr-shield/` |
| [docs/sdr-shield-plan.md](docs/sdr-shield-plan.md) | Building the HF shield: the steps and their gates, the working limits, the simulation blocks, datasheet inputs and model gaps |
| [docs/sdr-shield-vhf.md](docs/sdr-shield-vhf.md) | The VHF/UHF companion shield, nothing built: I/Q chip pair, synthesizer, board, a satellite use case, rules |
| [docs/ets-pam.md](docs/ets-pam.md) | ETS PAM4 to PAM256: the pattern for each level count, the levels, the pass and fail gates fixed in advance, and how the two benches split and check each other |
| [docs/noise.md](docs/noise.md) | How much of the converter this board leaves you |
| [docs/frontend.md](docs/frontend.md) | Front end architecture: daemon, GUI, recording |
| [docs/daemon-api.md](docs/daemon-api.md) | The daemon's socket API |
| [docs/hardware-next.md](docs/hardware-next.md) | Options for a more powerful successor |
| [docs/related-work.md](docs/related-work.md) | Comparable instruments, what to read in each, and the gap to the nearest one |
| [docs/analog-validation-plan.md](docs/analog-validation-plan.md) | Re-evaluating the converters' analog performance at 90 MHz: what the loop can judge, and the phases |
| [docs/afe.md](docs/afe.md) | The analog front end's requirements, in one place: the Due as measured, the real-time and equivalent-time capture modes, scope inputs, differential mode, AWG output, protection, power, construction, the tests that accept them, and the decisions the owner owes |
| [docs/afe-plan.md](docs/afe-plan.md) | Building the AFE: the steps, the simulation gate before any build, the bench tests, and the owner's side of the loop with the contractor |
| [docs/stack-depth.md](docs/stack-depth.md) | Worst-case stack depth: the bounds, and what refuses to be guessed |
| [docs/status.md](docs/status.md) | What works, measured figures, recorded mistakes |
| [docs/windows.md](docs/windows.md) | Windows validation: 0c settled, byte loss is macOS's |
| [docs/linux.md](docs/linux.md) | Native Linux bring-up on `linux-x1`, tier 1 |
| [docs/design-workflow.md](docs/design-workflow.md) | Designing a PCB with independent agents: two write tests, two design, the steps, gates and isolation |
| [docs/writing.md](docs/writing.md) | How to write one of these |
| `docs/metric-baseline-*.md` | Generated metric reports, one per host and track. Written by the tool, not by hand |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Commit, branch, version and release conventions |
| [docs/versioning.md](docs/versioning.md) | The one project version and how a release is cut |
| [CLAUDE.md](CLAUDE.md) | Agent working instructions |

**Current state is not in the checkout.** What is current and what to
pick up live on standing GitHub issues, edited in place: **#71** across
all benches, **#31** mac-bench, **#32** linux-x1, **#34** windows-desk.
They go stale by design, which is why they are issues and not files.

## Status

**The complete loop works, solidly**: the host streams a waveform to
the DAC over bulk OUT while simultaneously capturing it back from the
ADC over bulk IN, on Track B's bare-metal UOTGHS stack. Verified: zero
underruns, zero sequence gaps, zero CRC errors, and tone amplitude at
the theoretical maximum (1371 +/- 2 codes) in every 40 ms window of a
run. See [docs/status.md](docs/status.md).

Those figures are macOS's. Read them with objective 0h in mind: the
playback path there loses 0.45-2.25% of what the host writes above
200 ksps, silently and with `under=0` throughout. It does not on
Windows - [docs/windows.md](docs/windows.md).

**And there is a front end on it.** A daemon owns the ports and the
real-time threads and serves clients over a socket
([docs/daemon-api.md](docs/daemon-api.md)); a Qt window draws from it
with min/max decimation and a health panel
([docs/frontend.md](docs/frontend.md)). Both have test suites that need
no board:

```sh
python3 -m daemon --fake                     # from host/
.venv-gui/bin/python -m gui --spawn-fake     # the front end, no hardware
.venv-gui/bin/python -m gui --spawn-file cap.due   # replay a recording
```

| Measurement | Result |
|---|---|
| Matched loop up to 453,488 sps each way | 1371 +/- 2 codes in every window, `under=0`, gapless |
| AWG play-only up to 1.383 Msps (DACC hardware limit) | `under=0` at a 2.81 MB/s DMA-fed stream |
| Full-rate pair: DAC 907 k + capture 907 k aggregate | runs with `under=0`; purity work remains (#71) |
| Capture path (Track B) | sent by endpoint DMA; the processor never reads a sample |
| USB via endpoint DMA (IN / OUT / duplex) | **32.0 / 26.6 / 16.95 MB/s** on macOS; bytes *offered*, see objective 0h |
| The same three on Windows 11 | IN **29 median (26-34 over 9 runs)** / OUT **37.6-37.8** / duplex **47.7-48.5 MB/s**, OUT with 0 B deficit |

**Validated on a second host.** The same firmware on Windows 11 and a
second board conserves every byte at every playback rate from 200,000 to
1,392,857 sps, captures gapless at 453,488 sps, returns the loop tone at
1370.8 codes, and never wedges in `close()`. That settles objective 0c
and points the playback byte loss at macOS's CDC driver rather than at
the device - see [docs/windows.md](docs/windows.md).

Both tracks stream the ADC's full in-spec output continuously over
plain CDC; Track A is the reference oracle, Track B the project. The
transport was never the limit — most of what looked like device faults
were host-side measurement bugs, all recorded in
[docs/status.md](docs/status.md).

## Tests

The suite runs against the real board over both USB ports; there is no
simulator, because the failures it exists to catch have no software
model. It needs pytest, which is not stdlib, so **the Python side runs
from a venv**:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest --track=b -q      # or --track=a, or both
.venv/bin/python -m pytest -m smoke -q       # the fast subset
```

`host/` runs from the same venv: it takes pyserial, which finds the
board's ports by USB VID/PID on every platform and is the serial backend
on Windows. `host/scope.py` adds pyusb for the bench oscilloscope. All
of it is declared in `requirements-dev.txt`.

See [docs/testing.md](docs/testing.md).

## Design in one paragraph

Timer Counter outputs trigger the ADC and the DAC in hardware, so
capture is deterministic and generation phase-stable (the host-fed
playback path runs the DAC on its own timer channel). The ADC's PDC
channel writes conversions into a ring of SRAM buffers; the playback
ring feeds the DACC the same way in reverse. The CPU never touches
sample data in the design's end state — playback already reaches it
(the ring is filled by UOTGHS endpoint DMA), and converting the capture
side's remaining FIFO copy is the current objective. A jumper from DAC0 to A0
closes the loop so each half validates the other without any front-end
hardware.
