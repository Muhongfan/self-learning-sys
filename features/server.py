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
GET = {'/api/today': today.today, '/api/readiness': today.readiness,
       '/api/state': submit.state, '/api/materials': today.materials}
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
            return self.send(403, {'error':'Only local same-origin requests are allowed'})
        try:
            url = urlsplit(self.path)
            if url.path.startswith('/api/') and self.headers.get('X-Test-Session') != self.server.test_id:
                return self.send(409, {'error': 'Session changed. Reload the page.'})
            if self.command == 'GET':
                if url.path in FILES:
                    file = STATIC/FILES[url.path]
                    mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css'}[file.suffix]
                    raw = file.read_bytes()
                    if file.name == 'index.html' and self.server.test_id:
                        session = self.server.test_id.encode('ascii')
                        raw = raw.replace(b'<title>', b'<title>TEST '+session[:12]+b' | ')
                        raw = raw.replace(b'<body>', b'<body><aside id="testSession" data-session="'+session+
                                          b'">TEST '+session[:12]+b' &middot; Fictional data. Changes are temporary.</aside>')
                    return self.send(200, raw, mime)
                fn = GET.get(url.path)
                params = parse_qs(url.query, keep_blank_values=True, max_num_fields=8)
                if any(len(values) != 1 for values in params.values()):
                    return self.send(400, {'error':'Duplicate query parameter'})
                args = {k:v[0] for k,v in params.items()}
            else:
                fn = POST.get(url.path)
                if not fn:
                    return self.send(404, {'error':'Resource not found'})
                size = int(self.headers.get('Content-Length', 0))
                limit = 1600000 if url.path == '/api/workspace/save' else 65536
                if self.headers.get_content_type() != 'application/json' or not 0 < size <= limit:
                    return self.send(400, {'error':'Send JSON within the size limit'})
                args = decode(self.rfile.read(size), 'request')
                if not isinstance(args, dict):
                    return self.send(400, {'error':'Expected a JSON object'})
            if not fn:
                return self.send(404, {'error':'Resource not found'})
            self.send(200, fn(self.server, **args))
        except (UnicodeError, RecursionError):
            self.send(400, {'error':'Invalid text or nesting depth'})
        except (ValueError, RuntimeError) as exc:
            self.send(400, {'error':str(exc)})
        except (TypeError, KeyError):
            self.send(400, {'error':'Check the request fields'})
        except OSError:
            self.send(500, {'error':'Could not read or write data. Refresh and check your records'})

    do_GET = do_POST = handle_request


def create_server(port=8765, *, data_dir=None, provider=chat_provider, reviewer=review_provider, bind_and_activate=True, test_id=None):
    state = StateEngine(data_dir, test_id=test_id)
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler, bind_and_activate=bind_and_activate)
    if not bind_and_activate:
        server.server_port = port
    server.test_id = test_id
    server.state = state
    server.loader = CurriculumLoader(data_dir)
    server.generator = ContentGenerator(provider, data_dir)
    server.workspace = Workspace(server.state, server.loader, reviewer)
    return server
