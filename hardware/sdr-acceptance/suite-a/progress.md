# Acceptance suite A

The suite is for trusted, self-contained test deliveries. No shield was designed,
transmitted from or tested on hardware. The evidence here concerns the test
software. See [coverage](coverage.md), [fixture calculations](proofs.md) and
[remaining limitations](problems.md) before considering a freeze.

## Third run

**Keep the suite open.** The analytical campaign finished. The unmodified
ngspice circuit campaign reached RX-1. Its continuation and two unresolved
timing probes are documented below.

The third-filter proof and its calculations are in [proofs.md](proofs.md).
The operating filter now follows the delivery in all modes. RX-8 compares
LOW and BASE separately at 6.765 MHz when BASE is installed. RX-9 retains
the two original ranges. See [coverage](coverage.md) for the full mapping.
The [BASE proof](evidence/base-final.log) passed again after the combined
campaign. The stand-in without the optional field selected LOW, LOW and
HIGH. Its interface, cost and tuning passed. CK-1 awaited review.

The independent [0.255 ns DAC calibration](evidence/fine.log) passed at
0.9 V. Both windows measured −0.08532 dBm with mirror ratio below
5.11 × 10⁻⁷. The [replay](evidence/fine-replay.log) wrote zero new records.
The [ten receive and static cases](evidence/review-rx.log) and
[six other cases](evidence/review-tx.log) passed. The longest of these
was neighbours at 1,094.46 seconds. The two combined cases `legal`
and `bias` each reported TIMEOUT after
1,800 s. The density split below finished all four independent solves.
The legal runs took 701.71 and 2,069.38 seconds. The bias runs took
405.25 and 782.71 seconds. All four [replayed](evidence/review-split.log)
with zero writes. These elapsed times reflect concurrent load.

The normal [RF and envelope proof](evidence/link.log) completed at both
steps. Peak normalized complex discrepancy at 50 ns was 3.966 × 10⁻⁶.
An additional [sign cross-check](behavioural/link_reference.py) verified
the known signs at high gain and both test densities in place of the
design-wide sign searches. It produced the same [coefficients and errors](evidence/link-reference.log).

### Analytical campaign

The [first invocation](evidence/analytic.log) passed all 22 clean limits
with zero payload errors. Its CK-1 attestation applies only to the
synthetic declaration. The 2,800 s batch timeout interrupted the seeded
run during LK-1, after the other 21 expected failures. Restarting with
the same PROOF_DIR [completed all 22 seeded failures](evidence/analytic-resume.log).
The largest error count was 48,294 of 100,000 payload bits. Both final
replays wrote zero new records. See the compressed replay reports for
[clean](evidence/analytical-clean.json.gz) and
[seeded](evidence/analytical-seeded.json.gz). These proof runs select the
22 result IDs, including V5, and use synthetic transients and real AC and
noise measurements. The session validates the delivery, but the separate
interface test is deselected. Passing the proof means all expected
verdicts were observed. The large completed proof databases were removed.
To generate another restartable analytical pair, run the following command
from the workspace root and repeat it to continue

    PROOF_DIR="$PWD/acceptance/analytic-work" PROOF_REPLAY=1 \
        $PWD/.venv/bin/python -B acceptance/fullproof.py

### Continuing the circuit campaign

**Incomplete.** The [results](behavioural/results.json) and
[journal inventory](evidence/circuit-counts.log) cover five finished
pytest items including the delivery check. Interface, CO-1 and RX-9
passed. CK-1 awaits manual review. TX-4 failed as seeded with
0.000204285919 S on DAC0. All 18 long IDs remain `not run`. RX-1
observed −6.02060 dB error at low gain with the 4900 Ω screen.

The stop signal was sent at 2,600 s including timing. Running workers
finished both drift screens before exit. At 6.765 MHz RX-1 completed
nominal, minimum, maximum and both drift screens at all four resolutions
and both windows. No joint corners or higher carriers were run for RX-1.
The 1,521 records comprise 14 timings, 453 drives, 774 admittance records,
160 pin-line pairs, 80 responses and 40 RX-1 windows. A [restart check](evidence/circuit-restart.log)
replayed through the first miss with 840 hits and zero writes. The first
missing RX-1 case was 15 °C, 4.5 V and 4904.9 Ω on BASE. The interrupted
case's pytest seconds exclude the body, so use the [log](evidence/behavioural.log)
for timing. Its two-worker projection of 2,183.78 hours omits two failed
protection probes, detailed in problems.md. The separate [SIGINT test](evidence/resume.log)
grew from 18 to 1,122 AC records, replayed with no new writes and rejected
stale results after an input change.

