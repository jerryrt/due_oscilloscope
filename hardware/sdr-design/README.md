# SDR shield designs

Designs for [the requirements](../../docs/sdr-requirements.md), by
[the workflow](../../docs/design-workflow.md). Each design was written by
an agent that saw neither the other nor the tests. Every figure in them is
the designer's own, from simplified models; nothing is built.

| Directory | Is | Now |
|---|---|---|
| `a/` | switch-chip mixer, three filters; circuit in `a/delivery/`, figures in `a/results.md` | circuit passed independent review for PCB layout on 2026-12-23, on sampled simulations; not yet run on the acceptance suites; no layout. Open bench and software work is in `a/bench-and-software-todo.md` |
| `b/` | four bought mixer chips | stopped and archived |
| `reviews/` | the independent reviews of step 5 | |

The reviews in `reviews/` and `b/` were written against 20 USD and TX-1
within 2 dB; the requirements now say 30 USD and 3 dB. `b/` fails on its
author's own unreviewed figures: transmit level up to 6.59 dB off, 111 mA
against PW-1's 100, and receive clipping. Each directory's scripts are
as their author left them, and links in `b/` point into its author's workspace.
