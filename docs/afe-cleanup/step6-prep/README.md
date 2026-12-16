# Step 6 review packet · revised fit trial

**The proposed AFE requirements fit. The Due fact transfer does not yet fit.** This is a review copy for the first entry gate of the [execution plan](../STEP6-PLAN.md). It gives no authority to migrate, order, build, push or resume design.

Start with the [full requirements](afe-draft.md) and [x1 wording vote](x1-proposal.md). The [x1 message](../records/X1-ACCEPTANCE-2026-12-17.md) accepts the 21 IDs and their scope only. Wording, split parts and redirect destinations still need written answers. The [warm-up ruling](../records/OWNER-2026-12-14-ALLYES.md) fixes the warm-up threshold independently of the tee fit. See PA-14 and VT-18, proposed log entry D40.

**Record dates.** Git records the warm-up ruling (`e09ac128`), the x1 message (`14335dc3`) and this review baseline on 2026-12-16 in Toronto. The source notes say December 17. D40 identifies the record date and preserves that label in Source. D41, D42 and ledger entries use the draft date, not a future issuance date.

## Corrections for review

- [Codex](../records/DRAFT-REVIEW-CODEX.md) and [Opus](../records/DRAFT-REVIEW-OPUS.md) both identified lost requirements. PR-7 restores the input-clamp proof. PW-7 requires settling within about 15 s. MC-10 bans every loopback jumper. Only V2-5 carries the AFE calibration exception.
- MC-22 exhausts combinations of existing BOM types before a new Extended type. D27’s Basic preference stands. MC-24 minimises assembly cost and MC-27 keeps the live China-domestic target and accepted costs. D-V2-1 remains pending.
- LR-15 covers every bottom trace. LR-23/24 restore placement and the complete capacitance proof. LR-11 and LR-36 retain the arrow ban and channel-specific test points. LR-41 requires fabrication-script generation. LR-45 puts recorded solver validation in the LR-1 wording vote.
- [COMMON line 9](../records/COMMON-rules-draft.md) now maps T1–T5 to [LR-46–50](rules-draft.md#routing-priorities-for-afe-3a-and-afe-3b). D33 supersedes T0’s 0603 bridge permission. The checker inventory separates board settings and library defaults from the governing requirements.

## Actual fit

Measured in UTF-8 bytes including newlines. Live inputs at `a419dfae` retain the A and V line numbers from `5783b333`. The size ratchets use the merge base with `origin/main`, `28913bf3`. The review copies have longer relative links so that they can be read here. Publication sizes use exactly the same content with links rebased to the proposed files in `docs/`.

| Destination | Live | Review file | Publication trial | Cap or ratchet | Remaining |
|---|---:|---:|---:|---:|---:|
| [afe.md](afe-draft.md) | 99,019 | 54,905 | 54,525 | 60,000 | 5,475 |
| [afe-v2.md](v2-draft.md) | 45,023 | 4,193 | 3,935 | 45,023 | 41,088 |
| [afe-rules.md](rules-draft.md) | absent | 19,650 | 19,608 | 25,000 | 5,392 |
| [hardware.md](hardware-append.md) | 38,505 | appendix 5,784 | 44,266 | 38,505 | **−5,761** |
| [afe-plan.md](p-trial.patch) | 17,466 | sizing patch | 17,122 | 17,387 | 265 |

- A exceeds the 48,100-byte estimate by **6,425 bytes** at publication and 6,805 bytes as stored here. Even the review copy has 5,095 bytes spare. The 33 decision links, 13 layout redirects, new split rows, anchors and full PW-6 text are included.
- Across A, the common rules and V, the largest non-exempt requirement cell is LR-24 at 394 characters. No non-exempt cell exceeds three lint sentences. PW-6 alone retains its original 1,461 characters and nine sentences under the existing Q6 exception.
- **End of 6b model: 73,519 bytes in A.** This intermediate model keeps A §11.1 verbatim, the §4 holding text, and MC-33–42 with full silk and package duties. It passes with the planned 13 LR IDs and eight file entries staged. Keep A staged until the actual step 7 and 8 transfers and fit checks succeed.
- **Step 7 decision open.** The revised appendix adds 5,760 bytes and a separating newline. That saves 964 bytes versus the original 6,725-byte increase. The existing 38,505-byte hardware ratchet remains in force. No exception, alternative file or cap increase is assumed.
- The appendix now points to the existing hardware evidence for resolution and ADC rates (lines 175–184, 211–229 and 347–358), pin mapping (472–493), DAC drive and absolute endpoints (429–435 and 555–598). It retains the two-channel aggregate, reference network, reset trace, distinct noise sessions, differential-mode uncertainty, equivalent-time results and remaining gaps. The original A:61–115 is pinned for comparison.
- The P trial clears its initial 79-byte overrun. The zero-context patch is a sizing model, not an instruction to apply every hunk in G12. The single-range, switch and ladder changes at 57, 76, 79, 141, 147–149, 209–210 and 234 belong to the narrow correction. Review other changes, including old budget figures and process references, under step 9.
- Activating every remaining cap also exposes an unrelated existing `CLAUDE.md` overage of 3,983 bytes (107,553 against 103,570). That file remains staged. No file-size exception was added.

## Traceability

| Review question | Evidence |
|---|---|
| Which clauses move, and why? | [Moved-out material by class](moved-out.md), starting with the SC-11 retirement dependencies. |
| What changes for x1? | [Side-by-side proposal](x1-proposal.md), [242 original clause fragments](x1-clauses.tsv), [49 supplementary amendment records](x1-amendments.tsv). The 21 original cells reconstruct exactly in file order within each ID. Fragment spaces are significant. |
| Where did each old D row go? | [51 original rows and their log locations](decision-index.tsv). All match the frozen originals. The 18 V decisions stay reachable beside nine V2 and three VT redirects. |
| What happened to historical dates? | [75 date occurrences in the 36 CAPFIT rows](dated-evidence.tsv), including repeated dates and PW-6. A commit documenting wording does not establish a direct quotation. |
| What would be appended? | [Three proposed entries](decisions-append.md) and [trial ledger suffix](ledger-append.txt). D40 records the ruling. D41 and D42 are open inquiries. Existing log and ledger bytes stay untouched. |
| What remains uncertain? | [Unresolved placement and checks](moved-out.md#staging-and-unresolved-placement). PR-4 voltage references and a future measured VT-23 miss still need disposition. |

The final draft shows the **post-step-8** placement. Step 6 does not replace the live LR definitions. G9 carries the ten later LR-32–41 texts under MC-33–42 until transfer. LR-11 uses explicit child references because its single status field must also pair with D30. The clause TSVs are draft review evidence for the bound IDs. Parent hashes, actual candidate locators, comparison results and independent signatures must be refreshed per execution commit. They are not sign-offs for the unbound rows.

## Reproduce without edits

From the repository root with Git history and the project virtual environment available, run

```sh
.venv/bin/python -B docs/afe-cleanup/step6-prep/verify.py
```

The script checks the amendment excerpts and target IDs against their files. It reads the published lint, projects these files in memory, applies the P sizing patch to a string and tests baseline copies and append-only transitions in memory. It verifies both links and redirect IDs, cell limits, PW-6 identity, the original x1 fragments and the proposed parent and child wording. It prints the staged and unstaged size findings separately. Success means the measurements and declared overage reproduce. It does not mean the hardware file fits or that semantic review has passed.
