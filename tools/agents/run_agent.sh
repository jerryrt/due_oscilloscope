#!/usr/bin/env bash
# Run one Codex phase for one design agent, and make its end impossible to miss.
# Start it ONLY with the harness's run_in_background, never with nohup or &:
# the harness reports the exit of a background command and nothing else.
#   run_agent.sh <name> <workdir> <brief.md> <phase-label> [report-file]
# State lives in $AGENT_STATE (default <repo>/../agents-state): one dir per agent.
set -u
name=$1; dir=$2; brief=$3; phase=$4; report=${5:-PHASE-${phase}-REPORT.md}
state=${AGENT_STATE:-$(cd "$(dirname "$0")/../.." && pwd)/../agents-state}/$name
mkdir -p "$state"; echo $$ > "$state/pid"; log=$state/$phase.log; out=$state/$phase.out
printf '{"name":"%s","phase":"%s","dir":"%s","brief":"%s","report":"%s","start":%s,"status":"running"}\n' \
  "$name" "$phase" "$dir" "$brief" "$report" "$(date +%s)" > "$state/current.json"
cd "$dir" || exit 2
${CODEX_BIN:-codex} exec resume --last -m "${AGENT_MODEL:-gpt-6.3-astra}" \
  -c model_reasoning_effort='"medium"' --dangerously-bypass-approvals-and-sandbox \
  -o "$out" - < "$brief" > "$log" 2>&1
rc=$?
have=no; [ -s "$dir/$report" ] && have=yes
printf '{"name":"%s","phase":"%s","dir":"%s","report":"%s","end":%s,"rc":%s,"report_present":"%s","status":"finished"}\n' \
  "$name" "$phase" "$dir" "$report" "$(date +%s)" "$rc" "$have" > "$state/current.json"
echo "AGENT FINISHED: $name phase $phase rc=$rc report_present=$have ($dir/$report)"
