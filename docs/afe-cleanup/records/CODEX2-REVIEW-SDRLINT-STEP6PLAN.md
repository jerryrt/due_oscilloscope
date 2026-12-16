## A. Commit `5783b333` — SDR lint

**Blocking findings: none.** The commit satisfies x1’s recorded request.

| Check | Result | Permanent regression coverage |
|---|---|---|
| SY-9 text anchor and legacy Board rules form | Both accepted | Yes |
| Missing or duplicate anchor | L6 rejected | Yes |
| SDR prefixes and invalid IDs | Correctly scoped | Yes |
| AFE reference resolved only by SDR PR-1 | L6 rejected | Yes |
| Cross-namespace redirect | Rejected | Yes |
| Interface and requirements caps | 17,000 and 11,000 bytes inclusive | Yes |
| SDR decision header and 11-cell structure | Malformed tables rejected | Yes |
| Unique ascending SD IDs and ledger agreement | Violations rejected | Yes |
| SY-10 standoff qualification | Retained and enforced | Yes |
| Default SDR exclusion | Preserved | Yes |

I independently removed the AFE PR-1 definition and inserted a PR-1 citation into SC-1. L6 reported `docs/afe.md:158 unresolved PR-1` despite the SDR definition.

I also reverted the anchor, SY prefix, both caps, SDR decision parser, ledger comparison, ordering and namespace protections individually in memory. The corresponding permanent fixtures failed.

### Verification

| Check | Result |
|---|---|
| Default lint | Exit 0 |
| `--sdr` | Exit 0 |
| Document tests | 180/180 passed |
| Depth-two PENDING, log and ledger fixtures | All passed in disposable Git repositories |
| Protected history | Eight edges, correct START |
| Commit scope | Four lint, fixture, test and report files |
| `git diff --check` | Clean |

**Non-blocking:** The SDR-specific L4 treatment of approval duties is a reasonable interpretation of PLAN’s owner-name prohibition. Personal names, historical attribution, dates and quotations remain checked. The permanent tests exercise synthetic SDR inputs and default exclusion. A dedicated positive CLI fixture for `--sdr` activation would strengthen coverage against accidentally disconnecting the flag.

No SDR document changed.

**APPROVE**

---

## B. `STEP6-PLAN.md` — execution plan

**Two blocking findings.** The proposed staging mechanics work, but the migration instructions need corrections before execution.

### Blocking

**B1 — V2 amendments lack unique migration ownership.**  
`STEP6-PLAN.md:41,59,64,72,84,92`

The handoff rule requires consumed amendment text to disappear in the same commit. Several later groups still depend on that text.

| V2 source | Groups claiming it | Recommended disposition |
|---|---|---|
| V:130, DF-3 and SM-6 | 3, 5 | Group 5 owns removal. Group 3 cites the retained amendment and D39 |
| V:132, SC-7 fit and recalibration | 4, 7, 8 | Group 4 owns migration. Later groups cite migrated SC-7 and its evidence |
| V:78,92, reference changes | 4, 6, 11 | Groups 4 and 6 own the respective amendments. Group 11 consumes their migrated definitions |
| V:22, combined range rule | 4, 6 | Group 6 owns the V2-6 definition and redirect. Group 4 prepares its scope-side destination |

Assign one removal commit per source row and identify every secondary consumer. Preserve the original source locator in subsequent clause tables. Also assign explicit destinations for V:27–30’s derivation/disagreement procedure, V:106’s freed D40 pin and V:57’s cheapest-compliant-part duty.

**B2 — The SC-11 retirement leaves contradictory process instructions.**  
`STEP6-PLAN.md:119–121`

The plan identifies all four P citations that would fail L6. However, `docs/afe-plan.md:141,149` still directs fitting the ±1.25 V stage and range switch and evaluating that range to complete round 1.

Those instructions contain no SC-11 token, so the citation lint misses them. They contradict D18 and V2-7 and would remain operational after the proposed retirement.

Include both clauses in group 12’s narrowly scoped process corrections and clause table. Retain the broader process migration for step 9.

### Coverage and staging

