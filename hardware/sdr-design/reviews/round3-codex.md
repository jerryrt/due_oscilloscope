# Step 5 decision

**A — stop. B — stop.** Keep the [limits](docs/sdr-requirements.md). Price a simpler design before restarting. [Verified](work/notes.md) means recalculated or rerun, never bench-tested.

## Blocking findings

**BLOCKING · both · CO-1 · verified.** The owner's cost ceiling is a need. $20 per board at five includes assembly, PCB and connectors. [JLC Economic](https://jlcpcb.com/help/article/pcb-assembly-price) confirms $8.18 setup, $1.53 stencil, $3.07 per Extended type and $0.0016 per SMT joint. Pre-reflow is separate.

- **B** totals $29.19, or $25.34 even excluding estimated LCSC rows and related fees. I confirmed [coils](https://jlcpcb.com/partdetail/Sunlord-SDWL2012CR22JSTF/C49816) at $0.0611 each for 190, [mixers](https://jlcpcb.com/partdetail/MC1496BDR2G/C512980) at $0.2771 each for 20 and [header packs](https://treedix.com/products/treedix-2-sets-of-stacking-headers-pins-kit-stackable-female-headers-compatible-with-arduino-mega-256028pcs-in-total) at $7.99. Reduce feeder count and avoid boost. Omitting calibration is justified.
- **A** sums to $17.36 without calibration. JLC's [switch](https://jlcpcb.com/partdetail/TexasInstruments-SN74CBTLV3253DR/C543079) ($3.4858 each at five versus $0.56) and [coils](https://jlcpcb.com/partdetail/Sunlord-SDWL2012CR56JSTF/C279898) ($0.0747 each, 910 shown versus 53 reported, 75 needed) bring that partial estimate to $20.09 plus $0.08 calibration. Machine-fit selectors per MC-12. Get a complete quote including [headers](https://www.ebay.com/itm/172798484305) ($6.99 per ten), feeders and inspection.

**BLOCKING · both · TX-1/TX-6 · verified models.** For low-power operation, TX-1 sets 0 dBm into 50 Ω. The ±2 dB margin applies after correction through 100 kHz. [A](work/level.out) spans −4.09 to +0.91 dBm at 0.85 V, missing both ends by 0.50 dB when centred. Scaling B’s fixed BASE output by [modelled mixer gain](work/B/sim/level.cpp) across clock and filter extremes gives −3.61 to +0.84 dBm at +10 kHz. Stabilize conversion gain and retest with the [single allowed drive](docs/sdr-interface.md).

**BLOCKING · A · verified.** Buying the mixer is a need. A builds the mixer from a [multiplexer](https://www.ti.com/lit/ds/symlink/sn74cbtlv3253.pdf), clock and capacitors. CK-1 requires rated inputs. Switch timing cannot establish a 91 MHz select rating. At 118.8 MHz the flip-flop has 0.22 ns setup and zero hold margin. Use a rated mixer. B's [MC1496](https://www.onsemi.com/pdf/datasheet/mc1496-d.pdf) qualifies, though 300/80 MHz bandwidths are typical. Verify loaded bias and gain.

**BLOCKING · A · RX-8 · verified screen.** The filter decision requires AM blocking with a 30 dB floor. With switched 220 Ω legs at tolerance corners, [1.705 versus 6.765 MHz](work/A/rxsim.py) gave LOW 28.0 and BASE 28.5 dB. Switching in 50 Ω on receive restored 36.3 and 35.3. Recheck gain and noise.

## Other findings

**Not blocking · TX-3 · verified.** Failed circuit fixes justify BASE at 6.765 MHz under the filter decision. LOW alone gave A/B −18.2/−18.8 dBc against the 40 dB floor through 200 MHz. Outside the test points at 8 MHz [A](work/gap.py) and [B](work/B/sim/gap.cpp) risk −25.6/−20.1 dBc. Improve mixer balance.

- [A reproduced](work/full.out) −62.4/−50.1/−54.3 dBc with datasheet [flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc74a.pdf) and switch delays but few combined ±5% corners, one offset per band and ideal drivers. [Coils](https://www.sunlordinc.com/uploads/files/20221118/SDWL-C_Series_of_Wire_Wound_Chip_Ceramic_Inductor.pdf) allow 1.9 Ω each versus 0.95 modelled on BASE. [Nine runs](work/stress.out) adding 41 pF switch loading, loss and detector retained ≥55.8 dB rejection. Repeat with real drivers, coupling and all ±2 MHz windows.
- B's 45–55% duty and 1.5 ns edges at 5 pF fit [Si5351](https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/data-sheets/Si5351-B.pdf). Its timing-independent ±5.5% filter bounds reproduce at −43.1/−43.5/−47.0 dBc and survive [higher coil losses](work/B/sim/stress.h) at −42.4 worst. Verify 0–5.25 V drive and parasitic bypass below 0.74 mV peak for the original bound.

**Not blocking · verified screens.** A’s PR-1 model omits RF, DACs and summed control currents. Its reset pull-up enables power. Add hardware mute and power-off isolation. B gives −0.177 to 3.432 V using [typical charge](https://www.ti.com/lit/ds/symlink/tmux1574.pdf). Test actual ramps and +10 dBm backfeed including A2 against −0.2 to 3.45 V and 100 µA total unpowered. A’s [detector](work/det.out) sees −40 dBc faults at 1.28–1.40 mV. Verify nulls and summed TX-8 leakage against −40 dBm with tone enabled.

**Not blocking · verified arithmetic.** B leaves 2.9 mA under PW-1 at 75% boost efficiency and 1.62 pF under TX-4. Check burst current, PW-4 noise and wiring. Both need RX-5 clipping checks at 3.20 V reference versus 3.25 V crest.

## Owner only

**Changes the outcome** for A’s mixer eligibility only. Count a switch as a bought mixer? Recommend no.

**Confirmation only.** Accept individual screens at nominal supply, combined extremes across conditions, three-point RX-1 gain/tuning, nominal/worst link pairs and sampled frequencies? Recommend yes to each, documenting gaps.
