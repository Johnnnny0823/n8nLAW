import asyncio
from collections import deque
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import secrets
import time
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.datastructures import UploadFile

from .auth import password_hash, verify
from .files import MAX_FILE, extract_isolated as extract, ParserUnavailable
from .rag import ContextTooLarge, INSUFFICIENT, Pipeline, is_legal, verify_generation
from .security import detect, digest, redact
from .store import Store


@dataclass
class Settings:
    db: str = field(default_factory=lambda: os.getenv('DATABASE_PATH', 'runtime/legal.db'))
    accounts: dict = field(default_factory=lambda: json.loads(os.getenv('ACCOUNTS_JSON', '{}')))
    origin: str = field(default_factory=lambda: os.getenv('PUBLIC_ORIGIN', 'http://localhost:8088'))
    secure_cookie: bool = field(default_factory=lambda: os.getenv('COOKIE_SECURE', 'false') == 'true')
    local_demo: bool = field(default_factory=lambda: os.getenv('LOCAL_DEMO', 'false') == 'true')
    webhook_key: str = field(default_factory=lambda: os.getenv('N8N_GATEWAY_KEY', ''))
    read_key: str = field(default_factory=lambda: os.getenv('QDRANT_READ_KEY', ''))
    rate: int = 60
    ttl: int = 86400


class Limits:
    def __init__(self):
        self.buckets = {}

    def check(self, key, limit):
        now = time.monotonic()
        # Bounded state; never log client addresses.
        self.buckets = {k: v for k, v in self.buckets.items() if v and v[-1] > now - 60}
        if key not in self.buckets and len(self.buckets) >= 4096:
            return False
        q = self.buckets.setdefault(key, deque())
        while q and q[0] <= now - 60:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


