import pytest, engine as E
from harness import Design
from check import check
@pytest.mark.file
def test_files():
    d = Design(); found = [s for s, _ in check(d.dir)]
    assert not found, " ".join(found)
@pytest.mark.parametrize("rid", [pytest.param(k, marks=getattr(pytest.mark, v[0])) for k, v in E.REQ.items()])
def test_req(rid):
    d = Design()
    for s, ids in check(d.dir):
        if ids is None or rid in ids: pytest.skip("not run: " + s)
    r = E.evaluate(d, rid)
    if r["status"] == "not run": pytest.skip("not run: " + r["case"])
    assert r["status"] == "pass", f"{r['worst']} {r['case']}"
