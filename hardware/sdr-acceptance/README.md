# Acceptance tests for the SDR shield - unfinished, not frozen

No design may be worked against these yet. Two suites were written blind
to each other from [the requirements](../../docs/sdr-requirements.md) and
[the interface](../../docs/sdr-interface.md), then reviewed. Two fresh
reviewers found that neither can be frozen:
[one](reviews/2026-12-13-codex.md), [the other](reviews/2026-12-13-claude.md).

| Directory | Is |
|---|---|
| `stand-in/` | a circuit that meets no requirement, for running a suite |
| `suite-a/` | the better base, by both reviews |
| `suite-b/` | the second suite |
| `reviews/` | the two independent reviews |

Not done in either: a full run, a validated link test, and a full
worst-case proof for most limits. A full run is projected at 25 to 250
hours.
