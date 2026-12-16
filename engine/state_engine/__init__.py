"""Serialized event writes and read-only verification of the derived snapshot."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, Optional

from engine.curriculum_loader import CurriculumLoader
from engine.schema_validator import CURRENT, LOG, REGISTRY, ROOT, scan
from engine.schema_validator.contracts import check, require
from .replay import TRANSITIONS, check_session, events, project


READINESS_REQUIRED = ('IN_PROGRESS', 'READY_FOR_REVIEW')


class Readiness(NamedTuple):
    code: Optional[str]
    reason: Optional[str] = None
    advisory: Optional[str] = None


class StateEngine:
    def __init__(self, data_dir=None, *, test_id=None):
        self.root = Path(data_dir) if data_dir else ROOT / 'data'
        if test_id is not None:
            check(test_id, 'H', 'test session')
            require(self.root.resolve() != (ROOT/'data').resolve(), 'test session', 'Use isolated test data')
        self.test_id = test_id
        self.loader = CurriculumLoader(self.root)
        self.log_path = self.root / LOG
        self.current_path = self.root / CURRENT
        self.state_dir = self.log_path.parent

    @contextmanager
    def _locked(self, exclusive=False):
        # Lock a stable directory inode across atomic file replacements.
        fd = os.open(self.state_dir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            yield
        finally:
            os.close(fd)

    def _read(self, snapshot=True):
        paths = [REGISTRY, LOG, 'user_records/evidence']
        if snapshot:
            paths.append(CURRENT)
        return scan(self.root, paths=paths)

    def _check_new_evidence(self, docs, row):
        # Called after path, digest, pending submission and authorization checks.
        if 'submission' not in row:
            return
        path = row['submission']
        manifest = docs['user_records/'+path]
        check(manifest, 'Map', 'manifest')
        require(manifest.get('task_id') == row['task_id'] and
                manifest.get('submission_id') == Path(path).parent.name,
                'manifest', 'This submission belongs to a different task')
        if 'review' not in row:
            return
        review = docs['user_records/'+row['review']]
        check(review, 'Map', 'review')
        require(review.get('submission_id') == manifest['submission_id'] and
                review.get('manifest_sha256') == row['submission_hash'],
                'review', 'The review does not match this submission')
        if row['to'] == 'PASSED':
            require(review.get('verdict') == 'pass' and review.get('acceptance_checks_passed') is True
                    and review.get('high_risk_defects') == [], 'review', 'The review did not pass')
        else:
            require(review.get('verdict') == 'rework', 'review', 'The review did not request changes')

    def replay(self):
        with self._locked():
            docs, hashes = self._read()
            return {'report': events(docs, hashes, self.test_id), 'current': docs[CURRENT]}

    def rebuild_snapshot(self):
        """Recover a missing or stale cache after interruption of a committed append."""
        with self._locked(True):
            docs, hashes = self._read(snapshot=False)
            current = project(docs, hashes, self.test_id)
            self._commit(current)
            return current

    def _commit(self, current, log=None):
        # Prepare both files before committing. The log is authoritative after a crash.
        with TemporaryDirectory(dir=self.state_dir) as tmp:
            files = {self.current_path: (json.dumps(current, indent=2)+'\n').encode()}
            if log is not None:
                files[self.log_path] = log
            for target, raw in files.items():
                with (Path(tmp)/target.name).open('xb') as out:
                    os.fchmod(out.fileno(), 0o600)
                    out.write(raw)
                    out.flush()
                    os.fsync(out.fileno())
            if log is not None:
                (Path(tmp)/self.log_path.name).replace(self.log_path)
            try:
                (Path(tmp)/self.current_path.name).replace(self.current_path)
            except OSError as exc:
                if log is not None:
                    raise RuntimeError('event committed; call rebuild_snapshot before continuing') from exc
                raise

    def append(self, *, task_id, to, note, hours=0, actor='learner', expected_head=None, **evidence):
        allowed = {'submission', 'submission_hash', 'review', 'review_hash',
                   'withdrawal', 'learner_authorized'}
        require(evidence.keys() <= allowed, 'event', 'unexpected fields')
        check(task_id, 'Task', 'task_id')
        with self._locked(True):
            docs, hashes = self._read()
            report = events(docs, hashes, self.test_id)
            if expected_head is not None:
                require(report['head'] == expected_head, 'state', 'Progress has changed. Refresh the page')
            tasks = docs[CURRENT]['tasks']
            require(task_id in tasks, 'task_id', 'unknown task')
            if to in READINESS_REQUIRED:
                result = self._readiness(docs, task_id)
                require(result.code == 'READY', task_id, result.reason)
            row = dict(seq=report['events']+1, previous=report['head'],
                       at=datetime.now(timezone.utc).isoformat(), task_id=task_id,
                       to=to, actor=actor, note=note, hours=hours, workflow_version=2,
                       **{'from': tasks[task_id]}, **evidence)
            canonical = json.dumps(row, sort_keys=True, ensure_ascii=False,
                                   separators=(',', ':'), allow_nan=False).encode()
            row['hash'] = sha256(canonical).hexdigest()
            docs[LOG].append(row)
            current = project(docs, hashes, self.test_id)
            self._check_new_evidence(docs, row)
            raw = self.log_path.read_bytes()
            require(sha256(raw).hexdigest() == hashes[LOG], LOG, 'log changed during append')
            if raw and not raw.endswith(b'\n'):
                raw += b'\n'
            self._commit(current, raw + json.dumps(row, ensure_ascii=False).encode() + b'\n')
            return row

    def _readiness(self, docs, task_id):
        task = next((t for t in docs[REGISTRY] if t['id'] == task_id), None)
        require(task, task_id, 'unknown task')
        try:
            ticket = self.loader.ticket(task)
            if ticket is None:
                return Readiness('MISSING_TICKET', 'The lesson ticket is missing.')
            if ticket['planning_status'] == 'DRAFT':
                return Readiness('DRAFT', 'This lesson is still a draft.')
            check(task.get('prerequisites'), 'Task[]', task_id+'.prerequisites')
        except ValueError as exc:
            return Readiness('INVALID', f'Invalid lesson configuration. {exc}')
        pending = [p for p in task['prerequisites'] if docs[CURRENT]['tasks'].get(p) != 'PASSED']
        if pending:
            return Readiness('PREREQUISITES', 'Complete these tasks first: ' + ', '.join(pending))
        # Course quality is advisory only. Never use it to grant or revoke actions.
        advisory = None
        if ticket.get('senior_quality') in ('NOT_MET', 'PARTIAL'):
            advisory = 'Senior course standard not met. You can still start and submit for review.'
        return Readiness('READY', advisory=advisory)

    def readiness(self, task_id):
        """Inspect a lesson without selecting it or writing a learning event."""
        check(task_id, 'Task', 'task_id')
        with self._locked():
            docs, hashes = self._read()
            events(docs, hashes, self.test_id)
            result = self._readiness(docs, task_id)
            return dict(task_id=task_id, readiness=result.code, reason=result.reason,
                        advisory=result.advisory)

    def _status(self, docs, hashes):
        report = events(docs, hashes, self.test_id)
        tasks = docs[CURRENT]['tasks']
        active = next((k for k,v in tasks.items() if v not in ('PASSED','NOT_STARTED')), None)
        key = active or next((t['id'] for t in docs[REGISTRY]
                              if tasks[t['id']] == 'NOT_STARTED'), None)
        status = tasks.get(key)
        actions = [target for source, target in TRANSITIONS if source == status]
        result = Readiness(None)
        if key and status != 'READY_FOR_REVIEW':
            result = self._readiness(docs, key)
            if result.code != 'READY':
                actions = []
        path_hint = None
        if 'READY_FOR_REVIEW' in actions:
            path_hint = f'evidence/{key}/submissions/<id>/manifest.json'
        elif status == 'READY_FOR_REVIEW':
            path_hint = f'evidence/{key}/reviews/<id>/review.json'
        last = next((r for r in reversed(docs[LOG]) if r['task_id'] == key), {})
        feedback = None
        if status in ('REWORK_REQUIRED', 'IN_PROGRESS'):
            previous = next((r['review'] for r in reversed(docs[LOG])
                             if r['task_id'] == key and r['to'] == 'REWORK_REQUIRED'), None)
            if previous:
                feedback = docs['user_records/'+previous].get('feedback')
        return dict(task_id=key, status=status, actions=actions, path_hint=path_hint,
                    draft_workspace=status == 'IN_PROGRESS' and result.code == 'DRAFT',
                    readiness=result.code, reason=result.reason, advisory=result.advisory,
                    rework_feedback=feedback,
                    head=report['head'], submission=last.get('submission'),
                    passed=list(tasks.values()).count('PASSED'), total=len(tasks))

    def status(self):
        with self._locked():
            return self._status(*self._read())

    def allowed_actions(self):
        return self.status()['actions']

    def submit(self, *, task_id, to, head, note, path='', learner_authorized=False):
        with self._locked():
            docs, hashes = self._read()
            state = self._status(docs, hashes)
            if task_id == state['task_id'] and to in READINESS_REQUIRED:
                require(state['readiness'] == 'READY', task_id, state['reason'] or 'Lesson not ready')
            require(task_id == state['task_id'] and head == state['head'] and to in state['actions'],
                    'state', 'The task or its status has changed. Refresh the page')
            require(learner_authorized is (to == 'PASSED'), 'learner_authorized', 'Check your authorization')
            evidence = {}
            if to == 'IN_PROGRESS':
                require(path == '', 'path', 'Starting a task requires no evidence')
            else:
                check(path, 'Path', 'path')
                kind = 'submission' if to == 'READY_FOR_REVIEW' else 'review'
                key = 'user_records/'+path
                require(key in docs and isinstance(docs[key], dict), 'path', 'The evidence file is missing or invalid')
                evidence = {kind: path, kind+'_hash': hashes[key]}
                if kind == 'review':
                    sub = state['submission']
                    evidence.update(submission=sub, submission_hash=hashes['user_records/'+sub])
                    if to == 'PASSED':
                        evidence['learner_authorized'] = True
                    else:
                        evidence['withdrawal'] = False
        return self.append(task_id=task_id, to=to, expected_head=head, note=note, **evidence)

    def publish_evidence(self, task_id, head, kind, document):
        """Publish a complete immutable record only while the task is current."""
        check(task_id, 'Task', 'task_id')
        check(head, 'H', 'head')
        with self._locked(True):
            state = self._status(*self._read())
            require((state['task_id'], state['head']) == (task_id, head), 'state', 'Progress has changed')
            if kind == 'submission':
                require('READY_FOR_REVIEW' in state['actions'], 'state', state['reason'] or 'Start the task first')
                identifier = document['submission_id']
                check(identifier, 'H', 'submission_id')
                name = 'manifest.json'
            else:
                require(kind == 'review' and state['status'] == 'READY_FOR_REVIEW',
                        'state', 'Submit your work for review first')
                identifier = head
                name = 'review.json'
            if self.test_id is not None and 'test_session' not in document:
                document = dict(document, test_session=self.test_id)
            check_session(document, self.test_id)
            relative = Path('evidence')/task_id/(kind+'s')/identifier/name
            target = self.root/'user_records'/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            require(not target.exists(), 'evidence', 'Already saved. Refresh the page')
            with TemporaryDirectory(dir=self.state_dir) as tmp:
                staged = Path(tmp)/name
                staged.write_text(json.dumps(document, ensure_ascii=False, allow_nan=False),
                                  encoding='utf-8')
                os.link(staged, target)
            return relative.as_posix()

    def pending_review(self, task_id, head):
        with self._locked():
            docs, hashes = self._read()
            state = self._status(docs, hashes)
            require((task_id, head, 'READY_FOR_REVIEW') ==
                    (state['task_id'], state['head'], state['status']), 'state', 'Refresh the task awaiting review')
            key = 'user_records/'+state['submission']
            path = f'evidence/{task_id}/reviews/{head}/review.json'
            review = docs.get('user_records/'+path)
            if review is not None:
                check_session(review, self.test_id)
            return docs[key], hashes[key], path, review
