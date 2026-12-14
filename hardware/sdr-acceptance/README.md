# Acceptance tests for the SDR shield - unfinished, not frozen

Not frozen. Designs are being worked at the architecture step without
seeing these tests, and must pass the frozen suite before anything is
ordered. Two suites were written blind to each other from
[the requirements](../../docs/sdr-requirements.md) and
[the interface](../../docs/sdr-interface.md). `suite-a/` is the one carried
forward; it has since been attacked by two fresh reviewers and repaired.

| Directory | Is |
|---|---|
| `stand-in/` | a circuit that meets no requirement, for running a suite |
| `suite-a/` | the suite carried forward |
| `suite-b/` | the second suite, not maintained |
| `reviews/` | the independent reviews, by date |

The third filter is supported. Not done: a run on circuit simulations,
which is projected at over 2,000 hours and so is not practical as the suite
stands, and `suite-a/review_proof.py` run from this directory. The writer's
commands and paths in `suite-a/` assume its own workspace, where the suite
was the directory `acceptance/`.
