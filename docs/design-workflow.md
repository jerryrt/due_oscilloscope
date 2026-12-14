# Designing a board with independent agents

For a PCB project designed by agents: **two agents write the tests, two
others design, and none of them can move what the others are judged by.**
The owner freezes the requirements first and picks the design at the end.

| Rule | Why |
|---|---|
| The requirements are one file, approved by the owner before any agent starts | an agent given a name and a guess builds the wrong board well |
| Tests are written from the requirements, by agents that never design | an author tests what they had in mind: a transmit image limit was passed at a sample rate the design did not allow |
| Designers never edit a test, a limit or the scope | a design under pressure narrows the thing it cannot meet, such as a stated band |
| A question about requirements goes to the owner, never to a guess | [the split between agents](#who-does-what) cannot catch a shared misreading |
| Agents do not commit | only checked work goes on `main` |

## Who does what

| Role | Count | Sees | Produces |
|---|---|---|---|
| Owner | 1 | everything | approves requirements, rules on disputes, passes each gate, picks the design |
| Orchestrator | 1 | everything | sets up, runs, reruns and merges; writes no test and no design |
| Test agent | 2, different models | requirements and interface | a test suite each, and a review of the other's |
| Design agent | 2, different models where possible | requirements, interface, shared rules, the frozen tests' verdicts | one design each |

Two copies of one model tend to miss the same thing, so the two of a kind
are a Codex agent and a Claude agent when both are available.

## The steps

| Step | What happens | Leaves it when |
|---|---|---|
| 0 Requirements | the orchestrator drafts, the owner corrects | the owner approves the file |
| 1 Interface | the fixed names and limits at the board's edges | a trivial stand-in circuit can be run through it |
| 2 Tests | each test agent writes a suite, blind to the other | both suites run on the stand-in |
| 3 Cross-review | each reviews the other's suite against the requirements | every finding is closed or put to the owner |
| 4 Freeze | one merged suite, and the coverage table | **the owner reads the coverage table and approves** |
| 5 Architecture | each designer proposes blocks and main parts | **the owner passes it**: a misreading is cheap here |
| 6 Design | parts, simulation, results in the fixed form | the suite has run on every design |
| 7 Check | the orchestrator reruns everything in the pinned image | the figures reproduce |
| 8 Cross-attack | each designer looks for faults in the other's frozen design, then fixes its own | findings closed |
| 9 Compare | one table | **the owner picks one, or a merge** |

Layout, ordering and anything that radiates or applies power are separate
decisions of the owner's, after step 9.

## The files of a project

| File | Holds | Written at step |
|---|---|---|
| requirements | purpose, the owner's decisions, each limit with an ID, a number, its range and its worst cases, a bench test for each, and what is open | 0 |
| interface | connection names, supply window, pins, loads, control signals, and the results form | 1 |
| acceptance | the merged tests and the coverage table | 4 |
| design 1, design 2 | one design each: circuit, scripts, results, progress file | 5 |

**A requirement names no solution.** A part, a topology or a filter
arrangement is in the file only if the owner requires it.

**The interface is what lets a test exist before a design.** Each design
delivers a circuit with those names and a drive file for its own clocks and
controls; a test that needs to know anything else about a design is not a
test of the requirement.

**The results form** is the same for every design, written by a script:
each requirement as pass, fail or not run, with the worst figure and the
command that gives it; cost at the two quantities that matter; part types;
for each part its stock and the number of boards that stock builds; supply
current.

## What makes a test acceptable

| Check | Catches |
|---|---|
| It fails on a circuit broken on purpose, and passes a simple one whose answer is known by hand | a test that cannot fail |
| It covers the whole range and every worst case its requirement names | a pass at one convenient point |
| Its important figures are reached two ways, such as a formula and a circuit simulation | a modelling mistake |
| The other test agent has reviewed it | a wrong rate, a missing case |
| It has a row in the coverage table: requirement, what is swept, which corners, which bench test | a requirement nobody tests |

Where the two suites disagree about what a requirement means, the
requirement is unclear: the owner rewords it, and the tests follow.

A designer that believes a test is wrong reports it with evidence. The test
agents answer, the owner decides where they differ, and **a changed test
reruns every design**.

## Keeping the agents apart

| Item | How |
|---|---|
| Workspace | an export of the base commit with no history and no earlier design (`git archive`), one directory for each agent |
| Reading each other's work | a Codex sandbox limits what an agent writes, not what it reads. Run each agent in its own container with only its directory mounted; an instruction alone is a request |
| Outside parts data | each designer searches the distributor's library itself, weighing price against stock. The sandbox has no network unless the owner allows it |
| Runs | a time cap of 10 minutes, resumed from a progress file the agent keeps |
| Model and effort | recorded for each run; the model's default effort unless the owner says otherwise |

## A brief

Every agent gets the same frame, and only the role line differs within a
pair.

| Part | Says |
|---|---|
| Role | test writer A or B, designer 1 or 2, and this step only |
| Read | the files of this project, and the house rules by path and section |
| Out of bounds | other agents' directories, commits, hardware, layout, ordering, transmitting, changing a requirement |
| Honesty | invent no figure; give a source for each datasheet value; mark the unread *(check)* |
| Deliver | the named files, in the fixed form, and what was not done |

The house rules for a board here are the AFE's ([afe.md](afe.md): the MC,
PW and LR rows), with what the project's requirements override.

## What this does not catch

| Gap | What covers it |
|---|---|
| A requirement that is clear and wrong | only the owner's reading of the requirements and coverage table |
| A simulation model that is wrong | only measuring a built board, by the bench test each requirement names |
| Something no requirement mentions, such as a bandwidth nobody set | step 8, and asking at step 0 what else the board must do |

It takes four agents and several gates. The test suite is reusable for a
later design of the same kind.
