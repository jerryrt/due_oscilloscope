# Designing a board with independent agents

For a PCB project designed by agents: **whoever judges a design did not make
it, and whoever designs cannot move what they are judged by.** The owner
freezes the requirements first and reads reviews, not files.

| Rule | Why |
|---|---|
| The requirements are one file, approved by the owner before design starts, and name no solution | an agent given a name and a guess builds the wrong board well |
| Tests are written from the requirements by agents that never design | an author tests what they had in mind: a transmit image limit was passed at a sample rate the design did not allow |
| Designers never edit a test, a limit or the scope | a design under pressure narrows the thing it cannot meet, such as a stated band |
| A question about requirements goes to the owner, never to a guess | no split between agents catches a shared misreading |
| Only the orchestrator commits, and only checked work | agents' work is judged before it is kept |

## Two sizes

| | Light | Full |
|---|---|---|
| For | a simple board that is cheap to redo | a costly or risky board, such as a radio |
| Test agents | 1 | 2, different models, cross-reviewing |
| Design agents | 1 | 2, different models where possible |
| Reviewers at each approval | 1 | 2, different models, new each time |
| Steps marked *full* | skipped | taken |
| The owner approves | requirements, final design | those, and the interface, architecture and placement |

The owner picks the size when approving the requirements. In the light size a
requirement interpretation that the interface or architecture would settle
still goes to the owner. Everything else here holds for both.

## The owner's part

| Rule | Detail |
|---|---|
| Every approval comes with an independent review | by an agent that wrote none of what it judges: a verdict, findings, and the decisions left |
| A decision is asked as yes or no with a recommendation | say what follows from each answer, and allow "neither" |
| A requirement question comes straight to the owner | never settled between agents |
| A technical doubt goes to an independent agent first | the owner is asked only if they still differ after 3 rounds |
| A technical gap gets a proposed answer from what the hardware can do and what it costs | the owner still approves anything that changes a requirement |
| A plan, and every revision of it, wording and typo fixes included, is reviewed before work starts | text that is hard to read misleads whoever acts on it |
| A decision that could serve later projects is put to the owner: add it here? | a changed workflow is reviewed again |

## Review rounds

Approvals and doubts go through the pattern in
`.claude/skills/review-rounds/SKILL.md`: up to 3 rounds between the author
and reviewers who wrote none of the work, then a written rule of the owner's,
then the owner. It is a skill, so any project can use it by copying that
directory.

## Who does what

| Role | Sees | Produces |
|---|---|---|
| Owner | the reviews | approvals, rulings, the choice of design |
| Orchestrator | everything | sets up, runs, reruns and commits; writes no test and no design |
| Test agent | requirements and interface | a test suite, and a bench test for each limit |
| Design agent | requirements, interface, shared rules, the frozen tests | one design |
| Reviewer | what is under review and what it must satisfy | a verdict |

A designer reads the frozen tests and cannot change them. Two copies of one
model tend to miss the same thing, so the two of a kind are a Codex agent and
a Claude agent when both are available.

## The steps

| Step | What happens | Leaves it when |
|---|---|---|
| 0 Requirements | each limit is must-pass, budgeted or free; safety limits are must-pass; each has an outline of how it would be measured on a bench, with equipment and cost | **the owner approves**, picks the size and sets the ceilings |
| 1 Interface | the fixed names and limits at the board's edges | a stand-in circuit runs through it; *full:* **the owner approves** |
| 2 Tests | each test agent writes a suite, blind to the other, and the bench tests | the suites run on the stand-in |
| 3 Cross-review | *full:* each reviews the other's suite | every finding is closed or put to the owner |
| 4 Freeze | one suite, its coverage table, and the bench tests with their equipment and cost | independent reviews pass it; a limit that cannot be measured goes to the owner |
| 5 Architecture | *full:* each designer proposes blocks and main parts | **the owner approves**: a misreading is cheap here |
| 6 Design | parts, simulation, results in the fixed form; a reviewer checks each part model and drive file against its datasheet | the suite has run on every design |
| 7 Placement | a picture of the placement, with a routing-difficulty figure that advises and passes nothing | *full:* **the owner approves** |
| 8 Routing | routed, checked against the board house's rules, then the simulations that layout can change | the suite and the checks pass |
| 9 Cross-attack | each designer looks for faults in the other's frozen design, then fixes its own; in the light size a reviewer looks and the designer fixes | findings closed |
| 10 Choose | the comparison table; a merge, if chosen, is made by a designer and repeats steps 6 to 9 | **the owner picks** |
| 11 Manufacturing files | exported from the chosen design; a reviewer checks footprints, pin numbering, polarity, connector orientation and agreement between circuit, layout and files | the owner has checked the fit of a full-size printout |
| 12 Final check | the orchestrator reruns everything in the pinned image | the figures reproduce and **the owner approves** |
| 13 Order | stock and the total cost of the order | **the owner orders** |
| 14 Bring-up | visual and continuity checks, then power with a current limit, then the bench tests, each with its stop condition | each must-pass limit is measured, or recorded as not measured |

**Choosing.** Designs are ranked in this order, fixed before any result is
compared; a project may reorder ranks 2 to 5 in its requirements, and the first
stays first:

