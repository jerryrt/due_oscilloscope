# Acceptance tests for the SDR shield: not frozen

A design must pass the frozen suite before anything is ordered. No design has
been run through this one.

| Directory | Is |
|---|---|
| `stand-in/` | a circuit that meets no requirement, for running a suite |
| `suite-a/` | [the suite in use](suite-a/README.md) |
| `suite-b/` | a second suite, not maintained |
| `reviews/` | the independent reviews, by date |

What stands between it and a freeze: a full run on circuit simulations is
projected at over 2,000 hours, and [its limits](suite-a/problems.md).
