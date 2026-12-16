**Verdict: BLOCKING.** `9026350f` fixes both prior blocking reproductions, but two gaps remain against amended PLAN §4.

### Blocking

1. **L6 exceptions suppress unrelated citations on the same line** — `doc_lint.py:330–335`. Both of these passed independently:
   - After withdrawing VT-21, a live LR-1 requirement containing `VT-21 was dropped. Verify using VT-21.`
   - In the J602 plan, `CH1's D101 is a diode. See decision D101.`

   Scope exceptions to individual occurrences and add mixed-context fixtures.

2. **L5 stray decision detection is incomplete** — `doc_lint.py:511–518`. Both `## D1` in `afe.md` and a valid Markdown decision table without outer pipes in `afe-plan.md` passed. PLAN §4 prohibits decision sections and tables outside the permitted locations. Extend detection and add fixtures.

### Prior findings and regression coverage

| Finding | Round 3 | Permanent fixture |
|---|---|---|
| L5 frozen originals, stubs, compact duplicates, VT exemptions | Fixed | Yes |
| L5/L10 buried committed violations | Fixed | Yes |
| L6 LR-1 and log decision citations | Fixed | Yes |
| L6 redirect shadowing and links-file citations | Fixed | Yes |
| L1 header, L2 lowercase, L3 date tail, L4 month dates | Fixed | Yes |
| L7 input order and multiple targets | Fixed | Yes |
| L8 fenced anchors | Fixed | Yes |
| Withdrawal and reuse | Fixed | Yes |
| Historical withdrawal citations | Partial, blocking above | Basic cases |
| V2:72 designators | Fixed | Yes |
| Stray decision headings and tables | Partial, blocking above | Basic cases |
| Frozen-row diagnostic line numbers | Fixed | Yes |
| L7 hardcoded exceptions | Retained explicitly | Real-input test |

I reverted the history walk to immediate-parent checking in memory. **All four permanent buried-transition fixtures failed** as expected.

### Independent history reproductions

Using scratch in-memory libgit2 repositories with real Git objects, synchronized baseline copies and a merge base lacking the protected files:

| Committed violation | +1 unrelated commit | +2 unrelated commits |
|---|---|---|
| PENDING re-add | L5 rejected | L5 rejected |
| Log edit | L10 rejected | L10 rejected |
| Ledger edit | L5 rejected | L5 rejected |

Each identified the offending commit pair. Permanent depth-two coverage currently exists only for PENDING.

### PLAN §4 and non-blocking findings

- **History boundary:** `80f9ef8a` is the correct first joint snapshot. The pinned SHA fails closed if a rebase or squash removes it from HEAD’s ancestry. Rebasing only later commits preserves enforcement. Rewriting the boundary requires deliberate re-anchoring and review of the replacement snapshot. A squash loses intervening history permanently.
- **Baseline handling:** Sound for retained history. Working-tree and committed-copy equality complement the transition walk.
- **D-ID scope and withdrawal:** The amendments are reasonable, subject to the implementation gaps above.
- **L7:** D31 and D19 remain explicit special cases. Removing either independently failed the real-input test.
- Prior deferred items remain unchanged, including file-cap staging, SDR acceptance, X6 and package execution.

### Verification

| Check | Result |
|---|---|
| Default lint | Exit 0 |
| Exact x1 command | Exit 0 |
| Document tests | **125/125 passed** |
| `git diff --check` | Clean |
| Original checkout | Clean |

The sandbox rejected filesystem scratch-clone approval and normal pytest temporary-directory access. I used in-memory Git repositories and adapted temporary fixtures for the host pytest run. I did not run Docker. The original checkout remained untouched.