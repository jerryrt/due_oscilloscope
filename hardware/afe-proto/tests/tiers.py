"""Which tier each AFE test belongs to (docs/testing.md).

tiers.json holds one tier per test file, plus exact node ids for the tests of a file that belong to another tier. A test can
also carry its tier as a marker (`@pytest.mark.release`), which wins over the file. A test that resolves to no tier is an
error at collection, so a new file or a new slow test cannot land in a tier by omission.
"""
import json
import os
from pathlib import Path

TIERS = ("commit", "push", "release", "frozen")
HERE = Path(__file__).resolve().parent


def load():
    with open(HERE / "tiers.json") as f:
        return json.load(f)


def relid(nodeid):
    """node id relative to the tests directory, whatever the rootdir is"""
    prefix = "hardware/afe-proto/tests/"
    return nodeid[len(prefix):] if nodeid.startswith(prefix) else nodeid


def resolve(nodeid, table, explicit=None):
    """the tier of one test: its marker, else its exact entry, else its file's; None when unknown"""
    if explicit:
        return explicit
    rid = relid(nodeid)
    if rid in table["tests"]:
        return table["tests"][rid]
    return table["files"].get(rid.split("::", 1)[0])


def assign(items, table):
    """add the tier marker to every item; return the node ids that have none"""
    import pytest
    unknown = []
    for item in items:
        have = [m for m in TIERS if item.get_closest_marker(m)]
        if len(have) > 1:
            unknown.append(f"{item.nodeid}  (several tiers: {have})")
            continue
        tier = resolve(item.nodeid, table, have[0] if have else None)
        if tier is None:
            unknown.append(item.nodeid)
            continue
        if not have:
            item.add_marker(getattr(pytest.mark, tier))
        if tier == "frozen" and not os.environ.get("AFE_RUN_FROZEN"):
            item.add_marker(pytest.mark.skip(reason="frozen design: not tested (docs/testing.md); AFE_RUN_FROZEN=1 runs it"))
    return unknown


def events_for(path, table=None):
    """the test files a changed path asks for (events.json)"""
    import fnmatch
    with open(HERE / "events.json") as f:
        rows = json.load(f)["events"]
    out = []
    for row in rows:
        if fnmatch.fnmatch(path, row["path"]):
            out += [t for t in row["tests"] if t not in out]
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "events":
        print("\n".join(events_for(sys.argv[2])))
    else:
        sys.exit("usage: tiers.py events <changed path>")
