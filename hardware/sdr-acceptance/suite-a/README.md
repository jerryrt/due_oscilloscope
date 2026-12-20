# The acceptance suite

Tests [the requirements](../../../docs/sdr-requirements.md) on a delivery in
the form [the interface](../../../docs/sdr-interface.md) fixes.

Work in progress, not frozen. [known-limits.md](known-limits.md) says what a
verdict does not establish.

## Running

From the repository root, with ngspice on `PATH`:

```sh
export SDR_DESIGN="$PWD/hardware/sdr-acceptance/stand-in"
S=hardware/sdr-acceptance/suite-a
.venv/bin/python -B $S/check.py                             # the files
.venv/bin/python -B $S/run.py -m 'file or calculation'      # seconds
.venv/bin/python -B $S/run.py --estimate                    # hours a full run needs; takes minutes
.venv/bin/python -B $S/run.py --quick                       # screening, not a verdict
.venv/bin/python -B $S/run.py                               # the routine run
.venv/bin/python -B $S/run.py --long-check                  # before any order: RX-7 and PR-1
```

| Item | Is |
|---|---|
| `results.json` | written to `suite-a/`, or to `SDR_RESULTS`, a path relative to `suite-a/`; a skipped or unfinished limit is `not run`, whatever the exit status says |
| resuming | run the same command again; finished cases are kept in `SDR_JOURNAL`, by default `suite-a/.resume`; `--fresh` starts over |
| `SDR_WORKERS`, `SDR_TIMEOUT` | parallel cases, at most 8; seconds for one ngspice run, 600 by default |
| CK-1 | `not run` until a reviewer has read the clock list and set `SDR_CLOCK_REVIEW` to the token the skip prints |

## Proofs that a check can fail

Each script runs checks on a case that must pass and one that must fail, and
its exit status is the verdict.

| Script | Covers |
|---|---|
| `fullproof.py` | every limit, on synthetic transients with real AC and noise runs; `--long-check` for the pre-order check |
| `maintenance_proof.py`, `host_proof.py`, `peak_proof.py` | close spectral lines, the drive sense, the host correction, the DAC load peak |
| `sample_proof.py`, `sampler_proof.py` | the sample the interface lists and its repeats |
| `review_proof.py` | the faults reviewers found, on circuits; takes case names; hours |
| `circuit_proof.py`, `link_proof.py`, `base_proof.py` | runner selection, the link model, the third filter |

`behavioural/run.sh` is not a proof: it runs the suite on a seeded circuit
simulation and is expected to fail.
