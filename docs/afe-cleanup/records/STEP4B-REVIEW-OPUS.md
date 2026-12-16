# Step 4 re-review (Opus) of a627ddba: one blocking
B1 (regression): decision ids are now read only in source/affects/status/supersedes columns and prose outside tables, so a dangling decision cited in a table cell passes L6 (docs/afe.md:276 LR-1 "D12" -> "D999" exits 0; log Why "see D999 and LR-999" reports only LR-999). Fix: keep full L6 coverage; use narrower exceptions for designator phrasing (e.g. "D38 and D39 are free", pins context).
N1 history checked one commit deep (HEAD vs HEAD^): an unrelated commit on top masks a committed PENDING re-add, log edit or ledger edit. (Codex: same, blocking.)
N2 withdrawal unusable for ids cited in append-only text (VT-21 cited at afe-decisions.md:962/972 and afe-v2.md:184; D39): withdrawn ids must remain citable in byte-frozen/append-only rows.
N3 a `### D1` section in afe.md or a D1 table in a process file passes. N4 L7 relies on two hardcoded replacements (D31 "D3 for AW-3", D19 "confirmed by D39 Q-A"). N5 frozen-row findings always report line 1.
Process: a627ddba amends PLAN section 4 (D-id scope, baseline handling, withdrawal) with no separate review; this re-review of the amendments must be explicit next round.