| Review item | Result |
|---|---|
| A sections 1–16 | All represented |
| Existing A requirement IDs | All 98 accounted for, including 13 held LR rows |
| V2 issued requirement IDs | All 12 accounted for |
| Over-cap inventory | Independently confirmed 48 A and 19 V candidates |
| Source decisions | All 33 D and 18 D-V2 redirects accounted for |
| PENDING arithmetic | Correct |
| LR staging | Correctly deferred to step 8 |
| D39 dispositions | Substantially correct for both boards |
| V2 amendment ownership | **Blocking B1** |

I simulated the proposed ID migrations, redirects, staging removals, pending cost amendment and SC-11 withdrawal in memory using simplified replacement requirements. All thirteen structural checkpoints passed the current lint.

The independently reproduced staging counts were:

```text
170 → 119 → 119 → 114 → 103 → 99 → 90 → 79
    → 65 → 50 → 28 → 23 → 22 → 21
```

The remaining 21 entries are exactly 13 LR IDs and eight file entries. The simulation validates structural feasibility, without establishing semantic equivalence of future drafted requirements.

### Clause preservation and cap feasibility

The proposed clause table is strong. Parent SHA, original and destination locators, independent enumeration, bidirectional reconciliation and numerical comparison address the earlier AW-3 failure mode.

Three refinements are advisable:

- **SC-11 history:** Complete its evidence inventory before retirement. New log entries mentioning withdrawn SC-11 will fail L6 even when appended before the withdrawal, because the historical exception stops at START. Use original source locators and D18 for later evidence.
- **V §5:** Explicitly preserve remaining live documentation-package and silk obligations through 6b. A pointer to historical material alone cannot discharge a live obligation under the draft’s own clause rule.
- **Cross-file consistency:** Resolve the tension between A:81’s calibration-only ladder reads and PA-8’s between-capture and optional streaming reads. V:108 expressly preserves AREF tracking.

The **48.1 kB projection** adds up correctly. CAPFIT supports it as an optimistic target. Its middle scenario remains approximately 65–73 kB. The proposed actual-draft trial and repeated projected-final measurements are essential. The hardware.md and P ratchet risks are correctly identified.

### Owner questions

| Question | Classification | Review |
|---|---|---|
| 1. Independent warm-up threshold | **Changes the outcome** | Genuine unresolved limit. D39 explicitly flags PA-3 and VT-18. Recommend yes to preserving the former numerical criterion, subject to owner confirmation of the two distinct measurements. |
| 2. VT-23 residual exceeding 0.1% | **Changes the outcome** | Genuine acceptance-limit question. D39 C8 accepts the calculated stack overrun. A:324 and V:166 still impose a measured residual criterion. Recommend no automatic waiver. |
| 3. PR-4 absolute connector guarantees | **Changes the outcome** | Conditional reserved limit and protection question. D39 C6 leaves the voltage reference points unresolved. Recommend no absolute guarantee without reconciliation. |
| 4. Delete AN-4 and PW-7 duties | **Confirmation only** | The recommendation to preserve verification follows existing obligations. Close with the cited source duties unless an actual deletion or scope change is proposed. Such a change would require owner authority. |
| 5. Lower PW-6 to 4.40 V | **Changes the outcome** | Genuine reserved limit, already deferred under Q6. Recommend retaining 4.50 V and the verbatim exception. It need not block step 6. |

The draft should distinguish active owner decisions from conditional escalation and already-deferred questions. Questions 1 and 2 deserve priority.

### Other non-blocking findings

- **Stale entry gate, lines 11–12:** Commit `5783b333` has resolved the described SDR lint failure. Update the baseline and record the passing `--sdr` command. Written x1 acceptance remains outstanding.
- **x1:** All 21 bindings are correctly partitioned into five PW, eight MC and eight LR IDs. Preserve SY-9 and coordinate retirement of the SY-10 exception and anchor after reaching main.
- **History:** The merge-only procedure, synchronized baseline refreshes and rehearsal before committing are sound. Reject any plan to repair an invalid committed transition with a later corrective commit.
- **Effort:** The group estimates total **38.5–54 author-hours**, approximately 4.8–6.75 eight-hour days. The draft’s 5–7 days is more credible than PLAN’s 3–5 given the clause inventory, provenance work and thirteen checkpoints. Three rounds with two reviewers represent up to 78 reviewer assignments, additional to author effort.

The draft is structurally close. Resolve B1 and B2 before authorizing execution.

**BLOCKING**