from datetime import datetime, timezone
import json

from fastapi.testclient import TestClient
import pytest

from gateway.app import Settings, create_app
from gateway.auth import password_hash
from gateway.security import digest


@pytest.fixture
def article():
    # Synthetic text, never represented as official law in evaluation or documentation.
    text = '合成測試條文：侵害他人權益時應依法處理。'
    return {'lawName': '民法', 'articleNumber': '184', 'text': text,
            'sourceUrl': 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=B0000001',
            'effectiveDate': '2020-01-01', 'retrievedAt': datetime.now(timezone.utc).isoformat(),
            'version': 'synthetic-test-only', 'contentHash': digest(text)}


class FakePipeline:
    def __init__(self, article):
        self.article, self.calls = article, []
        self.empty = False
        self.malicious = None

    async def retrieve(self, query):
        self.calls.append(('retrieve', query))
        return [] if self.empty else [self.article.copy()]

    async def generate(self, question, document, evidence, history):
        self.calls.append(('generate', question, document, evidence, history))
        if self.malicious:
            return self.malicious
        if not evidence:
            return json.dumps({'answer': '您好，請描述法律問題。', 'citations': []})
        a = evidence[0]
        return json.dumps({'answer': '依民法第184條，須進一步確認個案事實。',
                           'citations': [{k: a[k] for k in ('lawName', 'articleNumber')} | {'quote': a['text']}]})


@pytest.fixture
def env(tmp_path, article):
    accounts = {name: {'passwordHash': password_hash('synthetic-password-123'), 'role': role}
                for name, role in [('alice', 'user'), ('bob', 'user'), ('admin', 'admin')]}
    cfg = Settings(db=str(tmp_path / 'test.db'), accounts=accounts, origin='http://testserver',
                   webhook_key='x' * 48, read_key='y' * 48, rate=1000)
    pipe = FakePipeline(article)
    app = create_app(cfg, pipe)
    with TestClient(app, headers={'X-Requested-With': 'legal-ui'}) as client:
        yield client, pipe, app.state.store


def login(client, username='alice'):
    return client.post('/api/login', json={'username': username, 'password': 'synthetic-password-123'})


@pytest.fixture
def user(env):
    client, pipe, store = env
    assert login(client).status_code == 200
    chat = client.post('/api/sessions').json()['sessionId']
    return client, pipe, store, chat
