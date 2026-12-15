import errno
import subprocess
import sys
import webbrowser

from .server import create_server


def open_today(port):
    url = f'http://127.0.0.1:{port}/#today'
    print(f'Today  {url}\nKeep this window open. Press Ctrl+C to stop the service.', flush=True)
    if sys.platform == 'darwin':
        try:
            if subprocess.run(['/usr/bin/open', url], timeout=8).returncode == 0:
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        if webbrowser.open(url):
            return
    except (OSError, webbrowser.Error):
        pass
    print('If the browser did not open, copy the URL above into your browser.', flush=True)


def main():
    try:
        server = create_server()
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        print('Port 8765 is in use. Selecting an available port.')
        server = create_server(0)
    with server:
        open_today(server.server_port)
        server.serve_forever()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        sys.exit(f'Could not start the local service. Check permissions to listen on local ports. {exc}')
