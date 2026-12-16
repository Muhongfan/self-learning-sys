"""Shared read-only data checks."""
from graphlib import TopologicalSorter, CycleError
from hashlib import sha256
import json
import math
from pathlib import Path


from .contracts import check, require, scalar, proposal, daily, source, lesson

ROOT = Path(__file__).resolve().parents[2]
V2 = 'curriculum/v2/'
V3 = 'curriculum/v3/'
PLAN = V2+'proposals/curriculum-v3.0.json'
WORK = V3+'daily-work.json'
STATE = 'user_records/state/'
LOG = STATE+'events.jsonl'
CURRENT = STATE+'current.json'
REGISTRY = V2+'task-registry.json'


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, key, 'duplicate key')
        obj[key] = value
    return obj


def number(text):
    n = float(text)
    require(math.isfinite(n), text, 'nonfinite number')
    return n


def decode(raw, path):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                          parse_constant=number, parse_float=number)
    except ValueError as exc:
        raise ValueError(f'{path}: {exc}') from exc


def courses(docs, hashes):
    p, d = docs[PLAN], docs[WORK]
    check(p, proposal, PLAN)
    check(d, daily, WORK)
    require(p['teaching_revision'] == d['revision'], WORK+'.revision', 'revision mismatch')
    require(len(set(p['phases'])) == len(p['phases']), PLAN+'.phases', 'duplicate phase')
    graph = {}
    for group in ('modules', 'activities'):
        for i, unit in enumerate(p[group]):
            path = f'{PLAN}.{group}[{i}]'
            key, deps = unit['id'], unit['depends_on']
            require(key not in graph, path+'.id', 'duplicate unit')
            require(unit['phase'] in p['phases'], path+'.phase', 'unknown phase')
            require(len(set(deps)) == len(deps), path+'.depends_on', 'duplicate dependency')
            graph[key] = deps
            if group == 'modules':
                catalog = unit['reading_catalog'].replace('docs/learning-plan-v3/', V3, 1)
                require(catalog in hashes, path+'.reading_catalog', 'missing catalog')
    for key, deps in graph.items():
        require(set(deps) <= graph.keys(), PLAN+'.'+key+'.depends_on', 'missing dependency')
    try:
        list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(f'{PLAN}.depends_on: {exc}') from exc
    sheet = p['source_sheet']
    snapshot = sheet['snapshot_path'].replace('docs/learning-plan-v3/', V3, 1)
    require(hashes.get(snapshot) == sheet['snapshot_sha256'], PLAN+'.source_sheet', 'snapshot mismatch')
    require(hashes.get(V2+'curriculum-v2.0.json') == p['old_baseline_sha256'],
            PLAN+'.old_baseline_sha256', 'baseline mismatch')
    require(graph.keys() == d['units'].keys(), WORK+'.units', 'unit IDs differ')
    for key, item in d['sources'].items():
        check(key, 'SourceID', WORK+'.sources.'+key)
        check(item, source, WORK+'.sources.'+key)
    require(d['integration_contracts']['G10']['source_id'] in d['sources'],
            WORK+'.integration_contracts.G10.source_id', 'unknown source')
    count = 0
    for key, lessons in d['units'].items():
        path = WORK+'.units.'+key
        check(lessons, (lesson,), path)
        for i, row in enumerate(lessons):
            validate_lesson(row, d['sources'], f'{path}[{i}]')
            count += 1
    return dict(modules=len(p['modules']), activities=len(p['activities']),
                lessons=count, sources=len(d['sources']))


def check_registry_ids(rows):
    first = {}
    for number, row in enumerate(rows, 1):
        field = f'{REGISTRY} row {number}.id'
        require(isinstance(row, dict), field, 'expected an object')
        require('id' in row, field, 'missing')
        task = row['id']
        require(scalar(task, 'Task'), field, 'expected ENG-Wnn-Dnn')
        if task in first:
            raise ValueError(f'{field}: duplicate {task} from row {first[task]}')
        first[task] = number


def scan(root, *, paths=None, assets=None):
    docs, hashes = {}, {}
    require(not root.is_symlink(), str(root), 'symlink')
    paths = paths or ('.',)
    files = []
    for name in paths:
        base = root
        for part in Path(name).parts:
            require(part != '..' and not Path(part).is_absolute(), name, 'invalid path')
            base /= part
            require(not base.is_symlink(), name, 'symlink')
        files.extend(base.rglob('*') if base.is_dir() else [base])
    for file in sorted(files):
        key = file.relative_to(root).as_posix()
        require(not file.is_symlink(), key, 'symlink')
        if file.is_dir():
            continue
        require(file.is_file(), key, 'special file')
        require(key not in ('development/PROGRESS.md', 'development/features.json'), key, 'development file in data layer')
        raw = file.read_bytes()
        hashes[key] = sha256(raw).hexdigest()
        if file.suffix.lower() == '.json':
            obj = decode(raw, key)
            legacy = key in (REGISTRY, 'projects/historical/sources/original-structure-records.json')
            require(isinstance(obj, list if legacy else dict), key, 'invalid root type')
            if key == REGISTRY:
                check_registry_ids(obj)
            docs[key] = obj
        elif file.suffix.lower() == '.jsonl':
            rows = []
            for n, line in enumerate(raw.splitlines(), 1):
                row = decode(line, f'{key}:{n}')
                check(row, 'Map', f'{key}:{n}')
                rows.append(row)
            docs[key] = rows
        if assets is not None and not any(
                part.startswith('.') or part == '__pycache__' for part in Path(key).parts
        ) and file.suffix != '.pyc':
            assets[key] = docs[key] if key in docs else raw.decode('utf-8')
    return docs, hashes



def validate_lesson(item, sources, path='draft'):
    check(item, lesson, path)
    mentor = item['mentor']
    ids = {r['source_id'] for r in mentor['readings']}
    ids.update(s for t in mentor['topics'] for s in t['source_ids'])
    missing = ids - sources.keys()
    require(not missing, path+'.mentor', f'unknown sources {missing}')
