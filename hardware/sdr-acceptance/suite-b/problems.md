# Problems found, and the reading used

1. Run time. A full run does not fit 12 h: about 100 h by hand count. A limit that does not finish is `not run` (SDR_BUDGET_S per limit, default 1800 s; SDR_TOTAL_S, default 12 h, for the whole run).
2. Half step: at nominal parts for each carrier and at each figure's worst case.
3. RX-4: `.noise` density taken as V/rtHz (ngspice default, check).
4. RX-7: "the same tone with no 0 dBm tone before it" is a second run; clipping judged in the measuring windows.
5. TX-4: each pin is held at 1.65 V through 1 kH so the AC current sees the pin alone.
6. CO-1: parts = sum of price over parts.csv rows, one of each ref.
7. CK-1: every header.csv row whose direction is not `in`/`input` must be in clocks.csv, else fail.
8. No I/Q sign convention: polarity found once per design; -f goes through the same correction as +f.
9. "Worse end of each value and sign": noted per carrier and figure name (gain, pin, band, side).
10. TX-1 has no sweep of its own; it uses TX-6's offsets. Screening uses 10, 30, 100 kHz.
11. Two settling windows that give different verdicts make the limit `not run`. V5, RX-7, PR-1 and the file checks are not windowed.
12. PR-1: DC sources and transmit tones ramp; clock sources in the drive file do not.
13. LK-1 worst units: every screening and combined case feeds the largest errors; the combined case's ends are a majority vote. Distortion is a cubic on I and on Q from the 30 kHz third harmonic.

## Speed choices (ours, not the interface's)
14. RX-3 and RX-10 put all offsets of one sign in one transient, each tone peak-phased (Newman). RX-3 tones stay 20 dB below full scale. RX-10 uses a quarter of its single-tone level when more than 3 tones; it compares levels, so a circuit whose flatness depends on level would read differently. Halfway points are single tones. RX-1, RX-5, RX-6 and all TX limits keep single tones: there level and distortion are the thing measured, or the stated drive would be shared.
15. Time step: 10 points per cycle of the highest RF tone in receive, 12 per carrier cycle in transmit (2 ns for TX-3, which searches to 200 MHz). The half-step check is the only guard.
16. Screening, combined and random cases run in SDR_JOBS processes (default: all cores). Finished cases are cached in .cache (SDR_CACHE= turns it off; delete it after a run).
