# HF SDR shield

The working files of the HF I/Q shield. What is known, decided and open is in
[docs/sdr-shield.md](../../docs/sdr-shield.md), and the work and its gates in
[docs/sdr-shield-plan.md](../../docs/sdr-shield-plan.md); this folder holds what computes
or simulates it. **Nothing is laid out or built.**

| path | what |
|---|---|
| `phase1.md` | SDR-1's first review: the AFE rules as they apply, requirements, risks, floorplan |
| `budget/level_budget.py` | receive gain, noise, overload and loopback attenuation, by arithmetic |
| `sim/rx_switch.py` | block 2a: the receive switch, in numpy and in ngspice |
| `sim/rx_amp.py` | block 2b: the receive amplifiers, with TI's model |
| `sim/tx_mix.py` | block 2c: the transmit mixer |
| `sim/tx_drive.py` | block 2c: from the DAC pin to the mixer, with TI's model |
| `sim/rf_filter.py` | block 2d: the RF low-pass, solved together with the switch |
| `sim/rf_module.py` | block 2d: the first board's two filters, 6.765 to 14.35 and 13.553 to 29.7 MHz, chosen by jumpers, AM band blocked |
| `bom/cost.py` | what a board costs, by the AFE's rules; writes `cost.md` and `cost.json` from `prices.csv` |
| `results/` | what the simulations wrote; never edited by hand |

A figure quoted in the document comes from a script here, so that it can be run
again when a part changes. The tests are `tests/test_sdr_*.py`:
they hold each script to closed forms or a second method, and the stored results
to the code.
