# Running design agents without losing them

Two scripts, one rule.

| need | command |
|---|---|
| start a phase | `run_agent.sh <name> <workdir> <brief.md> <phase> [report]`, **started with the harness's run_in_background, never nohup or `&`** |
| ask "progress?" | `status.sh`: one line per agent: running or finished, alive, seconds since the log moved, commands run, report present, and a flag if it died without finishing or has been silent over 15 minutes |

Why the rule: the harness reports the end of a background command and nothing
else. A detached agent can finish and nobody is told. `run_agent.sh` prints
`AGENT FINISHED: name phase rc report_present` as its last line, so the exit
is the notification, and it records the result in the state directory
(`$AGENT_STATE`, default `../agents-state`).

The coordinator's habit: run `status.sh` at the start of every turn while an
agent is active, and read the report the moment a finish line arrives. A
reviewer subagent (Agent tool) is reported by the harness already and needs none of this.