class Guard:
    def __init__(self, app, settings, store):
        self.app, self.cfg, self.store = app, settings, store
        self.limits, self.slots = Limits(), asyncio.Semaphore(4)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        request_id = secrets.token_hex(16)
        scope.setdefault('state', {})['request_id'] = request_id
        headers = dict(scope['headers'])
        started = False

        async def safe_send(message):
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
                message['headers'] += [(b'x-content-type-options', b'nosniff'),
                    (b'cache-control', b'no-store'), (b'referrer-policy', b'no-referrer'),
                    (b'x-request-id', request_id.encode()),
                    (b'content-security-policy', b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")]
            await send(message)

        async def reject(status, rule):
            self.store.event(rule, request_id, 'medium', 'block', rule)
            await JSONResponse({'detail': rule, 'requestId': request_id}, status_code=status)(scope, receive, safe_send)

        client = scope.get('client') or ('unknown', 0)
        if not self.limits.check(('ip', client[0]), self.cfg.rate):
            return await reject(429, 'rate_limit')
        if scope['path'] in ('/api/login', '/api/demo-login') and not self.limits.check(('login', client[0]), 10):
            return await reject(429, 'rate_limit')
        # Same-origin only. Cookie-authenticated mutations also require a non-simple custom header.
        if headers.get(b'origin', self.cfg.origin.encode()).decode() != self.cfg.origin:
            return await reject(403, 'origin_rejected')
        if scope['method'] not in ('GET', 'HEAD') and headers.get(b'x-requested-with') != b'legal-ui':
            return await reject(403, 'csrf_rejected')
        if self.slots.locked():
            return await reject(503, 'capacity_limit')
        async with self.slots:
            try:
                body = bytearray()
                async with asyncio.timeout(10):
                    while True:
                        chunk = await receive()
                        if chunk['type'] == 'http.disconnect':
                            return
                        body.extend(chunk.get('body', b''))
                        if len(body) > MAX_FILE + 65536:
                            return await reject(413, 'request_size')
                        if not chunk.get('more_body'):
                            break
                delivered = False
                async def replay():
                    nonlocal delivered
                    if not delivered:
                        delivered = True
                        return {'type': 'http.request', 'body': bytes(body), 'more_body': False}
                    return await receive()
                async with asyncio.timeout(110):
                    await self.app(scope, replay, safe_send)
            except TimeoutError:
                if not started:
                    await reject(504, 'request_timeout')
            except Exception:
                if not started:
                    await reject(503, 'service_unavailable')


class Login(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Chat(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    message: str = Field(max_length=8000)
    sessionId: str = Field(pattern=r'^[a-f0-9]{48}$')


def create_app(cfg=None, pipeline=None):
    cfg = cfg or Settings()
    demo_origin = urlsplit(cfg.origin)
    if cfg.local_demo and (demo_origin.scheme != 'http' or demo_origin.hostname not in ('localhost', '127.0.0.1', '::1')
            or demo_origin.username or demo_origin.password or demo_origin.path or demo_origin.query or demo_origin.fragment):
        raise RuntimeError('Local demo requires an exact HTTP loopback origin and loopback-only published port')
    if not cfg.accounts or len(cfg.webhook_key) < 32 or len(cfg.read_key) < 32:
        raise RuntimeError('Configure individual accounts and server-only keys before starting')
    import re
    for account in cfg.accounts.values():
        if account.get('role') not in ('user', 'admin') or not re.fullmatch(r'[a-f0-9]{32}:[a-f0-9]{128}', account.get('passwordHash', '')):
            raise RuntimeError('Invalid account configuration')
    store = Store(cfg.db, cfg.ttl)
    client = httpx.AsyncClient(timeout=httpx.Timeout(95, connect=5), follow_redirects=False, trust_env=False)
    pipe = pipeline or Pipeline(client, os.getenv('OLLAMA_URL', 'http://ollama:11434'),
        os.getenv('QDRANT_URL', 'http://qdrant:6333'),
        os.getenv('N8N_URL', 'http://n8n:5678/webhook/secure-legal-chat'), cfg.read_key, cfg.webhook_key)

    @asynccontextmanager
    async def lifespan(app):
        async def cleanup():
            while True:
                store.purge()
                await asyncio.sleep(60)
        task = asyncio.create_task(cleanup())
        yield
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await client.aclose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store, app.state.pipeline = store, pipe
    app.add_middleware(Guard, settings=cfg, store=store)
    user_limits = Limits()
    file_slot = asyncio.Semaphore(1)
    model_slot = asyncio.Semaphore(1)
    dummy = password_hash(secrets.token_urlsafe(32))

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({'detail': 'invalid_request'}, status_code=422)

    def owner_role(owner):
        if cfg.local_demo and re.fullmatch(r'local-demo:[a-f0-9]{32}', owner):
            return 'user'
        return cfg.accounts.get(owner, {}).get('role')

    def issue_login(owner, response):
        token = secrets.token_urlsafe(32)
        with store.db() as db:
            db.execute('INSERT INTO logins VALUES (?,?,?)', (digest(token), owner, time.time() + cfg.ttl))
        response.set_cookie('legal_session', token, httponly=True, secure=cfg.secure_cookie,
                            samesite='strict', max_age=cfg.ttl, path='/')
        return {'role': owner_role(owner)}

    def identity(request):
        store.purge()
        token = request.cookies.get('legal_session', '')
        with store.db() as db:
            row = db.execute('SELECT owner FROM logins WHERE token=? AND expires>?', (digest(token), time.time())).fetchone()
        if not row or not owner_role(row['owner']):
            raise HTTPException(401, 'authentication_required')
        owner = row['owner']
        if not user_limits.check(owner, 30):
            store.event('rate_limit', request.state.request_id, 'medium', 'block', 'account_rate')
            raise HTTPException(429, 'rate_limit')
        return owner

    @app.get('/healthz')
    async def health():
        return {'status': 'ok'}

    @app.get('/api/config')
    async def public_config():
        return {'localDemo': cfg.local_demo}

    @app.post('/api/demo-login')
    async def demo_login(request: Request, response: Response):
        if not cfg.local_demo:
            raise HTTPException(404, 'not_found')
        # Docker port binding is a second required boundary; never use this mode behind a public proxy.
        if request.headers.get('origin') != cfg.origin or request.headers.get('host') != demo_origin.netloc:
            raise HTTPException(403, 'origin_rejected')
        with store.db() as db:
            db.execute('DELETE FROM logins WHERE token=?', (digest(request.cookies.get('legal_session', '')),))
        store.event('demo_login', request.state.request_id, 'low', 'allow', 'local_demo')
        # Each browser gets its own owner; no shared account, existing chat access or admin role.
        return issue_login('local-demo:' + secrets.token_hex(16), response)

    @app.post('/api/login')
    async def login(payload: Login, request: Request, response: Response):
        account = cfg.accounts.get(payload.username, {})
        if not verify(payload.password, account.get('passwordHash', dummy)):
            store.event('login_failure', request.state.request_id, 'medium', 'block', 'credentials')
            raise HTTPException(401, 'invalid_credentials')
        return issue_login(payload.username, response)

    @app.post('/api/logout')
    async def logout(request: Request, response: Response):
        with store.db() as db:
            db.execute('DELETE FROM logins WHERE token=?', (digest(request.cookies.get('legal_session', '')),))
        response.delete_cookie('legal_session', path='/')
        return {'status': 'logged_out'}

    @app.get('/api/me')
    async def me(request: Request):
        owner = identity(request)
        return {'role': owner_role(owner)}

    @app.post('/api/sessions')
    async def new_session(request: Request):
        owner = identity(request)
        with store.db() as db:
            n = db.execute('SELECT count(*) FROM chats WHERE owner=?', (owner,)).fetchone()[0]
        if n >= 30:
            raise HTTPException(429, 'session_limit')
        return {'sessionId': store.create_chat(owner)}

    @app.get('/api/sessions')
    async def sessions(request: Request):
        owner = identity(request)
        with store.db() as db:
            return {'sessions': [dict(x) for x in db.execute('SELECT id,expires FROM chats WHERE owner=? ORDER BY expires DESC', (owner,))]}

    @app.get('/api/sessions/{chat}')
    async def history(chat: str, request: Request):
        if not store.owns(chat, identity(request)):
            raise HTTPException(404, 'session_not_found')
        return {'messages': store.history(chat)}

    @app.delete('/api/sessions/{chat}')
    async def delete(chat: str, request: Request):
        if not store.delete(chat, identity(request)):
            raise HTTPException(404, 'session_not_found')
        return {'deleted': True}

    @app.delete('/api/sessions')
    async def delete_all(request: Request):
        owner = identity(request)
        with store.db() as db:
            db.execute('DELETE FROM messages WHERE chat IN (SELECT id FROM chats WHERE owner=?)', (owner,))
            db.execute('DELETE FROM chats WHERE owner=?', (owner,))
        return {'deleted': True}

    @app.get('/api/admin/security')
    async def dashboard(request: Request):
        if owner_role(identity(request)) != 'admin':
            store.event('access_denied', request.state.request_id, 'medium', 'block', 'admin_role')
            raise HTTPException(403, 'admin_required')
        return store.dashboard()

    @app.post('/api/chat')
    async def chat(request: Request):
        owner = identity(request)
        document = ''
        file_status = 'not_provided'
        try:
            if request.headers.get('content-type', '').split(';')[0] == 'application/json':
                payload = Chat.model_validate(await request.json())
            else:
                async with request.form(max_files=1, max_fields=2, max_part_size=MAX_FILE) as form:
                    if any(k not in ('message', 'sessionId', 'file') for k in form.keys()) or any(len(form.getlist(k)) > 1 for k in form):
                        raise ValueError('form_schema')
                    payload = Chat.model_validate({'message': form.get('message', ''), 'sessionId': form.get('sessionId')})
                    # Ownership checked before costly parsing.
                    if not store.owns(payload.sessionId, owner):
                        raise HTTPException(404, 'session_not_found')
                    upload = form.get('file')
                    if upload:
                        if not isinstance(upload, UploadFile):
                            raise ValueError('upload')
                        if file_slot.locked():
                            store.event('capacity_limit', request.state.request_id, 'medium', 'block', 'ocr_capacity')
                            raise HTTPException(429, 'ocr_capacity')
                        try:
                            async with file_slot:
                                document = await extract(upload.filename, upload.content_type, await upload.read(MAX_FILE + 1))
                        except ParserUnavailable:
                            raise HTTPException(503, 'parser_unavailable')
                        except (ValueError, TimeoutError):
                            store.event('file_block', request.state.request_id, 'high', 'block', 'file_validation')
                            raise HTTPException(422, 'file_rejected_or_ocr_unavailable')
                        file_status = 'validated_local_text_extracted'
        except (ValidationError, ValueError, json.JSONDecodeError):
            raise HTTPException(422, 'invalid_request')
        if not store.owns(payload.sessionId, owner):
            store.event('access_denied', request.state.request_id, 'high', 'block', 'session_owner')
            raise HTTPException(404, 'session_not_found')
        if not payload.message.strip() and not document:
            raise HTTPException(422, 'empty_request')
        for value in (payload.message, document):
            detection = detect(value)
            if detection['action'] == 'block':
                for rule in detection['detectedCategories']:
                    store.event('prompt_injection', request.state.request_id, 'high', 'block', rule)
                return {'answer': '偵測到嘗試變更系統指令的內容，已停止處理。若是研究注入攻擊的法律問題，請改以概述方式詢問。',
                        'citations': [], 'verificationStatus': 'blocked', 'warnings': [], 'security': detection}
        question, qcounts = redact(payload.message)
        document, dcounts = redact(document)
        redactions = sum(qcounts.values()) + sum(dcounts.values())
        if redactions:
            store.event('pii_redaction', request.state.request_id, 'medium', 'redact', 'input_pii')
        if model_slot.locked():
            store.event('capacity_limit', request.state.request_id, 'medium', 'block', 'model_capacity')
            raise HTTPException(503, 'model_capacity')
        async with model_slot:
            legal = is_legal(question, document)
            evidence = await pipe.retrieve(question + '\n' + document[:4000]) if legal else []
            if not legal:
                result = {'answer': '您好！請描述您的法律問題；亦可上傳去識別的 PDF、PNG 或 JPEG。系統會先檢索法條並比對引用，證據不足時會告知。',
                          'citations': [], 'verificationStatus': 'not_required', 'warnings': [], 'outputRedactions': 0}
            elif not evidence:
                result = {'answer': INSUFFICIENT, 'citations': [], 'verificationStatus': 'insufficient_evidence',
                          'warnings': ['沒有通過來源、日期與完整性檢查的檢索結果。'], 'outputRedactions': 0}
            else:
                try:
                    raw = await pipe.generate(question, document, evidence, store.history(payload.sessionId))
                except ContextTooLarge:
                    raise HTTPException(413, 'context_too_large')
                result = verify_generation(raw, evidence, legal)
        if result['verificationStatus'] == 'insufficient_evidence':
            store.event('citation_failure', request.state.request_id, 'medium', 'withhold', 'evidence_check')
        if result['outputRedactions']:
            store.event('pii_redaction', request.state.request_id, 'medium', 'redact', 'output_pii')
        result.setdefault('warnings', []).append('個資遮蔽不能保證辨識未標示姓名、地址或所有OCR變形；請先人工去識別，勿上傳真實敏感文件。')
        result['security'] = {'inputRedactions': redactions, 'outputRedactions': result.pop('outputRedactions'),
                              'fileStatus': file_status, 'retrievedCount': len(evidence),
                              'dataUpdatedAt': max((a['retrievedAt'] for a in evidence), default=None),
                              'requestId': request.state.request_id}
        store.append(payload.sessionId, question, result['answer'])
        store.event('request_complete', request.state.request_id)
        return result

    # Explicit allowlist, never a user-selected filesystem path.
    root = Path(__file__).resolve().parent.parent / 'frontweb'
    def static_endpoint(name):
        async def endpoint():
            return FileResponse(root / name)
        return endpoint
    for url, name in [('/', 'index.html'), ('/script.js', 'script.js'), ('/style.css', 'style.css')]:
        app.add_api_route(url, static_endpoint(name), methods=['GET'], include_in_schema=False)
    return app
