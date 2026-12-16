"""Launch Learning Studio against a fresh fictional course, without external AI."""
from contextlib import contextmanager
from pathlib import Path
from secrets import token_hex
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
            server.test_id = token_hex(6)
            yield server


def main():
    with session() as server:
        print(f'TEST {server.test_id}  http://127.0.0.1:{server.server_port}/#today', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
