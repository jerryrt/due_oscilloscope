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

Not done: a full run on any design, an independent fine-step check of the
DAC calibration, a full radio-link validation, and third-filter support.
`suite-a/review_proof.py` has not been run to its end from this directory.
A full run is projected to take many hours.
