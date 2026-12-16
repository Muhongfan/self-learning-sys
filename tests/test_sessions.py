"""Exercise independent HTTP sessions using only synthetic data."""
from contextlib import contextmanager
from http.client import HTTPConnection
import json
from threading import Thread
import unittest

from tests.session import session


@contextmanager
def running(factory=session):
    with factory() as server:
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def request(server, path, body=None, expected=200, session_id=None):
    connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    headers = {'Content-Type': 'application/json'}
    if session_id or server.test_id:
        headers['X-Test-Session'] = session_id or server.test_id
    try:
        connection.request('GET' if body is None else 'POST', path,
                           None if body is None else json.dumps(body), headers)
        response = connection.getresponse()
        raw = response.read()
        if response.status != expected:
            raise AssertionError((response.status, raw[:200]))
        return json.loads(raw) if path.startswith('/api/') else raw.decode()
    finally:
        connection.close()


def snapshot(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob('*') if path.is_file()}


def collect(server):
    state = request(server, '/api/state')
    key = dict(task_id=state['task_id'], head=state['head'])
    work = request(server, '/api/workspace', key)
    for name, item in work['files'].items():
        request(server, '/api/workspace/save', dict(key, name=name, text='{"example":true}', version=item['version']))
    request(server, '/api/collect', dict(key, note='Practice'))
    return request(server, '/api/state')


class SessionTests(unittest.TestCase):
    def test_concurrent_sessions(self):
        with running() as a, running() as b:
            self.assertNotEqual(a.server_port, b.server_port)
            self.assertNotEqual(a.test_id, b.test_id)
            self.assertNotEqual(a.state.root.parent, b.state.root.parent)
            before = snapshot(b.state.root.parent)
            for server in (a, b):
                for url in ('/', '/index.html'):
                    page = request(server, url)
                    self.assertIn('<title>TEST '+server.test_id[:12], page)
                    self.assertIn('data-session="'+server.test_id+'"', page)
                    self.assertLess(page.index('id="testSession"'), page.index('<main>'))
            request(b, '/api/workspace', {}, 409, a.test_id)
            self.assertEqual(collect(a)['status'], 'READY_FOR_REVIEW')
            self.assertEqual(snapshot(b.state.root.parent), before)
            self.assertEqual(request(b, '/api/state')['status'], 'IN_PROGRESS')
