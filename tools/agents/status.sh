#!/usr/bin/env bash
# One line per agent: state, age, last log write, commands run, report present.
st=${AGENT_STATE:-$(cd "$(dirname "$0")/../.." && pwd)/../agents-state}
now=$(date +%s)
for d in "$st"/*/; do
  [ -f "$d/current.json" ] || continue
  j=$(cat "$d/current.json")
  g(){ printf '%s' "$j" | python3 -c "import json,sys;print(json.load(sys.stdin).get('$1',''))"; }
  n=$(g name); ph=$(g phase); s=$(g status); log="$d/$ph.log"
  cmds=$(grep -c '^exec$' "$log" 2>/dev/null); cmds=${cmds:-0}
  mt=$(stat -c %Y "$log" 2>/dev/null || echo "$now")
  alive=no; [ -f "$d/pid" ] && kill -0 "$(cat "$d/pid")" 2>/dev/null && alive=yes
  rep=$(g report); dir=$(g dir); have=no; [ -s "$dir/$rep" ] && have=yes
  flag=""; [ "$s" = running ] && [ "$alive" = no ] && flag="  !! STOPPED WITHOUT FINISHING"
  [ "$s" = running ] && [ "$alive" = yes ] && [ $((now-mt)) -gt 900 ] && flag="  !! SILENT >15 min"
  printf '%-8s phase %-4s %-8s alive=%-3s log %4ss ago  cmds=%s  report=%s%s\n' "$n" "$ph" "$s" "$alive" $((now-mt)) "$cmds" "$have" "$flag"
done
