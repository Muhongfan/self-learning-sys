from hashlib import sha256
import json

from engine.schema_validator import CURRENT, LOG, REGISTRY
from engine.schema_validator.contracts import check, event, fields, require


submit = fields('submission:Path submission_hash:H')
review = submit | fields('review:Path review_hash:H')
TRANSITIONS = {
    ('NOT_STARTED', 'IN_PROGRESS'): {},
    ('REWORK_REQUIRED', 'IN_PROGRESS'): {},
    ('IN_PROGRESS', 'READY_FOR_REVIEW'): submit,
    ('READY_FOR_REVIEW', 'REWORK_REQUIRED'): review | {'withdrawal': 'false'},
    ('READY_FOR_REVIEW', 'PASSED'): review | {'learner_authorized': 'true'},
}


def check_session(document, test_id):
    require(isinstance(document, dict) and document.get('test_session') == test_id and
            ('test_session' in document) == (test_id is not None),
            'evidence', 'Evidence belongs to a different session')


def project(docs, hashes, test_id=None):
    tasks = {row['id']: 'NOT_STARTED' for row in docs[REGISTRY]}
    pending = {}
    prev = None
    for n, row in enumerate(docs[LOG], 1):
        path = f'{LOG}:{n}'
        for k in ('from', 'to'):
            check(row.get(k), 'S', path+'.'+k)
        pair = row['from'], row['to']
        require(pair in TRANSITIONS, path+'.to', 'illegal transition')
        version = {'workflow_version?' if n == 1 else 'workflow_version': '2'}
        check(row, event | version | TRANSITIONS[pair], path)
        task = row['task_id']
        require(tasks.get(task) == row['from'], path+'.from', 'unknown task or inconsistent state')
        require(row['seq'] == n, path+'.seq', 'sequence gap')
        require(row['previous'] == prev, path+'.previous', 'broken chain')
        content = {k:v for k,v in row.items() if k != 'hash'}
        raw = json.dumps(content, sort_keys=True, ensure_ascii=False,
                         separators=(',', ':'), allow_nan=False).encode()
        require(sha256(raw).hexdigest() == row['hash'], path+'.hash', 'digest mismatch')
        for kind, name in [('submission','manifest.json'), ('review','review.json')]:
            if kind not in row:
                continue
            value = row[kind]
            parts = value.split('/')
            require(len(parts) == 5 and parts[:3] == ['evidence', task, kind+'s']
                    and parts[3] not in ('', '.', '..') and parts[4] == name,
                    path+'.'+kind, 'invalid evidence path')
            require(hashes.get('user_records/'+value) == row[kind+'_hash'],
                    path+'.'+kind+'_hash', 'missing evidence or digest mismatch')
            check_session(docs['user_records/'+value], test_id)
        if 'submission' in row:
            ref = row['submission'], row['submission_hash']
            if 'review' in row:
                require(pending.pop(task, None) == ref, path+'.submission', 'wrong submission')
            else:
                pending[task] = ref
        tasks[task], prev = row['to'], row['hash']

    return dict(schema=1, curriculum_version='2.0', tasks=tasks, last_event=prev)


def events(docs, hashes, test_id=None):
    current = project(docs, hashes, test_id)
    require(current == docs[CURRENT], CURRENT, 'snapshot differs from replay')
    return dict(events=len(docs[LOG]), tasks=len(current['tasks']),
                head=current['last_event'], log_sha256=hashes[LOG])