From the workspace root, inspect the saved state and continue all tests
without repeating the timing stage

    PY=$PWD/.venv/bin/python
    "$PY" -B acceptance/behavioural/status.py
    bash acceptance/behavioural/run.sh --tb=no

The script selects the bundled [seeded instrument](behavioural/seeded),
two workers by default and the journal and results under
`acceptance/behavioural/`. Omit `--tb=no` to include timing again. The script runs the production driver,
without quick mode, test selection, waveform replacements or a clock
attestation. The fixed artificial mixer has no sum-frequency rejection.
For probe resistance below 5 kΩ, BASE halves low gain and gives DAC0 a
sub-limit resistance. It is intentionally unsuitable for acceptance.
A completed negative verdict makes pytest exit nonzero. Read results.json
and inspect all `not run` entries. Resumption rechecks the sampler from
the start using saved cases. A reduced window does not establish completion
of its corner. Only this bundled path-independent fixture uses relative
paths within the suite fingerprint. Changed source, fixture or tool versions
will still cause a new journal.

### Historical second review

**Do not freeze.** The second review produced incorrect verdicts in both
directions. See [the finding register](../reviews/response.md) and
[the evidence boundary](problems.md). No complete behavioural or shield
campaign had run at the end of the second review. The older 44 paired fixture verdicts,
restart counts, link validation and timings in proofs.md describe the
first revision. They do not validate this revision.

Separate revised fullproof.py groups covered the 21 IDs other than LK-1.
All 21 clean cases passed and all 21 seeded cases failed. Each group
replayed without new journal writes. The separate LK-1 verdict test used
known coefficients and a synthetic RX-4 dependency. It gave zero errors
and 49,469 worst errors respectively. These runs took place during
development. The AC interruption proof also passed. The 0.9 V circuit
passed a finer simulation with transferred settings. Its independent
fine calibration exceeded that earlier batch timeout. A separate ngspice
baseband check agreed with the link model at 1,000 changing-envelope
samples. The full RF and envelope validation rerun timed out at 380 s.
Selected observations are in [the run log](../reviews/run2-evidence.txt).

The new regressions use the retained review deliveries directly. They exercise
individual instruments unless explicitly labelled as a complete limit.
Their analytic checks include 4 V and −0.273 V on A1, −30.04 dB at FILT,
0.0035/0.3235 sampled image, 0.08/1.6 residue, 0.004/0.316228 unwanted lines,
the full power of a 10.5 kHz line and exclusion of a 9.5 kHz line.
The link order regression compares all model records and individual error counts.
It substitutes known coefficients and a deterministic adverse noise draw.
See proofs.md for the distinction between sampled campaigns and measurements.

## Running

From the workspace root, set SDR_DESIGN to the delivery directory. The supplied
stand-in can exercise the driver but lacks a translating mixer.

    export SDR_DESIGN="$PWD/hardware/sdr-acceptance/stand-in"
    PY=$PWD/.venv/bin/python
    "$PY" -B acceptance/check.py
    "$PY" -B acceptance/run.py -m 'file or calculation or short'
    "$PY" -B acceptance/run.py --estimate
    "$PY" -B acceptance/run.py --quick
    "$PY" -B acceptance/run.py

The unfiltered command times representative decks before the tests.
The projection assumes a single joint vector, initial resolution comparisons
and approximate solver iteration counts. It excludes retries, additional
vectors, signal processing and contention. The earlier timing.txt is obsolete.
Every corner now has a resolution check. V5 and PR-1 also cover the corrected
operating offsets. Expect substantially more work than in the first run.
There is no campaign deadline. SDR_WORKERS defaults to
eight and is capped at eight. SDR_TIMEOUT sets seconds per ngspice invocation
(default 600). The drive script has a separate ten-second timeout.

Read acceptance/results.json for the selected invocation. A zero pytest exit
alone does not certify a delivery. Skips and incomplete transient campaigns
leave the ID at `not run`. A negative margin before completion can appear as
`observed_failure`. Quick mode exercises a subset and cannot certify any partial
test. The cheap static tests can finish in quick mode. Each full entry reports
the command for that test. An isolated full LK-1 invocation builds or replays
its prerequisites, including the RX-4 draws. A missing prerequisite
withholds the link verdict.

