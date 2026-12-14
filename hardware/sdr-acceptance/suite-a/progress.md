# Acceptance suite A

The suite is for trusted, self-contained test deliveries. No shield was designed,
transmitted from or tested on hardware. The evidence here concerns the test
software. See [coverage](coverage.md), [fixture calculations](proofs.md) and
[remaining limitations](problems.md) before considering a freeze.

## Second review

**Do not freeze.** The second review produced incorrect verdicts in both
directions. See [the finding register](review-response.md) and
[the evidence boundary](problems.md). No complete behavioural or shield
campaign has run on the revised suite. The older 44 paired fixture verdicts,
restart counts, link validation and timings in proofs.md describe the
first revision. They do not validate this revision.

Separate revised fullproof.py groups covered the 21 IDs other than LK-1.
All 21 clean cases passed and all 21 seeded cases failed. Each group
replayed without new journal writes. The separate LK-1 verdict test used
known coefficients and a synthetic RX-4 dependency. It gave zero errors
and 49,469 worst errors respectively. These runs took place during
development. The AC interruption proof also passed. The 0.9 V circuit
passed a finer simulation with transferred settings. Its independent
fine calibration exceeded the batch timeout. A separate ngspice
baseband check agreed with the link model at 1,000 changing-envelope
samples. The full RF and envelope validation rerun timed out at 380 s.
Selected observations are in [the run log](run2-evidence.txt).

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

    export SDR_DESIGN="$PWD/hardware/sdr-hardware/sdr-acceptance/suite-a/stand-in"
    PY=$PWD/.venv/bin/python
    "$PY" -B hardware/sdr-acceptance/suite-a/check.py
    "$PY" -B hardware/sdr-acceptance/suite-a/run.py -m 'file or calculation or short'
    "$PY" -B hardware/sdr-acceptance/suite-a/run.py --estimate
    "$PY" -B hardware/sdr-acceptance/suite-a/run.py --quick
    "$PY" -B hardware/sdr-acceptance/suite-a/run.py

The unfiltered command times representative decks before the tests.
The projection assumes a single joint vector, initial resolution comparisons
and approximate solver iteration counts. It excludes retries, additional
vectors, signal processing and contention. The earlier timing.txt is obsolete.
Every corner now has a resolution check. V5 and PR-1 also cover the corrected
operating offsets. Expect substantially more work than in the first run.
There is no campaign deadline. SDR_WORKERS defaults to
eight and is capped at eight. SDR_TIMEOUT sets seconds per ngspice invocation
(default 600). The drive script has a separate ten-second timeout.

Read hardware/sdr-acceptance/suite-a/results.json for the selected invocation. A zero pytest exit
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
cost calculations straddle USD 20.

## Stop and resume

Interrupt once with Ctrl-C or SIGTERM. Running threads may finish before exit.
Run the same command with the same inputs. The runner reconstructs scores,
referral gains, joint corners and repeats from completed records. Its SQLite
journal defaults to hardware/sdr-acceptance/suite-a/.resume, independent of the replaceable JSON.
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

    "$PY" -B hardware/sdr-acceptance/suite-a/review_proof.py
    "$PY" -B hardware/sdr-acceptance/suite-a/regress.py
    "$PY" -B hardware/sdr-acceptance/suite-a/sampler_proof.py
    "$PY" -B hardware/sdr-acceptance/suite-a/link_proof.py --envelope
    "$PY" -B hardware/sdr-acceptance/suite-a/link_proof.py
    "$PY" -B hardware/sdr-acceptance/suite-a/resume_proof.py
    PROOF_REPLAY=1 "$PY" -B hardware/sdr-acceptance/suite-a/fullproof.py
    "$PY" -B hardware/sdr-acceptance/suite-a/circuit_proof.py RX-1 RX-4

review_proof.py accepts test names such as `load`, `gain`, `bias` or `silent`.
Run from the workspace root with OPENBLAS_NUM_THREADS=1. The older
replay.sh uses paths relative to the review location before it was moved.
Use a temporary copy for historical replays because it writes its fixtures.

The proof drivers intentionally run failing pytest cases. Check the driver exit
status. fullproof.py takes IDs to isolate a subset. It uses analytical voltage
traces, real AC and noise decks and the production verdicts. circuit_proof.py
uses unmodified runner selection and ngspice transients. link_proof.py compares
a nonlinear ngspice instrument to the fitted model. Earlier prove.py, fastproof.py,
speedproof.py and tone_proof.py are diagnostic experiments, not the full proof.
