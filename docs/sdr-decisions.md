# HF SDR shield: decisions

Why the [requirements](sdr-requirements.md) are what they are. The rows there
state the rules; nothing here is needed to know what to build. Entries are only
added. Owner's words are verbatim.

| ID | Date | By | Kind | Question | Decision | Reason | Owner's words | Affects | Supersedes | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| SD-1 | 2026-12-13 | owner | ruling | What is the shield? | set the radio and its ground rules | a radio link is the aim of the modulation work | not recorded | SY-1 to SY-5, SY-7 to SY-9, SY-11, SY-19 | none | live |
| SD-2 | 2026-12-13 | not recorded | ruling | What limits does a first design meet? | first set of limits | a starting point, before review | not recorded | TX-1, TX-4 | none | superseded in part by SD-15 |
| SD-3 | 2026-12-13 | owner | ruling | Transmit width, carrier range, mixer loss | transmit reaches as far as receive protects; carriers are the filters' range; no switch-loss limit | 1 MHz sat beside a blocked AM band; a loss limit assumed one kind of mixer | not recorded | RX-1, RX-2, RX-4, TX-5 | none | live |
| SD-4 | 2026-12-13 | not recorded | ruling | Does the level hold across the transmit width? | added a level limit | a design could reach the edge only very weakly and pass | not recorded | TX-6 | none | live |
| SD-5 | 2026-12-13 | review | ruling | What figures do the limits lack? | three rounds of two reviewers set them; cost ceiling 20 USD | tuning, silence, temperature, overload and the link test had none | not recorded | RX-3 to RX-10, TX-2, TX-3, TX-5 to TX-8, PR-1, LK-1, CK-1, SY-9, SY-11, SY-12, SY-24, CO-1 | none | superseded in part by SD-15 |
| SD-6 | 2026-12-13 | owner | ruling | What can a test leave untried, and who is it for? | sampled pass; a slewing figure; FM whip; beginner friendly; low power | two writers could not test or read several limits alike | "settle on the antenna choice: FM whip for bench and same room only."; "another three rounds, keep this in mind, beginner friendly, low power OTA" | RX-5, SY-12 to SY-14, SY-18, SY-23 | none | live |
| SD-7 | 2026-12-13 | owner | ruling | Is the test code beginner friendly too? | no, the board only | a suite is code, not something the builder assembles | "no, over reached, test suites is code here, not for beginners." | SY-14 | none | live |
| SD-8 | 2026-12-13 | owner | ruling | Does the shield need mounting holes? | none | the stacking headers carry it | "mounting holes are not needed, confirmed." | SY-10 | none | live |
| SD-9 | 2026-12-13 | agent | reading | How is a run made to finish? | random combinations only where no time-domain run is needed | the full run could not finish | not recorded | SY-23 | none | live |
| SD-10 | 2026-12-13 | owner | ruling | May a full test run take any time? | yes | the result matters | not recorded | none | none | superseded by SD-14 |
| SD-11 | 2026-12-14 | owner | process | What does the owner approve? | only the finished design, before the board house | independent review covers the steps before | "yes, I only decide when all the design is ready for manufacturing, send the design to JCL. other than that, use current ruling to forward the project." | SY-19 to SY-22 | none | live |
| SD-12 | 2026-12-14 | owner | ruling | Keep TX-3 at 40 dB at 6.765 MHz, and allow a third filter? | 40 dB stays; a third filter is allowed | the second harmonic is inside the lower filter's passband | "yes to both" | SY-6 | none | live |
| SD-13 | 2026-12-14 | owner | ruling | Can the board calibrate itself? | wanted, with the parts already there | leakage and image can be nulled without an outside receiver | "tx/rx side calibration, with existing main components, yes" | SY-15, SY-16 | none | live |
| SD-14 | 2026-12-14 | owner | ruling | Is a run of thousands of hours acceptable? | no: compute faster and sample less | a hobby project needs reasonable coverage | "two ways, use both. a reasonably good coverage for this hobby project. and even for a more serious one, this test time is not accepted" | SY-17 | SD-10 | live |
| SD-15 | 2026-12-14 | owner | ruling | Cost, TX-1 tolerance, switch chip as mixer | 25 USD, 3 dB, the chip may mix with a derived rating | three points stopped the architecture step | "yes to both. and cost to 25 USD per unit for the first batch of 5" | CO-1, TX-1, SY-7, CK-1 | SD-5 (cost), SD-2 (TX-1) | live |
| SD-16 | 2026-12-14 | owner | process | Can design go on while the documents are hard to read? | no; all design paused until the documents are good | they had grown too long to trust | "no, you have the same document issue. pause all design work, work on it for your parts. until the documents is in good shape, no more design work." | none | none | live |
| SD-17 | 2026-12-13 | agent | reading | Part screening | parts alone at 25 °C (35 °C for drift) and 5.0 V; the combined case at every temperature and supply | run time | not recorded | SY-23 | none | open |
| SD-18 | 2026-12-13 | agent | reading | Is RX-1 more than gain and tuning at three carriers? | RX-1 passes where those hold | no other limit is tied to the range | not recorded | RX-1 | none | open |
| SD-19 | 2026-12-13 | agent | reading | Does LK-1 run on every combination of parts? | nominal units, and two units made of the largest errors | run time | not recorded | LK-1 | none | open |
| SD-20 | 2026-12-13 | agent | reading | Are ranges judged continuously? | at the points the interface lists | a simulation samples | not recorded | RX-1, RX-3, RX-6, RX-8, RX-9, TX-5 to TX-7 | none | open |
| SD-21 | 2026-12-14 | agent | fault | Nothing tests the detector pin's protection | none | PR-1 and the interface's edges do not name the pin | not recorded | SY-16, PR-1 | none | open |
| SD-22 | 2026-12-14 | agent | fault | RX-8's bench row has no signal source | none | the Due's DAC cannot make the upper tones and the other shield's filters block them | not recorded | RX-8 | none | open |
| SD-23 | 2026-12-14 | agent | fault | Full scale passes the reference and the clipping level | none | 1.65 V ± 1.6 V passes a 3.2 V reference and the 3.15 V at which a figure is rejected | not recorded | RX-5, RX-6 | none | open |
| SD-24 | 2026-12-14 | agent | question | RX-4: any 25 kHz, or the interface's four bands? | the four bands are in use | unclear wording | not recorded | RX-4 | none | open |
| SD-25 | 2026-12-14 | agent | question | RX-4: what where a datasheet gives only a typical figure? | typical is in use | unclear wording | not recorded | RX-4 | none | open |
| SD-26 | 2026-12-14 | agent | question | TX-1: at which offsets, before or after correction? | the suite judges 10, 30 and 100 kHz after correction, and TX-6 sweeps the rest | TX-1 names no offsets | not recorded | TX-1 | none | open |
| SD-27 | 2026-12-14 | agent | question | PW-1: is the 100 mA an average or a peak? | the average is in use | unclear wording | not recorded | SY-9 | none | open |
