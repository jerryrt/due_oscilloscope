---
name: review-rounds
description: Settle open questions or approve a document, plan or design by up to three rounds of independent agent review, asking the owner only what the reviews cannot settle. Use before asking the owner to approve anything, and when unsure of a choice.
---

# Review rounds

An author puts positions to reviewers who wrote none of the work. The owner
reads the outcome, not the files.

## Before round 1

| Set | How |
|---|---|
| The material | an export without history or unrelated work (`git ls-files -co --exclude-standard \| while IFS= read -r f; do [ -e "$f" ] && printf '%s\n' "$f"; done \| tar cf - -T - \| tar xf - -C <dir>`, which takes uncommitted and new files and skips deleted ones; on Windows under WSL or Git Bash), holding what is judged and what it must satisfy |
| Reviewers | two of different models for anything costly, one for small things; none of them wrote the material |
| What is never settled here | list it from the project's workflow. Default: requirements and scope, a changed limit, cost traded against safety, spending, a push or anything else hard to reverse, anything published, ordered or deleted, and what the owner judges by eye. **The owner may delegate named questions; delegation covers those and no others** |

## The rounds

| Round | Reviewer gets | Author does next |
|---|---|---|
| 1 | the brief and the material, blind to the other reviewer and to the author's opinion | answers every finding: accept and revise, or rebut with evidence. Never drops one silently |
| 2 | its own round-1 report, the revised material, the author's position on each open question | the same |
| 3 | its round-2 report, the revision, the rebuttals | stops |

Continue the same reviewer across rounds where the tool allows; otherwise
give a fresh run its earlier report.

**Agreement:** no blocking finding stays open and each question has AGREE.
Stop as soon as that holds. After round 3, settle what remains by a rule or
priority list the owner has already written; if none covers it, ask the owner.

## The brief

    You are an independent reviewer. You wrote none of what you review. Work
    only inside this directory. Change nothing.
    Review <files> against <requirements>. The owner reads only your review.
    Judge: <what matters here>. Report wording and typos that make the text
    hard to read. Invent no figure; mark what you could not check.
    For every limit that a result misses, trace its figure to the requirement
    and the decision that set it, and say whether it is a need, a floor or a
    margin (a word for why it was chosen, not a class of requirement), and
    what it was set for.
    Output, plain English, under <n> words:
    - Verdict: approve / approve with changes / reject.
    - Findings, worst first, each BLOCKING or not, with its fix.
    - Questions only the owner can answer, each with your recommendation and
      marked "changes the outcome" or "confirmation only".

Round 2 and 3 add: the author's numbered positions, "say AGREE or DISAGREE
(with the change you need) to each", and "list only BLOCKING findings still
open".

The author traces each missed limit the same way before working to meet it or
proposing a workaround, and asks the owner, yes or no with a recommendation,
whether the limit must be met. Changing a limit is the owner's alone.

The author passes each owner question on. The author may close a question only
if every reviewer who raised it marked it "confirmation only" and a written
ruling of the owner's, which the author cites, settles it. Always go to the
owner: questions of a kind never settled here; missed limits; and disputes
still open after round 3 that no written rule of the owner's decides.

## Launching

| Reviewer | How |
|---|---|
| Claude | the Agent tool, a fresh general-purpose agent with model `opus`; continue it with SendMessage |
| Codex | `timeout 600 codex exec --skip-git-repo-check -m <strongest model> -c model_reasoning_effort='"medium"' -s read-only -C <dir> -o <out> - < brief > log` |

Claude reviews use Opus, and Fable only when the owner names Fable in
the request that started the review. A single reviewer is a different model from the author where
one is available; where none is, the note says so.

A Codex read-only sandbox can still read outside its directory, so keep the
other reviewer's output outside the export and say not to look.

## What the owner gets

One short note: each question, what was decided, each round's finding and the
author's response in a line, which round, who decided
(both reviewers, a written rule, or the owner), anything left open, and any
finding the author did not take with the reason. Each question the author
closed is listed with the ruling that settled it. A blocking finding still open
is said first.
