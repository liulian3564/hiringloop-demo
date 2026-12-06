"""WSGI entry point for the public, single-job demo."""
import json
import os
from urllib.parse import urlsplit
from app import action, ROOT
from data import JOBS, CANDIDATES, FACTS, OFFLINE_RECIPE

ACTIONS = {'rsi_probe', 'search', 'revise', 'calibrate', 'confirm', 'learn', 'status',
           'recipe', 'clarify', 'recall', 'memory_job'}

def application(environ, start_response):
    def respond(status, value, content_type='application/json; charset=utf-8', extra=()):
        body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, default=str).encode()
        start_response(status, [('Content-Type', content_type), ('Content-Length', str(len(body))),
                                ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                                ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'no-referrer'), *extra])
        return [body]

    path, method = environ.get('PATH_INFO', '/'), environ.get('REQUEST_METHOD', 'GET')
    if path == '/healthz' and method == 'GET':
        return respond('200 OK', {'ok': True})
    if method == 'GET' and path == '/':
        return respond('200 OK', (ROOT/'index.html').read_bytes(), 'text/html; charset=utf-8')
    if method == 'GET' and path == '/api/config':
        return respond('200 OK', {'jobs': {'ai': JOBS['ai']},
            'candidates': [c for c in CANDIDATES if c['id'].startswith('A')],
            'facts': [f for f in FACTS if f['id'].startswith('E')],
            'offline_recipe': OFFLINE_RECIPE,
            'cosens_configured': bool(os.getenv('COSENS_API_KEY')),
            'llm_configured': bool((os.getenv('LLM_API_KEY') or os.getenv('OPENAI_API_KEY')) and os.getenv('LLM_MODEL'))})
    if method != 'POST' or not path.startswith('/api/') or path[5:] not in ACTIONS:
        return respond('404 Not Found', {'error': '未找到接口'})
    # Browser calls are same-origin JSON; reject cross-site form submissions.
    origin = environ.get('HTTP_ORIGIN')
    if origin and urlsplit(origin).netloc != environ.get('HTTP_HOST'):
        return respond('403 Forbidden', {'error': '请求来源不匹配'})
    if environ.get('CONTENT_TYPE', '').split(';')[0].strip() != 'application/json':
        return respond('415 Unsupported Media Type', {'error': '需要 JSON 请求'})
    try:
        size = int(environ.get('CONTENT_LENGTH') or '0')
        if not 0 < size <= 2_000_000:
            return respond('413 Content Too Large', {'error': '请求大小不合法'})
        payload = json.loads(environ['wsgi.input'].read(size))
        if not isinstance(payload, dict) or payload.get('job', 'ai') != 'ai':
            raise ValueError('该演示仅支持产品经理岗位')
        if payload.get('mode') not in {'live', 'offline'}:
            raise ValueError('请选择真实 SDK 或离线演示模式')
        if path == '/api/rsi_probe':
            from cosens_live import probe_regions
            return respond('200 OK', probe_regions())
        return respond('200 OK', action(path[5:], payload))
    except Exception as exc:
        message = str(exc)
        # Preserve safe upstream diagnostics instead of losing them as 'Not Found'.
        module = type(exc).__module__
        provider = 'CoSens Memory' if module.startswith('cosens.memory') else ('CoSens RSI' if module.startswith('cosens.') else ('LLM' if module.startswith('openai') else None))
        if provider:
            details = [provider]
            for attr, label in (('status', 'HTTP'), ('status_code', 'HTTP'), ('code', 'code'), ('request_id', 'request_id')):
                value = getattr(exc, attr, None)
                if isinstance(value, (str, int)) and value != '':
                    details.append(f'{label}={str(value)[:200]}')
            message = '[' + '; '.join(details) + '] ' + message
        for key in ('COSENS_API_KEY', 'LLM_API_KEY', 'OPENAI_API_KEY'):
            secret = os.getenv(key)
            if secret: message = message.replace(secret, '[REDACTED]')
        return respond('400 Bad Request', {'error': message})
