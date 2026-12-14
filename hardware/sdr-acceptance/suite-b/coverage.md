# Coverage
Cases per limit: engine.py (interface procedure). Status is for the code as it is now, on fixtures/ref.
"proved" = a pass and a fail seen on one nominal case (TX-4: the whole procedure). No limit but TX-4, CO-1 and CK-1 has had the whole procedure run.

| ID | Status | Measured how | Bench |
|---|---|---|---|
| CO-1 | proved (before the last speed changes, which do not touch it); whole procedure passes ref | sum of cost.csv, parts against parts.csv | - |
| CK-1 | the same | clocks.csv ratings, driven controls listed | design check |
| TX-4 | proved, whole procedure | AC admittance of each DAC pin | design check |
| RX-1 | proved | gain and lo_hz, 3 carriers | other shield |
| RX-3 | proved | multitone per sign, 2 gains | other shield |
| V5 | proved on one case; whole procedure not finished in 100 s under load | mean supply current | ammeter |
| RX-8 | proved on one case | transient, 5 tones + 2 halfway | scope on FILT |
| RX-9 | proved on one case; whole run passes ref | lo_hz from drive.py | other shield |
| RX-4 | pass only since the time step changed | .noise with folding | 50 ohm on the port |
| RX-10 | pass only since the multitone | multitone per sign | other shield |
| RX-5 | not proved since the new interface | compression and residue at 100 kHz | other shield |
| RX-6 | not proved since the new interface | excursion less no-input wave | design check |
| RX-7 | does not work: simulations over 90 s here; never completed a case | 15 windows after a 10 ms burst | scope |
| PR-1 | does not work: never completed a case | power states, ramps, diodes | scope, to 0 dBm |
| TX-1 2 3 5 6 7 | not proved since the new interface and step | one tone per run | RTL-SDR, attenuators |
| TX-8 | not proved since the new interface | summed line power | RTL-SDR |
| LK-1 | not proved since the new interface; full procedure never run | common 16-QAM link on a model | two shields |

No bench procedure is written beyond the last column.

## Hand answers, fixtures/ref
- Gain: a matched input A mixes to A at the offset, times 1000 or 31.62: 60.0 and 30.0 dB.
- Low-pass: 6th order Butterworth at 150 kHz: -0.03 dB at 100 kHz, -51 dB at 400 kHz. lpc 3n puts the corner near 92 kHz (RX-10, TX-6 fail); 0.2n near 356 kHz (RX-6 fails).
- RX-4: ADC 0.38 mV in 25 kHz over gain 1000 = 0.38 uV; two channels: 10log10(2*0.38e-6^2/200)+30 = -118.4 dBm. Measured -118.1. gh 5 adds 46 dB: -72.4.
- RX-8: 4th order high-pass at 4.5 MHz: 33.7 dB at 1.705 MHz, -0.16 dB at 6.765 MHz: 33.6 dB (measured 33.56).
- TX-4: 100 kohm and 10 pF pass; 1 kohm fails.
- TX-1: 0.527046 x 0.6 = 0.3162 V peak = 0 dBm less the hold droop.
- RX-3: gtc 0.005/K is 5 % at 35 C: 20log10(2.05/0.05) = 32.3 dB (measured 32.26).
- V5: 5 V over 1 kohm = 5 mA; over 20 ohm = 250 mA.
- CO-1: 5+1+1+2+1+1 = 11 USD; setup 40 gives 49.
- RX-9: 1 kHz rounding: 500 Hz error; 5 kHz rounding: 5000 Hz steps.
