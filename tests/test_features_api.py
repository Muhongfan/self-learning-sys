"""HTTP integration tests. All application instances use disposable data copies."""
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
from tests.sample_data import build
import socket
import tempfile
import threading
import unittest
from urllib.parse import urlencode

from features.server import create_server, STATIC


class FeatureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'data'
        build(self.root)
        options = dict(data_dir=self.root, provider=lambda topic, ctx: ctx['example'])
        try:
            self.server = create_server(0, **options)
            self.tcp = True
        except PermissionError:
            # Sandboxes may forbid listen(). Exercise the same HTTP handler over a socket pair.
            self.server = create_server(bind_and_activate=False, **options)
            self.tcp = False
        self.addCleanup(self.server.server_close)
        self.assertEqual(self.server.state.root, self.root)
        self.assertEqual(self.server.generator.loader.root, self.root)
        self.assertEqual(self.server.loader.root, self.root)
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
        self.server.state.log_path.write_bytes(b'')
        self.server.state.rebuild_snapshot()
        if self.tcp:
            thread = threading.Thread(target=self.server.serve_forever, args=(0.02,))
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(self.server.shutdown)

    def request(self, path, body=None, status=200, **headers):
        conn = HTTPConnection('127.0.0.1', self.server.server_port, timeout=8)
        if not self.tcp:
            conn.sock, peer = socket.socketpair()
            conn.sock.settimeout(8)
            worker = threading.Thread(target=self.server.process_request_thread,
                                      args=(peer, ('127.0.0.1', 1)))

        try:
            if body is not None:
                headers.setdefault('Content-Type', 'application/json')
                if not isinstance(body, bytes):
                    body = json.dumps(body).encode()
            # Queue small fixtures before the handler can reject headers and
            # close the socket between HTTPConnection's two writes.
            queued = not self.tcp and len(body or b'') <= 4096
            if not self.tcp and not queued:
                worker.start()
            conn.request('GET' if body is None else 'POST', path, body, headers)
            if queued:
                worker.start()
            response = conn.getresponse()
            content = response.read()
            self.assertEqual(response.status, status, content[:300])
            if response.headers.get_content_type() == 'application/json':
                result = json.loads(content)
                if status >= 400:
                    self.assertTrue(result['error'])
                return result
            return content
        finally:
            conn.close()
            if not self.tcp:
                if worker.ident is None:
                    peer.close()
                else:
                    worker.join()

    def test_static_budget_and_entry_points(self):
        files = [p for p in STATIC.rglob('*') if p.is_file()]
        self.assertLessEqual(sum(p.stat().st_size for p in files), 100_000)
        page = self.request('/')
        for name in ('today', 'submit', 'generate'):
            self.assertIn(f'id="{name}"'.encode(), page)
            self.assertTrue(self.request('/js/'+name+'.js'))
        for file in files:
            self.assertEqual(self.request('/'+file.relative_to(STATIC).as_posix()), file.read_bytes())

    def test_isolation(self):
        for path in ('/data/user_records/state/current.json', '/js/../../data/', '/engine/',
                     '/%2e%2e/data/', '/server.py', '/api/drafts/save'):
            self.request(path, status=404)
        self.request('/api/state', status=403, Host='other.example')
        self.request('/api/generate', {'topic':'x'}, 403, Origin='https://other.example')
        self.assertFalse(self.server.generator.pending)

    def test_invalid_requests(self):
        for raw in (b'{', b'[]', b'{"topic":"x","topic":"y"}',
                    {'topic':' '}, {'topic':'x'*501}, {'topic':'x','extra':1}):
            self.request('/api/generate', raw, 400)
        self.request('/api/generate', b'', 400, **{'Content-Length':'65537'})
        self.request('/api/generate', {}, 400, **{'Content-Type':'text/plain'})
        self.request('/api/materials?name=a&name=b', status=400)
        self.assertFalse(self.server.generator.pending)

    def test_today_and_material_scope(self):
        today = self.request('/api/today')
        state, day = today['state'], today['day']
        self.assertEqual(state, self.request('/api/state'))
        self.assertEqual(state['actions'], self.server.state.allowed_actions())
        self.assertEqual(state['task_id'], day['id'])
        self.assertTrue(day['lesson'])
        name = day['materials'][0]
        item = self.request('/api/materials?'+urlencode(dict(name=name)))
        self.assertEqual(item['text'], (self.root/'labs'/name).read_text())
        for bad in ('../user_records/state/current.json', 'w01/day02/requirements.md'):
            self.request('/api/materials?'+urlencode(dict(name=bad)), status=400)

    def files(self):
        engine = self.server.state
        return engine.log_path.read_bytes(), engine.current_path.read_bytes()

    def transition(self, to, status=200, **fields):
        state = self.request('/api/state')
        payload = dict(task_id=state['task_id'], head=state['head'], note='Test note', to=to)
        before = self.files()
        self.request('/api/submit', payload | fields, status)
        if status != 200:
            self.assertEqual(self.files(), before)
        return state

    def prepare_review(self):
        initial = self.transition('IN_PROGRESS')
        task = initial['task_id']
        self.transition('READY_FOR_REVIEW', 400, path='../state/current.json')
        submission = f'evidence/{task}/submissions/sample/manifest.json'
        manifest = self.root/'user_records'/submission
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(dict(task_id=task, submission_id='sample')))
        self.transition('READY_FOR_REVIEW', 400, path=submission, head=initial['head'])
        self.transition('READY_FOR_REVIEW', path=submission)
        self.assertEqual(self.request('/api/state')['submission'], submission)
        path = f'evidence/{task}/reviews/sample/review.json'
        review = self.root/'user_records'/path
        review.parent.mkdir(parents=True, exist_ok=True)
        body = dict(submission_id='sample', manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                    verdict='pass', acceptance_checks_passed=True, high_risk_defects=[])
        review.write_text(json.dumps(body))
        return path, review, body

    def pass_first_task(self):
        self.transition('PASSED', 400, learner_authorized=True)
        path, review, body = self.prepare_review()
        for value in (False, 1, 'true'):
            self.transition('PASSED', 400, path=path, learner_authorized=value)
        for bad in (dict(manifest_sha256='0'*64), dict(high_risk_defects=['risk']),
                    dict(acceptance_checks_passed=False)):
            review.write_text(json.dumps(body | bad))
            self.transition('PASSED', 400, path=path, learner_authorized=True)
        review.write_text(json.dumps(body))
        previous = self.transition('PASSED', path=path, learner_authorized=True)
        state = self.request('/api/state')
        self.assertEqual(state['passed'], 1)
        self.assertNotEqual(state['task_id'], previous['task_id'])
        self.assertEqual(self.server.state.replay()['report']['events'], 3)

    def test_pass_requires_authorization_and_matching_evidence(self):
        self.pass_first_task()

    def test_registry_errors_precede_lookup_and_replay(self):
        self.transition('IN_PROGRESS')
        path = self.root/'curriculum/v2/task-registry.json'
        original = path.read_bytes()
        rows = json.loads(original)
        task = rows[0]['id']
        before = self.files()
        replay = self.server.state.replay()
        for row, reason in [({}, 'missing'), ({'id': 3}, 'expected ENG-Wnn-Dnn'),
                            (dict(rows[0], ticket='other.json'), f'duplicate {task} from row 1')]:
            path.write_text(json.dumps(rows + [row]))
            expected = f'curriculum/v2/task-registry.json row {len(rows)+1}.id: {reason}'
            for url in ('/api/today', '/api/readiness?task_id='+task):
                self.assertEqual(self.request(url, status=400)['error'], expected)
            for read in (lambda: self.server.loader.day(task), self.server.state.replay):
                with self.assertRaises(ValueError) as error:
                    read()
                self.assertEqual(str(error.exception), expected)
            self.assertEqual(self.files(), before)
        path.write_bytes(original)
        self.assertEqual(self.server.state.replay(), replay)
        self.assertEqual(self.files(), before)

    def test_readiness_uses_actual_ticket_without_advancing(self):
        registry = self.root/'curriculum/v2/task-registry.json'
        rows = json.loads(registry.read_text())
        for week in (2, 3):
            task = f'ENG-W{week:02}-D01'
            rows.append(dict(id=task, week=week, day=1, topic='Upcoming',
                             planning_status='REGISTRY_ONLY', prerequisites=[rows[-1]['id']],
                             ticket=f'accelerator/tickets/{task}.json'))
        registry.write_text(json.dumps(rows))
        (registry.parent/'tickets/ENG-W03-D01.json').write_text(
            json.dumps(dict(id='ENG-W03-D01', planning_status='DRAFT')))
        engine = self.server.state
        engine.rebuild_snapshot()
        before = self.files()
        for task, expected in [('ENG-W02-D01', 'MISSING_TICKET'), ('ENG-W03-D01', 'DRAFT'),
                               ('ENG-W01-D02', 'PREREQUISITES')]:
            result = self.request('/api/readiness?task_id='+task)
            self.assertEqual(result['readiness'], expected)
            self.assertTrue(result['reason'])
            with self.assertRaisesRegex(ValueError, result['reason']):
                engine.append(task_id=task, to='IN_PROGRESS', note='Direct start')
        self.request('/api/readiness?task_id=ENG-W99-D01', status=400)
        self.assertEqual(self.files(), before)
        self.pass_first_task()
        state = self.request('/api/today')['state']
        self.assertEqual((state['task_id'], state['readiness']), ('ENG-W01-D02', 'READY'))
        _, work = self.workspace()
        self.assertEqual(len(work['files']), 8)

    def set_senior_quality(self, result, task='ENG-W01-D01'):
        path = self.root/f'curriculum/v2/tickets/{task}.json'
        ticket = json.loads(path.read_text())
        path.write_text(json.dumps(ticket | dict(senior_quality=result)))

    def test_senior_notice_allows_start_and_workspace_submission(self):
        before = self.files()
        for quality in ('NOT_MET', 'PARTIAL', 'MET', 'NOT_ASSESSED', 'NOT_APPLICABLE'):
            self.set_senior_quality(quality)
            check = self.request('/api/readiness?task_id=ENG-W01-D01')
            state = self.request('/api/today')['state']
            self.assertEqual(state['actions'], ['IN_PROGRESS'])
            for result in (check, state):
                self.assertEqual(result['readiness'], 'READY')
                self.assertIsNone(result['reason'])
                self.assertEqual(bool(result['advisory']), quality in ('NOT_MET', 'PARTIAL'))
            self.assertEqual(check['advisory'], state['advisory'])
        self.assertEqual(self.files(), before)
        self.set_senior_quality('NOT_MET')
        self.collected()
        self.assertEqual(self.request('/api/state')['status'], 'READY_FOR_REVIEW')

    def test_senior_notice_allows_external_submission(self):
        self.set_senior_quality('PARTIAL')
        self.prepare_review()
        self.assertEqual(self.request('/api/state')['status'], 'READY_FOR_REVIEW')

    def test_senior_result_does_not_override_prerequisites(self):
        task = 'ENG-W01-D02'
        for quality in ('MET', 'NOT_MET'):
            self.set_senior_quality(quality, task)
            check = self.request('/api/readiness?task_id='+task)
            self.assertEqual(check['readiness'], 'PREREQUISITES')
            with self.assertRaisesRegex(ValueError, 'Complete these tasks first'):
                self.server.state.append(task_id=task, to='IN_PROGRESS', note='Attempt')

    def test_blocked_lesson_stays_visible_and_cannot_start(self):
        task = 'ENG-W01-D01'
        file = self.root/f'curriculum/v2/tickets/{task}.json'
        ticket = json.loads(file.read_text())
        before = self.files()
        file.unlink()
        for raw, expected in [(None, 'MISSING_TICKET'), ('{', 'INVALID'),
                              (json.dumps(ticket | dict(id='ENG-W01-D02')), 'INVALID'),
                              (json.dumps(ticket | dict(deliverables=[], senior_quality='MET')), 'INVALID'),
                              (json.dumps(ticket | dict(senior_quality='UNKNOWN')), 'INVALID'),
                              (json.dumps(ticket | dict(planning_status='DRAFT', senior_quality='NOT_MET')), 'DRAFT')]:
            if raw is not None:
                file.write_text(raw)
            today = self.request('/api/today')
            self.assertEqual(today['day']['id'], task)
            self.assertEqual(today['state']['readiness'], expected)
            self.assertTrue(today['state']['reason'])
            self.assertEqual(today['state']['actions'], [])
            self.transition('IN_PROGRESS', 400)
        self.assertEqual(self.files(), before)
        file.write_text(json.dumps(ticket))
        self.transition('IN_PROGRESS')

    def test_readiness_rechecked_on_all_submission_paths(self):
        key, work = self.workspace()
        task = key['task_id']
        for name in work['files']:
            (Path(work['directory'])/name).write_text('{"done": true}')
        path = f'evidence/{task}/submissions/sample/manifest.json'
        manifest = self.root/'user_records'/path
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps(dict(task_id=task, submission_id='sample')))
        ticket = self.root/f'curriculum/v2/tickets/{task}.json'
        engine = self.server.state
        before = self.files()
        ticket.unlink()
        for status in ('MISSING_TICKET', 'DRAFT'):
            if status == 'DRAFT':
                ticket.write_text(json.dumps(dict(id=task, planning_status='DRAFT', senior_quality='MET')))
            state = self.request('/api/state')
            self.assertEqual(state['readiness'], status)
            self.assertEqual(state['actions'], [])
            self.assertEqual(self.request('/api/collect', dict(key, note='Collect'), 400)['error'],
                             task+': '+state['reason'])
            self.transition('READY_FOR_REVIEW', 400, path=path)
            with self.assertRaises(ValueError):
                engine.publish_evidence(task, key['head'], 'submission', dict(submission_id='a'*64))
            with self.assertRaises(ValueError):
                engine.append(task_id=task, to='READY_FOR_REVIEW', note='Direct submission',
                              submission=path, submission_hash=sha256(manifest.read_bytes()).hexdigest())
            self.assertEqual(engine.replay()['current']['tasks'][task], 'IN_PROGRESS')
            self.assertEqual(list(manifest.parent.parent.iterdir()), [manifest.parent])
            self.assertEqual(self.files(), before)

    def test_existing_submission_survives_ticket_removal(self):
        path, review, body = self.prepare_review()
        (self.root/'curriculum/v2/tickets/ENG-W01-D01.json').unlink()
        before = self.files()
        self.server.state.rebuild_snapshot()
        self.assertEqual(self.files(), before)
        self.assertIn('PASSED', self.request('/api/state')['actions'])
        review.write_text(json.dumps(body | dict(verdict='rework', acceptance_checks_passed=False)))
        self.transition('REWORK_REQUIRED', path=path)
        self.transition('IN_PROGRESS', 400)

    def test_rework(self):
        path, review, body = self.prepare_review()
        self.transition('REWORK_REQUIRED', 400, path=path)
        review.write_text(json.dumps(body | dict(verdict='rework', acceptance_checks_passed=False)))
        self.transition('REWORK_REQUIRED', path=path)
        self.assertEqual(self.request('/api/state')['actions'], ['IN_PROGRESS'])
        self.transition('IN_PROGRESS')
        self.assertEqual(self.request('/api/state')['passed'], 0)

    def test_preview_confirm_save_once(self):
        before = self.files()
        folder = self.root/'curriculum/drafts'
        preview = self.request('/api/generate', dict(topic='Test topic'))
        target = folder/(preview['id']+'.json')
        payload = dict(id=preview['id'], confirmed=True)
        for bad in (dict(confirmed=False), dict(confirmed=1), dict(id='../x'), dict(draft={})):
            self.request('/api/drafts/save', payload | bad, 400)
        self.assertFalse(target.exists())
        self.assertTrue(self.request('/api/drafts/save', payload)['saved'])
        saved = json.loads(target.read_text())
        self.assertEqual(saved['draft'], preview['draft'])
        self.assertEqual(saved['status'], 'PENDING_REVIEW')
        self.request('/api/drafts/save', payload, 400)
        self.assertEqual(self.request('/api/today')['state']['passed'], 0)
        self.assertEqual(self.files(), before)

    def test_invalid_generation(self):
        self.server.generator.provider = lambda *_: {'unexpected': True}
        self.request('/api/generate', {'topic':'Test'}, 400)
        self.assertFalse(self.server.generator.pending)

    def workspace(self):
        self.transition('IN_PROGRESS')
        state = self.request('/api/state')
        key = dict(task_id=state['task_id'], head=state['head'])
        return key, self.request('/api/workspace', key)

    def test_draft_preserves_only_prepared_files(self):
        key, work = self.workspace()
        task = key['task_id']
        directory = Path(work['directory'])
        ticket = self.root/f'curriculum/v2/tickets/{task}.json'
        original = ticket.read_bytes()
        before = self.files()
        payload = dict(key, name='notes.md', version=work['files']['notes.md']['version'], text='Keep my edit')
        ticket.write_text(json.dumps(dict(id=task, planning_status='DRAFT')))
        state = self.request('/api/today')['state']
        self.assertTrue(state['draft_workspace'])
        self.assertEqual(state['actions'], [])
        saved = self.request('/api/workspace/save', payload)
        self.request('/api/workspace/save', dict(payload, text='Stale'), 400)
        self.request('/api/workspace/save', dict(payload, head='0'*64), 400)
        self.request('/api/collect', dict(key, note='Blocked'), 400)

        # A fresh service must recover scope without trusting draft additions.
        ticket.write_text(json.dumps(dict(id=task, planning_status='DRAFT', deliverables=['private.txt'])))
        private = directory/'private.txt'
        private.write_text('private')
        (directory/'result.json').unlink()
        with create_server(data_dir=self.root, bind_and_activate=False) as fresh:
            loaded = fresh.workspace.prepare(**key)
        self.assertEqual(set(loaded['files']), set(work['files']) - {'result.json'})
        self.assertEqual(loaded['files']['notes.md'], saved)
        self.assertFalse((directory/'result.json').exists())
        for name in ('private.txt', '../outside', 'result.json'):
            self.request('/api/workspace/save', dict(payload, name=name, version=sha256(b'private').hexdigest()), 400)
        self.assertEqual(private.read_text(), 'private')
        (directory/'notes.md').write_text('IDE edit')
        self.request('/api/workspace/save', dict(payload, version=saved['version']), 400)
        self.assertEqual(self.request('/api/workspace', key)['files']['notes.md']['text'], 'IDE edit')
        ticket.write_bytes(original)
        self.assertFalse(self.request('/api/state')['draft_workspace'])
        self.assertEqual(self.request('/api/workspace', key)['files']['notes.md']['text'], 'IDE edit')
        self.assertEqual(self.files(), before)

    def test_draft_requires_matching_preparation(self):
        key, work = self.workspace()
        task = key['task_id']
        ticket = self.root/f'curriculum/v2/tickets/{task}.json'
        ticket.write_text(json.dumps(dict(id=task, planning_status='DRAFT', deliverables=['notes.md'])))
        scope = Path(work['directory']).parent/'.scopes'/(task+'.json')
        original = json.loads(scope.read_text())
        for change in (dict(head='0'*64), dict(task_id='ENG-W01-D02'), dict(files=['../outside']), None):
            if change is None:
                scope.unlink()
            else:
                scope.write_text(json.dumps(original | change))
            self.request('/api/workspace', key, 400)
            self.request('/api/workspace/save', dict(key, name='notes.md', text='Denied',
                         version=work['files']['notes.md']['version']), 400)
        self.assertEqual((Path(work['directory'])/'notes.md').read_text(), '')

    def test_workspace_scope_and_conflicts(self):
        key, work = self.workspace()
        directory = Path(work['directory'])
        self.assertEqual(directory, self.root.parent/'workspace'/key['task_id'])
        name, item = next(iter(work['files'].items()))
        payload = dict(key, name=name, text='Reading notes', version=item['version'])
        self.request('/api/workspace/save', dict(payload, name='../outside'), 400)
        self.request('/api/workspace/save', payload)
        self.request('/api/workspace/save', dict(payload, text='Stale content'), 400)
        self.assertEqual(self.request('/api/workspace', key)['files'][name]['text'], 'Reading notes')
        self.request('/api/collect', dict(key, note='Missing work'), 400)
        (directory/name).unlink()
        (directory/name).symlink_to(self.server.state.log_path)
        self.request('/api/workspace', key, 400)
        self.request('/api/workspace/save', payload, 400)

    def collected(self):
        key, work = self.workspace()
        directory = Path(work['directory'])
        for name in work['files']:
            (directory/name).write_text('{"test":true}' if name.endswith('.json') else 'Test evidence ✓')
        (directory/'private.txt').write_text('Exclude this file')
        self.request('/api/collect', dict(key, note='Study summary'))
        self.request('/api/collect', dict(key, note='Duplicate'), 400)
        state = self.request('/api/state')
        self.assertEqual(state['status'], 'READY_FOR_REVIEW')
        for name in work['files']:
            (directory/name).write_text('Edited after submission')
        return dict(task_id=key['task_id'], head=state['head'])

    def test_ai_review_and_authorization(self):
        key = self.collected()
        before = self.files()
        def reviewer(instruction, payload):
            self.assertNotIn('private.txt', payload['files'])
            self.assertIn('Test evidence ✓', payload['files'].values())
            self.assertNotIn('Edited after submission', payload['files'].values())
            return json.dumps(dict(manifest_sha256=payload['manifest_sha256'], verdict='pass',
                                   acceptance_checks_passed=True, high_risk_defects=[], feedback='Meets the requirements'))
        self.server.workspace.reviewer = reviewer
        result = self.request('/api/review', dict(key, mode='ai'))
        self.assertEqual(self.files(), before)
        self.assertEqual(self.request('/api/review/info', key)['review'], result['review'])
        self.request('/api/review', dict(key, mode='ai'), 400)
        self.transition('PASSED', 400, path=result['path'])
        self.transition('PASSED', path=result['path'], learner_authorized=True)
        self.assertEqual(self.request('/api/state')['passed'], 1)

    def test_review_import_and_rework(self):
        key = self.collected()
        self.server.workspace.reviewer = lambda *_: 'invalid'
        self.request('/api/review', dict(key, mode='ai'), 400)
        prompt = self.request('/api/review', dict(key, mode='export'))['prompt']
        checksum = json.loads(prompt.splitlines()[-1])['manifest_sha256']
        result = dict(manifest_sha256=checksum, verdict='rework', high_risk_defects=['Missing verification'],
                      acceptance_checks_passed=False, feedback='Please add verification')
        for edit in (dict(verdict='pass'), dict(manifest_sha256='0'*64), dict(feedback='')):
            self.request('/api/review', dict(key, mode='import', result=result | edit), 400)
        review = self.request('/api/review', dict(key, mode='import', result=json.dumps(result)))
        self.transition('REWORK_REQUIRED', path=review['path'])
        self.transition('IN_PROGRESS')
        self.assertEqual(self.request('/api/state')['rework_feedback'], result['feedback'])
        self.assertEqual(self.request('/api/state')['passed'], 0)

    def test_day_two_templates_and_external_edits(self):
        # Construct the Day 2 state independently of the learner's actual progress.
        self.pass_first_task()
        key, work = self.workspace()
        self.assertEqual(key['task_id'], 'ENG-W01-D02')
        self.assertEqual(len(work['files']), 8)
        base = Path(work['directory'])
        name = 'labs/w01/day02/requirements.md'
        self.assertFalse(work['files'][name]['ready'])
        source = (self.root/name).read_text()
        self.assertEqual((base/name).read_text(), source)
        (base/name).write_text('Learning outcome')
        self.assertTrue(self.request('/api/workspace', key)['files'][name]['ready'])
        self.assertEqual((self.root/name).read_text(), source)
