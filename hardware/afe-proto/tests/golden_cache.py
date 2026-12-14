"""Skip a golden-comparison test file when nothing it reads has changed since it last passed (docs/testing.md).

A golden test is deterministic: a pinned tool run on a frozen input, compared with a saved output. Its result is fixed by the tool's
code, the input, the golden and the container image, so a pass on the same four is still a pass. The state is per machine and
untracked (tests/.golden-state.json). A release always runs everything (AFE_GOLDEN_FORCE=1).
"""
import glob
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STATE = HERE / ".golden-state.json"


def spec():
    with open(HERE / "golden_inputs.json") as f:
        return json.load(f)


_DIGESTS = {}                      # path -> sha256 of its bytes, for this process: ten golden files share one tree


def _digest(p):
    st = os.stat(p)
    key = (p, st.st_mtime_ns, st.st_size)
    d = _DIGESTS.get(key)
    if d is None:
        d = _DIGESTS[key] = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return d


def input_hash(globs, root=ROOT, extra=""):
    """sha256 over the sorted (path, bytes) of every file the globs name, plus the image identity"""
    h = hashlib.sha256()
    h.update(extra.encode())
    paths = sorted({p for g in globs for p in glob.glob(str(root / g), recursive=True) if os.path.isfile(p) and "__pycache__" not in p})
    for p in paths:
        h.update(os.path.relpath(p, root).encode() + b"\0")
        h.update(_digest(p).encode())
    h.update(str(len(paths)).encode())
    return h.hexdigest()


def image_identity():
    return os.environ.get("DUE_PCB_IMAGE_CONTENT", "") + "/" + os.environ.get("DUE_PCB_IMAGE_INSTALLED", "")


def file_hash(rel, sp=None):
    sp = sp or spec()
    own = [f"hardware/afe-proto/tests/{rel}"]
    return input_hash(sp["common"] + sp["files"][rel] + own, extra=image_identity())


def load_state():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
    os.replace(tmp, STATE)


def unchanged(rel, state, sp=None):
    return state.get(rel) == file_hash(rel, sp)
