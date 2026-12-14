# progress (end of the last run)
Run: `SDR_DESIGN=<dir> <venv python> run.py [--only ID,ID] [-o results.json] [--no-estimate]`; `estimate.py`; `check.py <dir>`; `proof.py [ID ...]`; `fixes.py`.
Env: SDR_BUDGET_S (per limit, 1800), SDR_TOTAL_S (whole run, 43200), SDR_JOBS (cores), SDR_SIM_CAP (90), SDR_CACHE (.cache; empty = off).
Limits run cheapest first and results.json is rewritten after each one.

State per limit: coverage.md. proof.log is a history; its older lines are from older code.
Multitone against single tones on fixtures/ref: 1.2e-3 relative (magnitude and I/Q ratio, 10 and 100 kHz, one gain, one sign).
Transmit step, one case at 6.765 MHz: h=1 against h=0.5 moves the wanted line 0.15 dB and the numerical floor of the unwanted sideband from 72 dB to 153 dB below the signal; near a limit the half-step check will report not run.

## Projected full run: far over 12 h
Method: one ngspice run of each kind at 6.765 MHz under load (tone 16 s, transmit 15 s), times hand-counted runs per case, 30 varying values, 6 combined sets, 8 parallel.
RX-1,3,4,5,6,8,10: about 18 h. TX and LK-1 by the same arithmetic: about 75 h. RX-7: about 6 h from an earlier 32 s run. PR-1: unknown. Total about 100 h.
Higher carriers need up to 4.4 times the points, so expect about 2.5 times that (scaled, not timed). The cores are not free while the other writer runs.
estimate.py does not time TX or LK-1 to the end within 2 minutes; those figures are arithmetic.

Not done: fit in 12 h; PR-1 and RX-7 cases; re-proof of TX, RX-5, RX-6, LK-1; a hand-worked worst corner for the procedure.
