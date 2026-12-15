import errno
import runpy
import unittest
from unittest.mock import patch, MagicMock


class StartTests(unittest.TestCase):
    def launch(self, occupied):
        server = MagicMock()
        server.__enter__.return_value = server
        server.server_port = 9234 if occupied else 8765
        attempts = [server]
        if occupied:
            attempts.insert(0, OSError(errno.EADDRINUSE, 'busy'))
        with patch('features.server.create_server', side_effect=attempts) as create, \
             patch('subprocess.run') as launch, patch('webbrowser.open') as browser, \
             patch('sys.platform', 'darwin'):
            launch.return_value.returncode = 0
            runpy.run_module('features.__main__', run_name='__main__')
            url = f'http://127.0.0.1:{server.server_port}/#today'
            self.assertIn(url, launch.call_args.args[0])
            server.serve_forever.assert_called_once()
            if occupied:
                create.assert_called_with(0)

    def test_today(self):
        self.launch(False)

    def test_port_in_use(self):
        self.launch(True)
