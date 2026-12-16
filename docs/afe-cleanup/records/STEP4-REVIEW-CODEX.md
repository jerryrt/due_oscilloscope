**Verdict: blocking.** Commit `80f9ef8a` passes its own tests, but I reproduced several false negatives against amended PLAN §4. The previous reviewer’s concern about L5 is valid.

### Blocking findings

| Check | Finding |
|---|---|
| **L5 — original decision** | `doc_lint.py:495–497` compares definition locations only. Replacing D1’s entire source row with divergent text passed. It never compares the source row with the frozen original. |
| **L5 — hidden duplicates** | `:151–154` skips VT-6 and VT-12 based on table shape alone. Adding a new three-column VT-6 definition in V2 passed. Adding a second D1 log table using `\|D1\|` without surrounding spaces also passed (`:184–191`). |
| **L5 — baseline history** | `:68–80,436–440` rejects reintroduction against a baseline or HEAD that already lacks the ID. However, once a reintroduction and corresponding baseline refresh are committed together, HEAD is self-comparison. There is no parent comparison to catch that regression. |
| **L6 — redirect shadowing** | `:474,486–490` collapses rows into a dictionary before resolving redirects. I added a broken LR-1 redirect immediately before the valid one. Both checks resolved through the latter and passed. |

These need permanent regression fixtures before acceptance.

### L1–L10 review

| Check | Result |
|---|---|
| L1 | Partial. Changing the first header cell from `ID` to `Other` passed. |
| L2 | Caps and ratchet work. Four lowercase-starting sentences passed the heuristic. |
| L3 | Field checks work. A new decision dated `2026-12-14nonsense` passed because only the first ten characters are parsed. |
| L4 | Partial. `March 3, 2026` passed as requirement text. |
| L5 | **Blocking**, as above. Ordinary third definitions and wrong-source pairs fail correctly. |
| L6 | **Blocking**, as above. Range expansion, ordinary redirects and x1 bindings work. Citation scanning also excludes files classified `links` (`:506–508`). |
| L7 | Works in the current configuration, with an ordering dependency described below. |
| L8 | Ordinary links and anchors work. A link to a heading existing only inside a fenced code block passed. |
| L9 | Snapshot hashes, manifest, both gate sources and package sources checked correctly. |
| L10 | Current baseline log bytes protected correctly, subject to the committed-refresh limitation above. |

I classify the additional parser and heuristic gaps as **non-blocking individually**, but they qualify the report’s coverage claims.

### L7 staging

The current ordering loads the log after A and V2, so `relationships()` at `:316` takes decision statuses from the log. I confirmed that `pending D-V2-2` fails.

The LR-11/D30 exception at `:339–340` works and ends when LR-11 leaves `PENDING`. However, reversing input order produced six false L7 disagreements. Explicitly prioritizing log rows would remove that dependency.

### Stale decision references

The authoritative dispositions are `afe-decisions.md:728,748,1282–1284` and the owner record at line 16. D-V2-2 and D-V2-3 are decided by D15/D19. D-V2-1 remains pending and D-V2-4 open.

| File | Stale locations |
|---|---|
| `PLAN.md` | 16, 64, 105, 107–108 |
| `DISPOSITION-V2.md` | 104–106, 130, 139–140, and the historical questions at 204–213, 235–243, 255–258 |
| `CAPFIT.md` | 52, 57, 75 |
| `INVENTORY.md` | 25 |
| `LEDGER-DRAFT.txt` | 210–211 |

Related resolved questions remain in PLAN lines 106, 109, 269 and 361 concerning 42/44 dB and D-V2-6. The earlier inventory and proposal documents are historical records. Their old wording should not guide migration. The new ledger correctly points to D39.

### Verified clean

- **Ledger:** All 175 previously issued or withdrawn draft IDs retained, plus D34–D39. Exactly 181 total, including all 13 withdrawals, VT-20–22 and checker-only LR-12.
- **Staging:** 110 requirement IDs, 51 decision IDs and nine file entries. All three fallback baseline copies match their current inputs byte-for-byte.
- **x1:** The exact STEP4-REPORT command exited 0. The binding set matches all 21 IDs at `sdr-requirements.md:20–21`, including both qualifications.
- **Fixtures:** All 67 deliberate breaks and five migration cases passed when invoked directly on the host. Each break reached its expected diagnostic. The `reopen` fixture tests adding D40, which was never pending, so it does not establish historical reintroduction protection.
- **Scope:** All 11 changed paths are ledger, report or test infrastructure. No design, frozen, AFE source, V2 source or SDR file changed.

I ran the default lint, x1 command, fixtures and independent in-memory mutations. I did not rerun the full Docker compatibility suite. No files were edited.