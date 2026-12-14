# Final run

**The 12-hour target is missed.** The stand-in projection for 30 varying
values is **25.38 h** on eight available cores or **39.16 h** using elapsed
times under the observed load. No full run was attempted. The previous
220 h figure was serial and measured under different load.

From the workspace root with a trusted design directory

    export SDR_DESIGN=$PWD/hardware/sdr-acceptance/stand-in
    PY=.venv/bin/python
    "$PY" -B acceptance/check.py
    "$PY" -B acceptance/run.py -m 'file or calculation or short'
    "$PY" -B acceptance/run.py --estimate
    "$PY" -B acceptance/run.py --quick
    "$PY" -B acceptance/run.py

The last command times the decks first. SDR_WORKERS sets the worker
count from 1 to 8, default 8. Use -k test_name to isolate a limit.
The runner replaces acceptance/results.json after each test. The saved
file is the stand-in cheap selection above, five passed in 28.55 s,
18 deselected. Quick transient screens never certify. The 12-hour
clock includes estimation. Each ngspice process has an 85 s ceiling.
Timeouts, missing required data and incomplete campaigns withhold a
verdict. Measured violations can remain visible as observed_failure.

## Evidence

See coverage.md for the evidence by ID, proofs.md for hand calculations
and problems.md for assumptions. The static checks and TX-4 have full
stand-in runs and both fixture outcomes. Circuit screens distinguished
both outcomes for RX-1, RX-3 through RX-8, RX-10 and PR-1. Analytic
traces exercise both outcomes for the grouped RX sweeps, TX spectra,
TX-8 and V5. The broken TX spectrum circuit proof was stopped during
calibration. Only the clean spectrum circuit proof finished.
LK-1 only ran a clean model and cannot certify. No complete
transient sampling, hardware checks or independent review took place.

    "$PY" -B acceptance/sampler_proof.py
    "$PY" -B acceptance/validate_run.py
    "$PY" -B acceptance/regress.py
    "$PY" -B acceptance/fastproof.py
    "$PY" -B acceptance/speedproof.py
    "$PY" -B acceptance/tone_proof.py
    "$PY" -B acceptance/prove.py delivery cost clock load tuning
    "$PY" -B acceptance/prove.py carriers image noise receive blocker recovery flat protection spectrum

validate_run.py deliberately displays a failed pytest case and checks
the recorded failure. Circuit proofs are slower. Some were run before
the last cache and export changes. Analytic tests were repeated after
those changes. The stand-in has no translating mixer.
