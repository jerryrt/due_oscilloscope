**Verdict: blocking.** `a627ddba` fixes the original reproductions, but L5/L10 still permit committed history violations to escape detection after one subsequent commit.

### Blocking

`doc_lint.py:72,527` compares HEAD against its first parent. The merge base lacks all three protected files.

| Committed mutation | At offending commit | After unrelated commit |
|---|---|---|
| Remove then re-add `file docs/hardware.md` | L5 rejects | **Passes** |
| Same, refreshing PENDING copies together | L5 rejects | **Passes** |
| Change one log byte and refresh baseline | L10 rejects | **Passes** |
| Alter ledger and refresh baseline | L5 rejects | **Passes** |

The six permanent history fixtures cover stale copies and immediate-parent violations. None covers the additional commit.

**Required fix:** validate intervening committed transitions from the applicable history boundary, with permanent multi-commit regression fixtures.

### Prior findings

| Finding | Result | Permanent fixture |
|---|---|---|
| L5 / Opus B1 — altered D5 or stub | Fixed, both rejected | `source`, `stub`, `v2-source`, `log` |
| L5 — compact second `\|D1\|` table | Fixed | `compact`, `compact-log` |
| L5 — new three-column VT-6 | Fixed | `vt-6`, `vt-12` |
| L5/L10 / Opus B2 — committed history | **Partial, blocking** | Immediate parent only |
| L6 — broken LR-1 before valid redirect | Fixed | `shadow`, `duplicate-redirect` |
| L1 — first header cell | Fixed | `first-header` |
| L2 — lowercase sentences | Fixed | `lowercase` |
| L3 — date trailing garbage | Fixed | `date-tail` |
| L4 — month-name date | Fixed | `month-name`, `day-month` |
| L6 / N3 — citations in links files | Fixed | `links` |
| L7 — reversed input order | Fixed, clean | `order` |
| L8 — fenced heading | Fixed | `fenced-anchor` |
| N1 — withdrawal of issued ID | Fixed, withdrawal accepted and repeat rejected | `withdrawal`, `withdraw-reuse` |
| N2 — V2:72 D38/D39 designators | Fixed, nonexistent replacements also pass | `designators`, `source-decision` |
| N5 — multiple Supersedes targets after “for” | Fixed, later targets checked | `after-for` |

I independently disabled individual fixes and confirmed the corresponding regression fixtures failed, including frozen-row comparison, log priority, compact duplicates, VT exemptions, redirect shadowing, designators, withdrawal and parent-history comparisons.

### Non-blocking and deferred

- **Stale decisions:** PLAN now reflects D39, Q13=A, Q10 approval limited to step 2, and Q-A through Q-G. Four historical documents retain their original wording with supersession notices. Documentation corrections have no automated fixture.
- **N4:** All nine existing non-log AFE files remain size-exempt under PLAN §4 pending migration and fit review. The ratchet fixture exercises enforcement after removal.
- **N6:** L9 still executes `make_package.py`, accepted by the prior review. Package-source regression coverage remains.
- **SDR and X6:** Broader SDR enforcement awaits x1’s step-5 acceptance. MC-1’s standoff interpretation remains with x1. Step 8 remains held.
- **Migration exceptions:** LR-11/D30 remains staged until migration. PW-6 retains its scoped L2/L4 exception until Q6. Historical VT meaning and quotation provenance still require human review.

### Verification

| Check | Result |
|---|---|
| Default lint | Exit 0 |
| Exact x1 command | Exit 0 |
| Document tests, invoked directly on host | 107/107 passed |
| Commit scope | Nine files, exclusively cleanup documentation and document tests |
| `git diff --check` | Clean |

The sandbox rejected approval for a filesystem scratch clone. I used isolated in-memory copies and Git-format commit/tree objects for mutations, with simulated revision reads. I did not run the Docker suite or an on-disk committed-history reproduction. The original checkout remained untouched.