CK-1 records the automatic timing checks and a review fingerprint under
its test record. A contradiction fails. A clean calculation remains
`not run` until a reviewer has checked the circuit, input list and datasheet
ratings. After that check the reviewer can set SDR_CLOCK_REVIEW to the
reported review_fingerprint and rerun the clock check. This is an attestation,
not authentication. On the stand-in, the interface, cost and tuning passed. CK-1
reported `not run` with the fingerprint and no attestation.
The price test withholds a decision if the two allowed
cost calculations straddle USD 25.

## Stop and resume

Interrupt once with Ctrl-C or SIGTERM. Running threads may finish before exit.
Run the same command with the same inputs. The runner reconstructs scores,
referral gains, joint corners and repeats from completed records. Its SQLite
journal defaults to acceptance/.resume, independent of the replaceable JSON.
SDR_JOURNAL selects an alternate directory. With --fresh, the runner prints a
new subdirectory. Set SDR_JOURNAL to that printed path to resume a fresh run.

The key includes delivery path and files, suite Python sources, pytest.ini,
Python, pytest and NumPy versions and the ngspice executable. Records also
include the measurement inputs, including scale, window and screening state
where relevant. A checksum guards the record payload. No raw trace survives in
the journal. A partially computed case can repeat its unfinished work.
Keep a delivery immutable during a campaign and keep output outside the input
tree. If external libraries, model dependencies or drive environment change,
start fresh. Direct pytest requires SDR_JOURNAL to opt in.

## Reproduction

    "$PY" -B acceptance/base_proof.py
    bash acceptance/behavioural/review.sh
    "$PY" -B acceptance/behavioural/calibration.py legal 2
    "$PY" -B acceptance/regress.py
    "$PY" -B acceptance/sampler_proof.py
    "$PY" -B acceptance/link_proof.py --envelope
    "$PY" -B acceptance/link_proof.py
    "$PY" -B acceptance/resume_proof.py
    PROOF_DIR="$PWD/acceptance/analytic-work" PROOF_REPLAY=1 "$PY" -B acceptance/fullproof.py
    "$PY" -B acceptance/circuit_proof.py RX-1 RX-4

The recommended split command `bash acceptance/behavioural/review.sh`
runs all 18 case names as 20 jobs. It calls review_proof.py for the 16
ordinary cases and the two-density driver for each long calibration.
Each ordinary case has 1,800 seconds and each calibration job has 3,600.
This gives a serial budget of 12 hours plus setup and cleanup. Set
REVIEW_SECONDS to override both. The driver continues after individual
failures, reporting a nonzero final status for any error or timeout.

review_proof.py accepts individual names such as `load`, `gain`, `bias` or
`silent`. Its 18 named cases are independent subprocesses. Each gets
1,800 seconds by default (override with REVIEW_SECONDS), plus process
reaping and scratch cleanup. START and PASS, ERROR or TIMEOUT are printed
per case. A timeout kills the whole worker process group, counts as an
unsuccessful proof and does not suppress later cases. A full serial run
can therefore take up to nine hours plus cleanup. The independent
calibration driver also accepts `bias` and density 1. It assumes the
known upper-sideband mixer sign, verifies it against the raw spectrum
and journals only the requested density's trials under
`behavioural/calibration-journal`. Restart with the same arguments.
For the long optimizer proofs use the split driver from the workspace root

    bash acceptance/behavioural/review.sh legal bias

It runs each density independently with 3,600 seconds per job, up to
30 seconds for shutdown and a nonzero final status on any incomplete job.
It reuses finished spectra on another invocation. There is no sharing of
settings between densities. The delay limit is configurable through
REVIEW_SECONDS. For the other cases use

    "$PY" -B acceptance/review_proof.py static cost load alias gain blocker adc residue recovery broadcast
    "$PY" -B acceptance/review_proof.py silent protection neighbours opus link link_pair


Set PROOF_DIR to an absolute writable directory outside the input fixtures
to keep fullproof.py's clean and seeded inputs, results and separate
journals across invocations. Without it the proof uses temporary files.
Use PROOF_REPLAY=1 to require a second pass with no new writes.

Run from the workspace root with OPENBLAS_NUM_THREADS=1. The older
replay.sh uses paths relative to the review location before it was moved.
Use a temporary copy for historical replays because it writes its fixtures.

The proof drivers intentionally run failing pytest cases. Check the driver exit
status. fullproof.py takes IDs to isolate a subset. It uses analytical voltage
traces, real AC and noise decks and the production verdicts. circuit_proof.py
uses unmodified runner selection and ngspice transients. link_proof.py compares
a nonlinear ngspice instrument to the fitted model. Earlier prove.py, fastproof.py,
speedproof.py and tone_proof.py are diagnostic experiments, not the full proof.
