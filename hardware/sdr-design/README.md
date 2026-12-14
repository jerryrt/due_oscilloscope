# SDR shield designs

Designs for [the requirements](../../docs/sdr-requirements.md), by
[the workflow](../../docs/design-workflow.md). Each design was written by
an agent that saw neither the other nor the tests. Every figure in them is
the designer's own, from simplified models; nothing is built.

| Directory | Is | Now |
|---|---|---|
| `a/` | switch-chip mixer, three filters | going on to circuit design, reviews split between go on with changes and stop; design work paused |
| `b/` | four bought mixer chips | stopped and archived |
| `reviews/` | the independent reviews of step 5 | |

`a/` and the reviews were written against 20 USD and TX-1 within 2 dB; the
requirements now say 25 USD and 3 dB. `b/` fails at those too, on its author's
own unreviewed figures: 27.61 USD a board, transmit level up to 6.59 dB off,
111 mA against PW-1's 100, and receive clipping. Each directory's scripts are
as their author left them, and links in `b/` point into its author's workspace.
