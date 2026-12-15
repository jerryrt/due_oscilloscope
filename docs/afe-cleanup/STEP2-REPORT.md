# Step 2 review | Frozen AFE inputs

Branch `afe-j602-correction` at `3296d005`. The owner authorized Q10 for step 2 only.
The changes are unstaged. The live requirements and committed packages are unchanged.

## Files and provenance

Paths below are relative to `hardware/afe-proto/` except for this report.

- `frozen/afe.md` and `frozen/afe-v2.md` came from `git show 2f89aa89:docs/<name>`. Each passed `cmp` against the corresponding HEAD blob. The SHA-256 values below apply to both revisions and the copies.
- `frozen/SHA256SUMS` pins both files. Both passed `sha256sum -c SHA256SUMS`. The ten-line `frozen/README.md` records their origin and use.
- `pcbtools/boards/gate3_v1.py` and `pcbtools/boards/gate3_v2.py` change only `RULE_DOC`. The engine resolves it from the repository root.
- `v2/tasks/status-leds/make_package.py` changes only the two sources. The package still uses `docs/afe.md` and `docs/afe-v2.md`.
- `tests/docs/test_afe_docs.py` checks the pins, both imported tables and the package script's evaluated source and destination pairs. `tests/tiers.json` and `tests/events.json` register these L9 checks. The remaining lint belongs to later steps.

```text
9f6629f2660f6156c78d48afbcc02c9207370a890346b791868a1179fcb0d5d1  afe.md
1ccb71bf372305a7b9db9fe02f648226f9670993dece76375f9eae94c37d9927  afe-v2.md
```

## Deliberate failures

Each isolated change in container scratch space produced pytest exit 1, one failure and two passes. The checkout stayed intact.

| Change | Failing check | pytest time |
|---|---|---|
| Replace the first byte of afe.md (#) with X. Only byte 1 differed and the digest began ebf298db655d | test_frozen_document_hashes | 0.29 s |
| Restore the copy and set gate3_v1.RULE_DOC to docs/afe.md | test_gate3_rule_sources | 0.31 s |
| Source the LED package's afe-v2.md from live docs | test_led_package_document_sources | 0.32 s |

The final scratch run passed all three checks before and after the mutations (0.29 s each). Two preliminary scratch setups lacked the header table or layout dependency and failed collection. Both dependencies were supplied before measuring failures.

## Verification

Commands run from the repository root in the pinned PCB image. The two gate-3 suites compare the complete file lists and bytes for `GATE3.md` and every file under `data/`, using each committed generation timestamp. Each package has 16 files. All 32 matched. The LED suite built its package with `--no-datasheets`, so vendor PDF inclusion was outside this check.

```bash
t=hardware/afe-proto/tests
docker/pcb/run.sh -m 3G -t 600 -c 2 env AFE_RUN_FROZEN=1 AFE_GOLDEN_FORCE=1 \
  python3 -B -m pytest -p no:cacheprovider -c "$t/pytest.ini" --require-tool=pcbnew -x -v -rs \
  "$t"/pcbtools/test_gate3_equivalence{_v1,}.py "$t/test_led_task_package.py"
docker/pcb/run.sh -m 3G -t 600 -c 2 env AFE_GOLDEN_FORCE=1 bash "$t/run_tier.sh" commit --require-tool=pcbnew -rs
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" event hardware/afe-proto/frozen/afe.md
docker/pcb/run.sh -m 3G -t 600 -c 2 bash "$t/run_tier.sh" event docs/afe.md docs/afe-v2.md \
  hardware/afe-proto/frozen/{afe,afe-v2}.md hardware/afe-proto/pcbtools/boards/gate3_v{1,2}.py \
  hardware/afe-proto/v2/tasks/status-leds/make_package.py
```

| Final run | Result | pytest | Container wall |
|---|---|---|---|
| Frozen equivalence and LED | 15 passed (3 AFE-1, 6 AFE-2, 6 LED), zero skips | 248.85 s | 249.22 s |
| Frozen path event alone | 3 passed, zero skips | 0.29 s | 0.64 s |
| Combined document events | 13 passed, zero skips, 5 frozen tests deselected by the event runner | 0.36 s | 0.86 s |
| Commit | 994 passed, 37 skipped, 347 deselected by tier, 9 expected failures, 1 Pillow deprecation warning | 53.71 s | 54.33 s |

The commit runner measured 55 whole seconds against its 100 s budget. Of the 37 skips, 25 drive Docker from the host, 6 need a host systemd scope, 5 test host job caps and 1 requires network access to the vendor. None came from the golden cache.

The first commit run stopped at collection with 40 import errors (3.94 s). Deferring the new test's imports fixed collection (994 passed in 59.80 s), but the isolated event still found the tests/pcbkit directory first (1 failed, 2 passed in 0.06 s). The test now temporarily puts the package directory first. The table records the reruns after that fix.

`git diff --check` passed. No commit or push was made. This report remains untracked for review.

## Review follow-up

Opus and Codex approved with no blocking finding. Taken: the guard test now hard-codes the two digests as well as reading `SHA256SUMS`, so editing a copy and its sums file together still fails (shown: copy and sums edited together, 1 failed, 2 passed; restored, 3 passed). Noted, not changed: `events.json` also registers future lint paths (SDR docs, `afe-ids.txt`, per-board `RULES.md`), which matches PLAN section 4 and goes beyond L9; `tests/golden_inputs.json:42` still lists the live `docs/afe.md` for V1 equivalence, which can only cause a re-run, never a false green, and the frozen tests bypass that cache.
