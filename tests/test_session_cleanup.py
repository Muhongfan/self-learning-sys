"""Check process exits, listener ownership and disposable directory cleanup."""
import signal
import socket
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from tests.session import serve
from tests.test_sessions import request, running, snapshot


class CleanupTests(unittest.TestCase):
    def assert_released(self, port):
        self.assertNotEqual(port, 8765)
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(('127.0.0.1', port))
            probe.listen()

    def test_success_error_and_interrupt(self):
        with running() as other:
            before = snapshot(other.state.root.parent)
            for error in (None, RuntimeError, KeyboardInterrupt):
                with self.subTest(error=error):
                    def exercise():
                        with running() as server:
                            self.port = server.server_port
                            self.folder = server.state.root.parent
                            request(server, '/api/state')
                            if error:
                                raise error()

                    if error:
                        with self.assertRaises(error):
                            exercise()
                    else:
                        exercise()
                    self.assert_released(self.port)
                    self.assertFalse(self.folder.exists())
                    request(other, '/api/state')
                    self.assertEqual(snapshot(other.state.root.parent), before)

    def test_launcher_expiry_and_signals(self):
        for stop in (None, signal.SIGINT, signal.SIGTERM):
            with self.subTest(stop=stop), subprocess.Popen(
                    [sys.executable, '-B', '-m', 'tests.session', '--seconds', '30' if stop else '1'],
                    stdout=subprocess.PIPE, text=True) as process:
                try:
                    url = process.stdout.readline().split()[-1]
                    port = urlsplit(url).port
                    if stop:
                        process.send_signal(stop)
                    self.assertEqual(process.wait(timeout=6), 0)
                    self.assert_released(port)
                finally:
                    if process.poll() is None:
                        process.terminate()

    def test_reserved_port_refused(self):
        with patch('tests.session.create_server') as create:
            create.return_value.__enter__.return_value.server_port = 8765
            with self.assertRaisesRegex(RuntimeError, 'Reserved'):
                serve(1)
            create.return_value.__exit__.assert_called_once()