| Rank | Criterion |
|---|---|
| 1 | meets every must-pass limit |
| 2 | cost |
| 3 | ease of validation |
| 4 | tidiness, which keeps the project maintainable |
| 5 | performance |

Tidiness stands above performance while the trade is reasonable; where it is
not, a review round decides. A design that works and can be tested beats a
better one that is hard to test. This order has its one home here: other
documents point to it.

A measurement that disagrees with a simulation corrects the model, and the
tests that used it are rerun before the next order. **No large order until
every must-pass limit has passed on a built board.** Where another limit
cannot be measured, the owner sees the list and at most a small batch is
ordered.

**Stopping.** Review rounds are limited to 3. The owner sets the money ceiling
for each project: agent spending, orders and test equipment. At a limit, or
when no design passes, the owner gets a recommendation: change a requirement,
try again, or stop. Nothing goes over a ceiling without a new approval.

## The files of a project

| File | Holds | Written at step |
|---|---|---|
| requirements | purpose, the owner's decisions, each limit with an ID, a number, its range, its worst cases, its class and a bench test, the house rules that apply listed row by row, and what is open | 0 |
| interface | connection names, supply window, pins, loads, control signals, and the results form | 1 |
| acceptance | the tests and the coverage table | 4 |
| one directory for each design | circuit, scripts, results, layout, progress file | 5 |

**The interface is what lets a test exist before a design.** Each design
delivers a circuit with those names and a drive file for its own clocks and
controls; a test that needs to know anything else about a design is not a
test of the requirement.

**The results form** is the same for every design, written by a script: each
requirement as pass, fail or not run, with the worst figure and the command
that gives it; cost at the two quantities that matter; part types; each
part's stock and the number of boards it builds; supply current.

## Tests

Tests are designed in layers, with their cost in mind: the cheapest layer that
can find a fault finds it, and a dearer one adds only what the cheaper cannot
tell. Each test states its layer and what it costs in time, and a bench test
also in money and equipment.

| Check | Catches |
|---|---|
| It fails on a circuit broken on purpose, and passes a simple one whose answer is known by hand | a test that cannot fail |
| It covers the whole range and every worst case its requirement names | a pass at one convenient point |
| Its important figures are reached two ways, such as a formula and a circuit simulation | a modelling mistake |
| An agent that did not write it has reviewed it | a wrong rate, a missing case |
| It has a row in the coverage table: requirement, what is swept, which corners, which bench test | a requirement nobody tests |
| It belongs to a run-time tier, and one without a tier stops collection | a test that silently never runs |

Where two suites disagree about what a requirement means, the requirement is
unclear: the owner rewords it, and the tests follow. A designer that believes
a test is wrong reports it with evidence; the test agents answer, and **a
changed test reruns every design still in the running**. A change to a frozen
test is reviewed again; a change to a requirement, or to a test that changes a
limit, is also approved by the owner.

A skipped or deselected test is reported as not run, never as passed. Slow
tests are not skipped because their inputs look unchanged. A design the owner
drops is archived with its known faults, and its tests no longer run.

A very small change that alters no limit, interface or test needs no new work
from a test agent: the frozen tests are rerun. A designer never edits them.

## Keeping the agents apart

| Item | How |
|---|---|
| Workspace | an export of the base commit with no history and no other design (`git archive`), one directory for each agent |
| Reading each other's work | a sandbox that limits writing may not limit reading. Run each agent in its own container with only its directory mounted; an instruction alone is a request |
| Audit | after each step, search each agent's log for paths outside its directory and for git, network and hardware use |
| Outside parts data | each designer searches the distributor's library itself, weighing price against stock. It may go online for that, limited to the distributor's site where this can be enforced |
| Cross-reviews | the orchestrator hands an agent frozen copies of what it is to review |
| Only one model available | two agents of that model, and the review says so |
| Runs | a time cap, resumed from a progress file the agent keeps |
| Model and effort | recorded for each run; the model's default effort unless the owner says otherwise |

## A brief

| Part | Says |
|---|---|
| Role | which agent this is, and this step only |
| Read | the files of this project, and the house rules by path and row |
| Out of bounds | other agents' directories, commits, hardware, ordering, transmitting, changing a requirement |
| Honesty | invent no figure; give a source for each datasheet value; mark the unread *(check)*; name known-bad inputs |
| Deliver | the named files, in the fixed form, and what was not done |

## Defaults for a board

| Default | Exception |
|---|---|
| No part that must be hand-matched or wound | the owner allows it |
| Cost down: the cheapest part that meets the requirement as written | a requirement says otherwise |

Rules that belong to one board or one host board, such as its connectors,
power budget and silk screen, go in that project's requirements. For shields
on the Arduino Due they are chosen from the MC, PW and LR rows of
[afe.md](afe.md).

## What this does not catch

| Gap | What covers it |
|---|---|
| A requirement that is clear and wrong | the reviewers, asked what the owner would not have meant, and the owner's answers |
| A simulation model that is wrong | the datasheet check at step 6, and in the end only the measurement at step 14 |
| Something no requirement mentions, such as a bandwidth nobody set | step 9, and asking at step 0 what else the board must do |
