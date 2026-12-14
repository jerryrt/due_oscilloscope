# SDR shield designs

Step 5 of [the workflow](../../docs/design-workflow.md), architecture, for
[the requirements](../../docs/sdr-requirements.md). Each design was written by
an agent that saw neither the other nor the tests. Every figure in them is
the designer's own, from simplified models; nothing is built.

| Directory | Is | Now |
|---|---|---|
| `a/` | switch-chip mixer, three filters | in step 6, circuit design |
| `b/` | four bought mixer chips | stopped and archived |
| `reviews/` | the independent reviews of step 5 | |

The reviews were of 20 USD and 2 dB; the limits are now 25 USD and 3 dB. B
had one more round against them and still fails on its author's own figures,
which were not reviewed: 27.61 USD a board, transmit level up to 6.59 dB
off, 111 mA against PW-1's 100, and receive clipping.

The scripts are beside each proposal, as their authors left them.
