"""Build a miniature, fictional dataset in a new disposable directory only."""
from hashlib import sha256
import json
from pathlib import Path

from engine.schema_validator import LOG, PLAN, REGISTRY, V2, V3, WORK
from engine.schema_validator.contracts import daily, lesson, proposal, source
from engine.state_engine import StateEngine


def example(spec):
    if isinstance(spec, dict):
        return {key: example(value) for key, value in spec.items() if not key.endswith('?')}
    if isinstance(spec, (list, tuple)):
        return [example(spec[0])]
    if spec.endswith('|null'):
        return None
    if spec.endswith(('[]', '[+]')):
        return [example(spec.split('[')[0])]
    if spec.startswith('='):
        return spec[1:]
    return {'S': 'sample', 'B': False, 'false': False, 'I': 0, 'N': 1, 'P': 1,
            'Range': [1, 2], 'Empty': [], 'Map': {}, 'D': '2026-01-01',
            'Path': 'sample.txt', 'H': '0'*64, 'URL': 'https://example.org/',
            'SourceID': 'SRC-111111111111'}[spec]


def build(root):
    root.mkdir()
    def write(name, value):
        path = root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = (value if isinstance(value, str) else json.dumps(value)).encode()
        path.write_bytes(raw)
        return sha256(raw).hexdigest()

    plan = example(proposal)
    plan['activities'] = []
    plan['modules'][0].update(id='F01', depends_on=[], reading_catalog=V3+'sample.txt')
    plan['old_baseline_sha256'] = write(V2+'curriculum-v2.0.json', dict(version='2.0', weeks=[{}]))
    plan['source_sheet'].update(snapshot_path=V3+'sample.txt',
                                snapshot_sha256=write(V3+'sample.txt', 'Sample catalog'))
    write(PLAN, plan)
    work = example(daily)
    work.update(units={'F01': [example(lesson)]}, sources={example('SourceID'): example(source)})
    write(WORK, work)
    registry = []
    for day in range(1, 4):
        task = f'ENG-W01-D{day:02}'
        ticket = f'tickets/{task}.json'
        name = f'labs/w01/day{day:02}/requirements.md'
        write(name, 'Example template')
        files = ['notes.md', name, 'result.json']
        if day == 2:
            files += [f'practice-{i}.txt' for i in range(5)]
        write(V2+ticket, dict(id=task, planning_status='DETAILED', deliverables=files,
                              implementation=['Practice'], verification=['Check the result'],
                              learning_goals=['Example']))
        registry.append(dict(id=task, ticket='accelerator/'+ticket, week=1, day=day,
                             topic='Example', prerequisites=[registry[-1]['id']] if registry else []))
    write(REGISTRY, registry)
    for folder in ('projects/historical', 'projects/portfolio', 'projects/evidence-assets',
                   'user_records/evidence', 'user_records/evidence-v3'):
        write(folder+'/example.txt', 'Example')
    write(LOG, '')
    engine = StateEngine(root)
    engine.rebuild_snapshot()
    engine.append(task_id=registry[0]['id'], to='IN_PROGRESS', note='Study session')


if __name__ == '__main__':
    build(Path('data'))
