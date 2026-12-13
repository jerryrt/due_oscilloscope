# HF SDR shield

The working files of the HF I/Q shield. What is known, decided and open is in
[docs/sdr-shield.md](../../docs/sdr-shield.md); this folder holds what computes
or simulates it. **Nothing is laid out or built.**

| path | what |
|---|---|
| `budget/level_budget.py` | receive gain, noise, overload and loopback attenuation, by arithmetic |

A figure quoted in the document comes from a script here, so that it can be run
again when a part changes. `tests/test_sdr_level_budget.py` holds the budget to
a switch and a noise source simulated separately.
