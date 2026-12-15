import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from engine.content_generator import ContentGenerator, chat_provider, review_provider
from engine.curriculum_loader import CurriculumLoader
from engine.state_engine import StateEngine
from engine.state_engine.workspace import Workspace
from engine.schema_validator import decode
from .api import today, submit, generate

STATIC = Path(__file__).parent/'static'
FILES = {'/': 'index.html', '/index.html': 'index.html', '/css/style.css': 'css/style.css',
         **{f'/js/{k}.js': f'js/{k}.js' for k in ('app','api','today','submit','generate')}}
GET = {'/api/today': today.today, '/api/state': submit.state, '/api/materials': today.materials}
POST = {'/api/workspace': submit.prepare, '/api/workspace/save': submit.save,
        '/api/collect': submit.collect, '/api/review/info': submit.review_info,
        '/api/review': submit.review, '/api/submit': submit.submit, '/api/generate': generate.generate, '/api/drafts/save': generate.save}


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code='-', size='-'):
        # Keep query strings and learning content out of local logs.
        self.log_message('%s %s', self.command, code)

    def send(self, status, obj, mime='application/json'):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def handle_request(self):
        host = f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host') != host or self.headers.get('Origin', 'http://'+host) != 'http://'+host:
            return self.send(403, {'error':'仅允许本机同源请求'})
        try:
            url = urlsplit(self.path)
            if self.command == 'GET':
                if url.path in FILES:
                    file = STATIC/FILES[url.path]
                    mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css'}[file.suffix]
                    return self.send(200, file.read_bytes(), mime)
                fn = GET.get(url.path)
                params = parse_qs(url.query, keep_blank_values=True, max_num_fields=8)
                if any(len(values) != 1 for values in params.values()):
                    return self.send(400, {'error':'查询字段重复'})
                args = {k:v[0] for k,v in params.items()}
            else:
                fn = POST.get(url.path)
                if not fn:
                    return self.send(404, {'error':'未找到资源'})
                size = int(self.headers.get('Content-Length', 0))
                limit = 1600000 if url.path == '/api/workspace/save' else 65536
                if self.headers.get_content_type() != 'application/json' or not 0 < size <= limit:
                    return self.send(400, {'error':'请使用符合大小限制的 JSON'})
                args = decode(self.rfile.read(size), 'request')
                if not isinstance(args, dict):
                    return self.send(400, {'error':'需要 JSON 对象'})
            if not fn:
                return self.send(404, {'error':'未找到资源'})
            self.send(200, fn(self.server, **args))
        except (UnicodeError, RecursionError):
            self.send(400, {'error':'无效的文本或嵌套层级'})
        except (ValueError, RuntimeError) as exc:
            self.send(400, {'error':str(exc)})
        except (TypeError, KeyError):
            self.send(400, {'error':'请检查请求字段'})
        except OSError:
            self.send(500, {'error':'读写失败，请刷新并核对记录'})

    do_GET = do_POST = handle_request


def create_server(port=8765, *, data_dir=None, provider=chat_provider, reviewer=review_provider, bind_and_activate=True):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler, bind_and_activate=bind_and_activate)
    if not bind_and_activate:
        server.server_port = port
    server.state = StateEngine(data_dir)
    server.loader = CurriculumLoader(data_dir)
    server.generator = ContentGenerator(provider, data_dir)
    server.workspace = Workspace(server.state, server.loader, reviewer)
    return server
