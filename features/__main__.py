import errno
import subprocess
import sys
import webbrowser

from .server import create_server


def open_today(port):
    url = f'http://127.0.0.1:{port}/#today'
    print(f'今日学习  {url}\n请保持此窗口打开，按 Ctrl+C 停止服务。', flush=True)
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
    print('浏览器未自动打开，请复制上面的地址访问。', flush=True)


def main():
    try:
        server = create_server()
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        print('8765 端口已占用，正在选择空闲端口。')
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
        sys.exit(f'本地服务启动失败，请检查本机监听权限。{exc}')
