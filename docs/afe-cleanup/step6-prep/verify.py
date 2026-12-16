"""Read-only fit trial from the repo root. Use .venv/bin/python -B."""
import csv
from copy import deepcopy
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'hardware/afe-proto/tests/docs'))
import doc_lint as dl
from test_afe_docs import PINNED

H = 'docs/hardware.md'
P = 'docs/afe-plan.md'
DRAFTS = {'afe-draft.md': dl.A, 'rules-draft.md': dl.RULES,
          'v2-draft.md': dl.V2, 'decisions-append.md': dl.LOG,
          'hardware-append.md': H}


def projected(name):
    # Resolve review links in their publication directory. ID status cells
    # already name the publication paths and must not be rewritten.
    def target(match):
        path = match[1]
        if path.startswith('../../'):
            return '](' + path[6:]
        return '](' + Path(DRAFTS[path]).name
    return re.sub(r'\]\(([^)#]+)', target, (HERE / name).read_text())


def process_trial(text):
    """Replay the zero-context sizing patch without writing a working file."""
    lines = text.splitlines(keepends=True)
    patch = (HERE / 'p-trial.patch').read_text()
    hunks = re.split(r'^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@\n', patch, flags=re.M)
    assert len(hunks) > 1
    for number, hunk in reversed(list(zip(hunks[1::2], hunks[2::2]))):
        start = int(number) - 1
        edits = hunk.splitlines(keepends=True)
        old = [s[1:] for s in edits if s.startswith('-')]
        assert lines[start:start + len(old)] == old, number
        lines[start:start + len(old)] = [s[1:] for s in edits if s.startswith('+')]
    return ''.join(lines)


def audit(rows, original):
    proposal = (HERE / 'x1-proposal.md').read_text()
    assert set(re.findall(r'^## ([A-Z]+-\d+) ·', proposal, re.M)) == dl.BINDINGS
    fragments = defaultdict(list)
    with (HERE / 'x1-clauses.tsv').open() as stream:
        for item in csv.DictReader(stream, delimiter='\t'):
            key = item['baseline_key'].split('/')[-3]
            fragments[key].append(item['verbatim_fragment'])
            path, number = item['candidate_location'].split()[0].split(':')
            dest = HERE / path if path.endswith('-draft.md') else ROOT / path
            target = dest.read_text().splitlines()[int(number)-1]
            if dest.parent == HERE:
                assert dl.cells(target)[0] == item['candidate_location'].split()[1]
            else:
                assert item['verbatim_fragment'] in target
    assert set(fragments) == dl.BINDINGS
    for key, parts in fragments.items():
        assert ''.join(parts) == original[key], key
        section = proposal.split('## ' + key + ' ·')[1].split('\n## ')[0]
        assert original[key].replace('](../', '](../../../') in section, key
        new = rows[key]
        children = new[3].removeprefix('umbrella: ').split(', ') if new[3].startswith('umbrella: ') else []
        if key == 'LR-11':
            children = [f'LR-{n}' for n in range(32, 42)]
        for part in [key] + children:
            assert rows[part][1] in section, part
    # Check both ends of each amendment, including destinations that moved
    # out of the x1 scope and therefore do not appear in the voting cells.
    mapped = set()
    with (HERE / 'x1-amendments.tsv').open() as stream:
        amendments = list(csv.DictReader(stream, delimiter='\t'))
    for item in amendments:
        path, n = item['source'].split(':')
        line = (ROOT / path).read_text().splitlines()[int(n) - 1]
        assert item['authoritative_fragment'] in line, item
        target, key = item['new_location'].split()
        path, n = target.split(':')
        line = (HERE / path).read_text().splitlines()[int(n) - 1]
        assert dl.cells(line)[0] == key, item
        mapped.add(key)
    assert {'LR-40', 'LR-45', 'MC-26', 'V2-3', 'SC-18', 'AW-7', 'SC-17', 'PA-10'} <= mapped
    print('Amendment fragments', len(amendments))
    assert rows['PW-6'][1] == original['PW-6']
    print('Bindings', len(fragments), 'source fragments', sum(map(len, fragments.values())))


