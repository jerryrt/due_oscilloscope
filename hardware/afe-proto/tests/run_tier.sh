#!/bin/bash
# Run one AFE test tier (hardware/afe-proto/docs/testing.md). Tiers are cumulative: push includes commit, release includes both.
#   docker/pcb/run.sh -m 3G -t 300 -c 2 bash hardware/afe-proto/tests/run_tier.sh commit
#   ... run_tier.sh push | release | event <changed path> [<changed path> ...] | frozen
# The commit tier must finish inside COMMIT_BUDGET_S (default 100); over it, the run fails even when every test passed.
set -u
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/../../.." && pwd)
cd "$root"
tier=${1:-commit}; shift || true
budget=${COMMIT_BUDGET_S:-100}
py="python3 -m pytest -p no:cacheprovider -c hardware/afe-proto/tests/pytest.ini"
t0=$(date +%s)
case "$tier" in
  commit)  $py hardware/afe-proto/tests -m commit -q "$@" ;;
  push)    $py hardware/afe-proto/tests -m "commit or push" -q "$@" ;;
  release) AFE_GOLDEN_FORCE=1 $py hardware/afe-proto/tests -m "commit or push or release" -q "$@" ;;
  frozen)  AFE_RUN_FROZEN=1 $py hardware/afe-proto/tests -m frozen -q "$@" ;;
  event)
    files=()
    for p in "$@"; do while read -r f; do [ -n "$f" ] && files+=("hardware/afe-proto/tests/$f"); done < <(python3 hardware/afe-proto/tests/tiers.py events "$p"); done
    if [ ${#files[@]} -eq 0 ]; then echo "no event rule for: $*" >&2; exit 2; fi
    $py $(printf '%s\n' "${files[@]}" | sort -u) -m "not frozen" -q ;;
  *) echo "usage: run_tier.sh commit|push|release|frozen|event <path>..." >&2; exit 2 ;;
esac
rc=$?
dt=$(( $(date +%s) - t0 ))
echo "tier=$tier wall_s=$dt"
if [ "$tier" = commit ] && [ "$dt" -gt "$budget" ]; then echo "commit tier took ${dt}s, over its ${budget}s budget" >&2; [ "$rc" -eq 0 ] && rc=1; fi
exit $rc
