from hashlib import sha256
from unittest.mock import patch
from tests.sample_data import build
import tempfile
import unittest
from pathlib import Path
import json

from engine.curriculum_loader import CurriculumLoader
from engine.schema_validator import check_registry_ids
from engine.state_engine import StateEngine
from engine.content_generator import ContentGenerator

def setUpModule():
    global DATA
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    DATA = Path(tmp.name)/'data'
    build(DATA)


class EngineTests(unittest.TestCase):
    def test_registry_id_contract(self):
        for row, reason in [(None, 'expected an object'), ({}, 'missing')] + [
                ({'id': value}, 'expected ENG-Wnn-Dnn')
                for value in (None, 1, [], '', 'ENG-W1-D01', 'ENG-W01-D01 ', 'ENG-W０１-D01')]:
            with self.subTest(row=row), self.assertRaises(ValueError) as error:
                check_registry_ids([{'id': 'ENG-W01-D01'}, row])
            self.assertEqual(str(error.exception), 'curriculum/v2/task-registry.json row 2.id: '+reason)

    def test_loader_reads_and_validates_data(self):
        result = CurriculumLoader(DATA).load()
        self.assertEqual(result["summary"]["modules"], 1)
        self.assertEqual(result["summary"]["lessons"], 1)
        self.assertTrue(result["labs"])
        self.assertTrue(result["projects"])
        with self.assertRaises(ValueError):
            CurriculumLoader(DATA).resolve("../outside")

        self.assertEqual(len(result['curriculum']['units']), 1)
        self.assertTrue(result['curriculum']['units']['F01']['lessons'])
        self.assertEqual(CurriculumLoader(DATA).resolve('docs/learning-plan-v3/daily-work.json'),
                         DATA/'curriculum/v3/daily-work.json')
        with self.assertRaises(ValueError):
            CurriculumLoader(DATA).resolve('user_records/state/current.json')

    def test_sample_replay(self):
        self.assertEqual(StateEngine(DATA).replay()['report']['tasks'], 3)

    def test_content_generator_returns_validated_review_draft(self):
        source = next(iter(json.loads((DATA/"curriculum/v3/daily-work.json").read_text())["units"].values()))[0]
        draft = {k: source[k] for k in ("reading_assignment", "task", "verification", "references", "mentor")}
        result = ContentGenerator(lambda prompt, context: draft, DATA).generate("draft")
        self.assertEqual(result["status"], "PENDING_REVIEW")
        bad = ContentGenerator(lambda prompt, context: {"unexpected": True}, DATA)
        with self.assertRaises(ValueError):
            bad.generate("draft")


        draft['mentor']['readings'][0]['source_id'] = 'SRC-000000000000'
        with self.assertRaisesRegex(ValueError, 'unknown sources'):
            ContentGenerator(lambda *_: json.dumps(draft), DATA).generate('draft')


class StateTests(unittest.TestCase):
    task = 'ENG-W01-D03'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'data'
        build(self.root)
        # These append tests exercise a separate task with no dependencies.
        registry = self.root/'curriculum/v2/task-registry.json'
        rows = json.loads(registry.read_text())
        rows[2]['prerequisites'] = []
        registry.write_text(json.dumps(rows))
        self.engine = StateEngine(self.root)

    def append(self, to, **kw):
        return self.engine.append(task_id=self.task, to=to, note='Study test', **kw)

    def evidence(self, kind, filename):
        name = f'evidence/{self.task}/{kind}s/test/{filename}'
        path = self.root/'user_records'/name
        path.parent.mkdir(parents=True)
        document = dict(task_id=self.task, submission_id='test')
        if kind == 'review':
            manifest = self.root/f'user_records/evidence/{self.task}/submissions/test/manifest.json'
            document.update(manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                            verdict='pass', acceptance_checks_passed=True, high_risk_defects=[])
        path.write_text(json.dumps(document))
        return {kind: name, kind+'_hash': sha256(path.read_bytes()).hexdigest()}

    def files(self):
        return self.engine.log_path.read_bytes(), self.engine.current_path.read_bytes()

    def test_authorization_and_commit(self):
        initial = self.files()[0]
        self.append('IN_PROGRESS')
        sub = self.evidence('submission', 'manifest.json')
        self.append('READY_FOR_REVIEW', **sub)
        pair = sub | self.evidence('review', 'review.json')
        before = self.files()
        for extra in ({}, {'learner_authorized': False}, {'learner_authorized': 1}):
            with self.assertRaisesRegex(ValueError, 'learner_authorized'):
                self.append('PASSED', **pair, **extra)
            self.assertEqual(before, self.files())
        row = self.append('PASSED', **pair, learner_authorized=True)
        state = self.engine.replay()
        self.assertEqual(state['current']['tasks'][self.task], 'PASSED')
        self.assertEqual(state['report']['head'], row['hash'])
        self.assertTrue(self.files()[0].startswith(initial))

    def test_rejected_events_preserve_both_files(self):
        before = self.files()
        with self.assertRaisesRegex(ValueError, 'illegal transition'):
            self.append('PASSED', learner_authorized=True)
        with self.assertRaises(ValueError):
            self.append('IN_PROGRESS', hours=-1)
        self.assertEqual(before, self.files())
        self.append('IN_PROGRESS')
        before = self.files()
        sub = self.evidence('submission', 'manifest.json')
        sub['submission_hash'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.append('READY_FOR_REVIEW', **sub)
        self.assertEqual(before, self.files())

    def test_tampered_log(self):
        log, current = self.files()
        self.engine.log_path.write_bytes(log.replace(b'Study session', b'Changed session', 1))
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.engine.rebuild_snapshot()
        self.assertEqual(current, self.files()[1])

    def test_snapshot_recovery(self):
        original = Path.replace

        def interrupt(path, target):
            if target == self.engine.current_path:
                raise OSError('interrupted')
            return original(path, target)

        with patch.object(Path, 'replace', interrupt):
            with self.assertRaisesRegex(RuntimeError, 'event committed'):
                self.append('IN_PROGRESS')
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            self.engine.replay()
        self.engine.rebuild_snapshot()
        self.assertEqual(self.engine.replay()['current']['tasks'][self.task], 'IN_PROGRESS')


if __name__ == '__main__':
    unittest.main()