def before_fact_and_rule_moves(inputs, old, rows):
    """Reconstruct the end of 6b including the temporary V §5 rules."""
    trial = deepcopy(inputs)
    data = trial.data
    data[H] = old[H]
    del data[dl.RULES], trial.kinds[dl.RULES]
    a = data[dl.A].decode()
    start = '### 11.1 Layout and routing'
    end = '## 12. Verification'
    live = old[dl.A].decode()
    a = a[:a.index(start)] + live[live.index(start):live.index(end)] + a[a.index(end):]
    a = a.replace('[common rules](afe-rules.md)', 'common rules in §11.1')
    a = a.replace('[board data, loop measurements and unresolved questions](hardware.md#afe-measurement-baseline)',
                  'board data, loop measurements and unresolved questions below')
    a = a.replace('## 5. Capture modes', '### 4.1' + projected('hardware-append.md').split('### 4.1')[1] + '\n## 5. Capture modes')
    a = a.replace('### Assembly and silk index', '### Assembly and silk · D30 (1c) and D37 override conflicting LR-11 text')
    a = a.replace('These IDs preserve the V2 handoff. Follow the common rules for their current wording.',
                  'Use the following rules until their transfer to the common file.')
    for n in range(32, 42):
        part = rows[f'LR-{n}']
        slot = rows[f'MC-{n+1}']
        a = a.replace(' | '.join(slot), ' | '.join([slot[0], part[1], part[2], 'live']))
    data[dl.A] = a.encode()
    data[dl.IDS] = b''.join(line for line in data[dl.IDS].splitlines(True)
                            if not re.match(rb'LR-(?:1[5-9]|[2-9][0-9]) ', line))
    data[dl.PENDING] = b''.join(line for line in old[dl.PENDING].splitlines(True)
                               if line.startswith((b'LR-', b'file ')) and line.strip() != b'file docs/afe-v2.md')
    assert len(data[dl.PENDING].splitlines()) == 21
    for path in (dl.IDS, dl.LOG, dl.PENDING):
        trial.bases[path, 'baseline'] = data[path]
        trial.transitions.append((path, 'live', '6b', old[path], data[path]))
    errors = dl.lint(trial)
    print('End of 6b model, A bytes with staging:', len(data[dl.A]), 'findings:', errors)
    assert not errors, errors


def main():
    inputs = dl.load(PINNED, sdr=True)
    data = inputs.data
    old = data.copy()
    original = {dl.cells(line)[0]: dl.cells(line)[1] for line in old[dl.A].decode().splitlines()
                if line.startswith('| ') and dl.cells(line)[0] in dl.BINDINGS}
    for name, path in DRAFTS.items():
        body = projected(name).encode()
        data[path] = old[path] + b'\n' + body if path in (H, dl.LOG) else body
    inputs.kinds[dl.RULES] = 'requirements'
    data[P] = process_trial(old[P].decode()).encode()
    data[dl.IDS] += (HERE / 'ledger-append.txt').read_bytes()
    rows = {}
    counts = []
    for path in (dl.A, dl.RULES, dl.V2):
        for line in data[path].decode().splitlines():
            if not line.startswith('| '):
                continue
            row = dl.cells(line)
            if not re.fullmatch(dl.ID, row[0]):
                continue
            assert len(row) == 4
            if row[0] != 'PW-6':
                counts.append((len(row[1]), dl.sentences(row[1]), row[0]))
            if not row[3].startswith('moved to '):
                assert row[0] not in rows
                rows[row[0]] = row
    print('Longest non-exempt cell', max(counts), 'max sentences', max(t[1] for t in counts))
    assert all(n <= 400 and s <= 3 for n, s, _ in counts)
    audit(rows, original)
    before_fact_and_rule_moves(inputs, old, rows)
    assert len(rows) == 221
    assert all(f'LR-{n}' in rows for n in range(46, 51))
    assert len([r for r in rows.values() if r[3].startswith('withdrawn')]) == 1
    for path in (dl.A, dl.V2, dl.RULES, H, P):
        cap = dl.CAPS.get(path, inputs.sizes.get(path))
        print(path, 'previous', len(old.get(path, b'')), 'trial', len(data[path]),
              'limit', cap, 'remaining', cap - len(data[path]))
    # Exercise real checks on the future text. Retain only the four original
    # process/entry files and J that have no proposed replacements here.
    assessed = {dl.A, dl.V2, H, P}
    data[dl.PENDING] = b''.join(line for line in old[dl.PENDING].splitlines(True)
                                if line.startswith(b'file ') and line[5:].decode().strip() not in assessed)
    for path in (dl.IDS, dl.LOG, dl.PENDING):
        inputs.bases[path, 'baseline'] = data[path]
        inputs.transitions.append((path, 'live', 'trial', old[path], data[path]))
    findings = dl.lint(inputs)
    print('Trial findings with hardware cap active:', findings)
    # Recheck with hardware still staged. Make no exception for a draft ID.
    staging = data[dl.PENDING] + b'file docs/hardware.md\n'
    data[dl.PENDING] = inputs.bases[dl.PENDING, 'baseline'] = staging
    staged = dl.lint(inputs)
    print('Hardware still staged:', staged)
    assert not staged
    # The ratchet remains active in the measurement, with no presumed waiver.
    over = len(data[H]) - inputs.sizes[H]
    expected = [f'L2 {H}:1 file exceeds {inputs.sizes[H]} bytes'] if over > 0 else []
    assert findings == expected, findings
    # A second pass activates all remaining file caps, including unaffected files.
    data[dl.PENDING] = inputs.bases[dl.PENDING, 'baseline'] = b''
    print('All file caps active:', dl.lint(inputs))
    print('Hardware bytes above ratchet after de-duplication:', max(0, over))


if __name__ == '__main__':
    main()
