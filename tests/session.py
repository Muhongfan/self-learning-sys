"""Launch Learning Studio against a fresh fictional course, without external AI."""
import argparse
from contextlib import contextmanager
from pathlib import Path
from secrets import token_hex
import signal
from time import monotonic
from tempfile import TemporaryDirectory

from features.server import create_server
from tests.sample_data import build


def offline(*args):
    raise ValueError('External AI is off in test sessions. Use manual review.')


@contextmanager
def session():
    with TemporaryDirectory(prefix='learning-test-') as folder:
        root = Path(folder)/'data'
        build(root)
        with create_server(0, data_dir=root, provider=offline, reviewer=offline) as server:
            if server.server_port == 8765:
                raise RuntimeError('Reserved learning port selected. Relaunch the test.')
            server.test_id = token_hex(6)
            yield server


def serve(seconds):
    with session() as server:
        deadline = monotonic() + seconds
        print(f'TEST {server.test_id}  http://127.0.0.1:{server.server_port}/#today', flush=True)
        print(f'Temporary data expires in {seconds} seconds. Press Ctrl+C to stop early.', flush=True)
        while (remaining := deadline - monotonic()) > 0:
            server.timeout = min(remaining, 0.5)
            server.handle_request()


def interrupt(signum, frame):
    raise KeyboardInterrupt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, default=1800, help='Session lifetime (default 1800)')
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error('Session lifetime must be positive')
    signal.signal(signal.SIGTERM, interrupt)
    try:
        serve(args.seconds)
    except KeyboardInterrupt:
        pass
