from dataclasses import replace

from fastapi.testclient import TestClient
import pytest

from gateway.app import Settings, create_app
from gateway.auth import password_hash


def config(tmp_path, **kwargs):
    return Settings(db=str(tmp_path/'demo.db'), origin='http://127.0.0.1:18090',
        accounts={'admin':{'role':'admin','passwordHash':password_hash('synthetic-demo-test-only')}},
        webhook_key='x'*48, read_key='y'*48, **kwargs)


@pytest.mark.parametrize('origin', ['http://example.com', 'http://0.0.0.0:8088',
    'http://localhost.evil.invalid', 'http://localhost/path', 'http://user@localhost',
    'http://localhost?demo=1', 'http://localhost#demo', 'https://localhost'])
def test_demo_refuses_non_loopback_or_ambiguous_origin(tmp_path, origin):
    with pytest.raises(RuntimeError, match='loopback'):
        create_app(replace(config(tmp_path, local_demo=True), origin=origin))


def test_demo_is_disabled_by_default_and_keeps_normal_auth(tmp_path):
    with TestClient(create_app(config(tmp_path)), base_url='http://127.0.0.1:18090',
            headers={'X-Requested-With':'legal-ui','Origin':'http://127.0.0.1:18090'}) as c:
        assert c.get('/api/config').json()=={'localDemo':False}
        assert c.post('/api/demo-login').status_code==404
        assert c.post('/api/sessions').status_code==401


def test_demo_owners_are_isolated_non_admin_and_revocable(tmp_path):
    app=create_app(config(tmp_path, local_demo=True))
    with TestClient(app, base_url='http://127.0.0.1:18090', headers={
            'X-Requested-With':'legal-ui','Origin':'http://127.0.0.1:18090'}) as c:
        response=c.post('/api/demo-login')
        assert response.json()=={'role':'user'}
        assert 'httponly' in response.headers['set-cookie'].lower()
        assert 'samesite=strict' in response.headers['set-cookie'].lower()
        old_cookie=c.cookies.get('legal_session')
        chat=c.post('/api/sessions').json()['sessionId']
        assert c.get('/api/admin/security').status_code==403
        assert c.post('/api/demo-login').status_code==200
        assert c.get('/api/sessions/'+chat).status_code==404
        assert c.get('/api/sessions').json()['sessions']==[]
        assert c.get('/api/me', headers={'Cookie':'legal_session='+old_cookie}).status_code==401
        c.post('/api/logout')
        assert c.get('/api/me').status_code==401
        assert c.get('/api/me', headers={'Cookie':'legal_session='+old_cookie}).status_code==401


@pytest.mark.parametrize('headers', [
    {'Origin':'http://evil.invalid','X-Requested-With':'legal-ui'},
    {'Origin':'http://127.0.0.1:18090'},
    {'Origin':'http://127.0.0.1:18090','X-Requested-With':'legal-ui','Host':'example.com'},
    {'X-Requested-With':'legal-ui'},
])
def test_demo_requires_same_origin_header_and_exact_host(tmp_path, headers):
    with TestClient(create_app(config(tmp_path, local_demo=True)), base_url='http://127.0.0.1:18090') as c:
        assert c.post('/api/demo-login', headers=headers).status_code==403
