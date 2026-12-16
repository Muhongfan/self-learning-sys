"""Feature acceptance must never authorize a learner transition."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from engine.state_engine import StateEngine
from features.server import create_server
from tests.sample_data import build
from tests.test_sessions import collect, request, running, snapshot


@contextmanager
def learner_fixture():
    with TemporaryDirectory() as folder:
        root = Path(folder)/'data'
        build(root)
        with create_server(0, data_dir=root) as server:
            yield server


def record(server, status, **fields):
    state = request(server, '/api/state')
    return request(server, '/api/submit', dict(task_id=state['task_id'], head=state['head'],
                   note='Practice', **fields), status)


def approve(server, state):
    path = server.state.root/'user_records'/state['submission']
    result = dict(manifest_sha256=sha256(path.read_bytes()).hexdigest(), verdict='pass',
                  feedback='Fixture review', acceptance_checks_passed=True, high_risk_defects=[])
    response = request(server, '/api/review', dict(task_id=state['task_id'], head=state['head'],
                       mode='import', result=json.dumps(result)))
    if response['review'].get('test_session') != server.test_id:
        raise AssertionError('Review session does not match the server')
    return response['path']


def day_two(server):
    path = approve(server, collect(server))
    record(server, 200, to='PASSED', path=path, learner_authorized=True)
    record(server, 200, to='IN_PROGRESS')


class AcceptanceBoundaryTests(unittest.TestCase):
    def test_day_two_isolation(self):
        with running() as test, running(learner_fixture) as learner:
            for server in (test, learner):
                day_two(server)
                self.assertEqual(server.state.status()['task_id'], 'ENG-W01-D02')
            before = snapshot(learner.state.root.parent)
            pending = collect(test)
            path = approve(test, pending)
            record(test, 200, to='PASSED', path=path, learner_authorized=True)
            self.assertEqual(test.state.status()['task_id'], 'ENG-W01-D03')
            # Development decisions live outside the data tree.
            (test.state.root.parent/'PROGRESS.md').write_text('Feature accepted')
            request(learner, '/api/submit', dict(to='PASSED', feature_accepted=True), 400)
            request(learner, '/api/state', expected=409, session_id=test.test_id)
            self.assertEqual(snapshot(learner.state.root.parent), before)
            engine = learner.state
            self.assertEqual(engine.status()['task_id'], 'ENG-W01-D02')
            with self.assertRaisesRegex(ValueError, 'different session'):
                StateEngine(test.state.root).replay()

            def copy(relative):
                raw = (test.state.root/'user_records'/relative).read_bytes()
                self.assertEqual(json.loads(raw)['test_session'], test.test_id)
                target = engine.root/'user_records'/relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                return sha256(raw).hexdigest()

            submission = pending['submission']
            digest = copy(submission)
            copy(path)
            state = engine.status()
            start = snapshot(engine.state_dir)
            record(learner, 400, to='READY_FOR_REVIEW', path=submission)
            with self.assertRaisesRegex(ValueError, 'different session'):
                engine.append(task_id=state['task_id'], to='READY_FOR_REVIEW', note='Copied',
                              submission=submission, submission_hash=digest)
            self.assertEqual(snapshot(engine.state_dir), start)

            own = collect(learner)
            review = approve(learner, own)
            saved = snapshot(engine.state_dir)
            record(learner, 400, to='PASSED', path=path, learner_authorized=True)
            record(learner, 400, to='PASSED', path=review, learner_authorized=False)
            record(learner, 400, to='PASSED', path=review, feature_accepted=True)
            self.assertEqual(snapshot(engine.state_dir), saved)
            record(learner, 200, to='PASSED', path=review, learner_authorized=True)
            self.assertEqual(engine.status()['task_id'], 'ENG-W01-D03')

    def test_direct_append_rechecks_review(self):
        with running(learner_fixture) as learner:
            state = collect(learner)
            path = approve(learner, state)
            engine = learner.state
            review = engine.root/'user_records'/path
            original = json.loads(review.read_bytes())
            before = snapshot(engine.state_dir)
            for changes in (dict(verdict='rework'), dict(manifest_sha256='0'*64),
                            dict(test_session='1'*64), dict(acceptance_checks_passed=False),
                            dict(high_risk_defects=['unresolved'])):
                review.write_text(json.dumps(original | changes))
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    engine.append(task_id=state['task_id'], to='PASSED', note='Direct',
                                  submission=state['submission'], submission_hash=original['manifest_sha256'],
                                  review=path, review_hash=sha256(review.read_bytes()).hexdigest(),
                                  learner_authorized=True)
                self.assertEqual(snapshot(engine.state_dir), before)
