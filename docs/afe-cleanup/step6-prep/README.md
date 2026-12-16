# Step 6 review packet · fit trial

**The proposed AFE requirements fit. The Due fact transfer does not yet fit.** This is a review copy for the first entry gate of the [execution plan](../STEP6-PLAN.md). It gives no authority to migrate, order, build, push or resume design.

Start with the [full requirements](afe-draft.md) and [x1 wording vote](x1-proposal.md). The December 17 x1 message accepts the 21 IDs and their scope only. Wording, split parts and redirect destinations still need written answers. The [December 17 ruling](../records/OWNER-2026-12-14-ALLYES.md) fixes the warm-up threshold independently of the tee fit. See PA-14 and VT-18, proposed log entry D40.

## Actual fit

Measured in UTF-8 bytes including newlines. Live inputs at `e09ac128` retain the A and V line numbers from `5783b333`. The size ratchets use the merge base with `origin/main`, `28913bf3`. The review copies have longer relative links so that they can be read here. Publication sizes use exactly the same content with links rebased to the proposed files in `docs/`.

| Destination | Live | Review file | Publication trial | Cap or ratchet | Remaining |
|---|---:|---:|---:|---:|---:|
| [afe.md](afe-draft.md) | 99,019 | 53,355 | 52,993 | 60,000 | 7,007 |
| [afe-v2.md](v2-draft.md) | 45,023 | 4,193 | 3,935 | 45,023 | 41,088 |
| [afe-rules.md](rules-draft.md) | absent | 13,544 | 13,526 | 25,000 | 11,474 |
| [hardware.md](hardware-append.md) | 38,505 | appendix 6,748 | 45,230 | 38,505 | **−6,725** |
| [afe-plan.md](p-trial.patch) | 17,466 | sizing patch | 17,059 | 17,387 | 328 |

- A exceeds the 48,100-byte estimate by **4,893 bytes** at publication and 5,255 bytes as stored here. Even the review copy has 6,645 bytes spare. The 33 decision links, 13 layout redirects, new split rows, anchors and full PW-6 text are included.
- Across A, the common rules and V, the largest non-exempt requirement cell is LR-41 at 360 characters. No non-exempt cell exceeds three lint sentences. PW-6 alone retains its original 1,461 characters and nine sentences under the existing Q6 exception.
- **End of 6b model: 72,694 bytes in A.** This intermediate model keeps A §11.1 verbatim, the §4 holding text, and MC-33–42 with full silk and package duties. It passes with the planned 13 LR IDs and eight file entries staged. Keep A staged until the actual step 7 and 8 transfers and fit checks succeed.
- **Step 7 hold.** The complete measurement appendix, including the separating newline, adds 6,725 bytes. Reconcile duplicate evidence with the existing hardware file, then remeasure. If the records still cannot fit, seek a reviewed ratchet change before removing that file entry. No increase is assumed.
- The P trial clears its initial 79-byte overrun. The zero-context patch is a sizing model, not an instruction to apply every hunk in G12. The single-range, switch and ladder changes at 57, 76, 79, 141, 147–149, 209–210 and 234 belong to the narrow correction. Review other changes, including old budget figures and process references, under step 9.
- Activating every remaining cap also exposes an unrelated existing `CLAUDE.md` overage of 3,983 bytes (107,553 against 103,570). That file remains staged. No file-size exception was added.

## Traceability

| Review question | Evidence |
|---|---|
| Which clauses move, and why? | [Moved-out material by class](moved-out.md), starting with the SC-11 retirement dependencies. |
| What changes for x1? | [Side-by-side proposal](x1-proposal.md), [242 original clause fragments](x1-clauses.tsv), [30 supplementary amendment records](x1-amendments.tsv). The 21 original cells reconstruct exactly in file order within each ID. Fragment spaces are significant. |
| Where did each old D row go? | [51 original rows and their log locations](decision-index.tsv). All match the frozen originals. The 18 V decisions stay reachable beside nine V2 and three VT redirects. |
| What happened to historical dates? | [75 date occurrences in the 36 CAPFIT rows](dated-evidence.tsv), including repeated dates and PW-6. A commit documenting wording does not establish a direct quotation. |
| What would be appended? | [Three proposed entries](decisions-append.md) and [trial ledger suffix](ledger-append.txt). D40 records the ruling. D41 and D42 are open inquiries. Existing log and ledger bytes stay untouched. |
| What remains uncertain? | [Unresolved placement and checks](moved-out.md#staging-and-unresolved-placement). The full T1–T5 wording is unavailable. PR-4 voltage references and a future measured VT-23 miss still need disposition. |

The final draft shows the **post-step-8** placement. Step 6 does not replace the live LR definitions. G9 carries the ten later LR-32–41 texts under MC-33–42 until transfer. LR-11 uses explicit child references because its single status field must also pair with D30. The clause TSVs are draft review evidence for the bound IDs. Parent hashes, actual candidate locators, comparison results and independent signatures must be refreshed per execution commit. They are not sign-offs for the unbound rows.

## Reproduce without edits

From the repository root with Git history and the project virtual environment available, run

```sh
.venv/bin/python -B docs/afe-cleanup/step6-prep/verify.py
```

The script reads the published lint, projects these files in memory, applies the P sizing patch to a string and tests baseline copies and append-only transitions in memory. It verifies both links and redirect IDs, cell limits, PW-6 identity, the original x1 fragments and the proposed parent and child wording. It prints the staged and unstaged size findings separately. Success means the measurements and declared overage reproduce. It does not mean the hardware file fits or that semantic review has passed.
