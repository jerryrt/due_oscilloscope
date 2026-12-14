# The acceptance suite

Tests [the requirements](../../../docs/sdr-requirements.md) on a delivery in
the form [the interface](../../../docs/sdr-interface.md) fixes.

| Also here | Says |
|---|---|
| [coverage.md](coverage.md) | what each limit simulates, and its bench measurement |
| [problems.md](problems.md) | what a verdict does not establish |

## Running

From the repository root, with ngspice on `PATH`:

```sh
export SDR_DESIGN="$PWD/hardware/sdr-acceptance/stand-in"
S=hardware/sdr-acceptance/suite-a
.venv/bin/python -B $S/check.py                             # the files
.venv/bin/python -B $S/run.py -m 'file or calculation'      # seconds
.venv/bin/python -B $S/run.py --estimate                    # hours a full run needs; takes minutes
.venv/bin/python -B $S/run.py --quick                       # screening, not a verdict
.venv/bin/python -B $S/run.py                               # the whole suite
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
| `fullproof.py` | every limit, on synthetic transients with real AC and noise runs; `PROOF_DIR` makes it resumable |
| `review_proof.py` | the faults reviewers found, on circuits; takes case names |
| `circuit_proof.py`, `link_proof.py`, `base_proof.py` | runner selection, the link model, the third filter |

`fullproof.py`, `circuit_proof.py` and one case of `review_proof.py` cannot run
here: `prove.py` looks for the stand-in under a path that does not exist.

`behavioural/run.sh` is not a proof: it runs the whole suite on a seeded circuit
simulation, is expected to fail, and has never completed.
