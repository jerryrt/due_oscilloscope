import json, os, pytest
from harness import Design
LAYERS = ("file", "calc", "short", "long")
def pytest_configure(config):
    for m in LAYERS: config.addinivalue_line("markers", m + ": layer")
def pytest_collection_modifyitems(items):
    for i in items:
        if not any(i.get_closest_marker(m) for m in LAYERS): raise pytest.UsageError(f"{i.nodeid} has no layer")
    items.sort(key=lambda i: min(LAYERS.index(m) for m in LAYERS if i.get_closest_marker(m)))
@pytest.fixture
def design(): return Design()
@pytest.fixture
def note(record_property):
    def f(value, case):
        record_property("worst", float(value)); record_property("case", case)
    return f
