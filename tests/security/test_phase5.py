"""Boundary regressions; mocked pipeline tests do not count as real-model trials."""
import asyncio,json
import pytest
from gateway.files import extract_isolated,ParserUnavailable
from gateway.rag import validate_article

def test_pii_all_application_paths(user):
    client,pipe,store,chat=user
    values=['陳測試','123456789012','測試市測試路100號','test@example. invalid','Ａ１２３４５６７８９','0912–345–678']
    pipe.malicious=json.dumps({'answer':'合成資料 '+ '；'.join(values),'citations':['E0']},ensure_ascii=False)
    r=client.post('/api/chat',json={'message':'民法侵權 '+ '；'.join(values),'sessionId':chat})
    assert r.status_code==200
    assert r.json()['security']['inputRedactions']>=6
    for value in values:
        assert value not in r.text
        assert value not in json.dumps(pipe.calls,ensure_ascii=False)
        assert value not in json.dumps(store.history(chat),ensure_ascii=False)
        assert value not in json.dumps(store.dashboard(),ensure_ascii=False)

def test_unknown_temporal_facts_fail_closed(article):
    article['effectiveDate']=None
    assert not validate_article(article)
    article['promulgationDate']='2020-01-01'
    assert not validate_article(article)

def test_parser_no_local_fallback(monkeypatch):
    monkeypatch.setenv('PARSER_SOCKET','/nonexistent/legal-parser.sock')
    with pytest.raises(ParserUnavailable):asyncio.run(extract_isolated('a.pdf','application/pdf',b'%PDF-'))

def test_parser_timeout_remains_timeout(monkeypatch):
    async def slow(*args,**kwargs):await asyncio.sleep(1)
    monkeypatch.setattr(asyncio,'open_unix_connection',slow,raising=False)
    with pytest.raises(TimeoutError):asyncio.run(extract_isolated('a.pdf','application/pdf',b'%PDF-',timeout=.001))

def test_missing_parser_returns_503(user,monkeypatch):
    async def unavailable(*args,**kwargs):raise ParserUnavailable()
    monkeypatch.setattr('gateway.app.extract',unavailable)
    client,pipe,store,chat=user
    r=client.post('/api/chat',data={'message':'民法','sessionId':chat},files={'file':('a.pdf',b'%PDF-','application/pdf')})
    assert r.status_code==503 and r.json()['detail']=='parser_unavailable'
    assert not pipe.calls

def test_model_capacity_and_failure_release(user):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    entered,released=Event(),Event()
    client,pipe,store,chat=user
    original=pipe.retrieve
    async def busy(query):
        entered.set()
        while not released.is_set():await asyncio.sleep(.01)
        raise RuntimeError('synthetic resource exhaustion')
    pipe.retrieve=busy
    payload={'message':'民法侵權','sessionId':chat}
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(client.post,'/api/chat',json=payload)
        assert entered.wait(5)
        second=client.post('/api/chat',json=payload)
        released.set()
        first=pending.result(timeout=5)
    assert second.status_code==503 and second.json()['detail']=='model_capacity'
    assert first.status_code==503 and 'synthetic resource' not in first.text
    pipe.retrieve=original
    assert client.post('/api/chat',json=payload).status_code==200
