"""Actual browser with deterministic mock pipeline, not a live-LLM quality test."""
import json
import os
from pathlib import Path
import socket
import threading
import time

import pytest
import uvicorn

from gateway.app import Settings, create_app
from gateway.auth import password_hash
from tests.conftest import FakePipeline


@pytest.fixture
def browser_page(tmp_path, article, request):
    from playwright.sync_api import sync_playwright
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    cfg = Settings(db=str(tmp_path/'browser.db'), accounts={
        'demo':{'passwordHash':password_hash('synthetic-browser-password'),'role':'user'},
        'admin':{'passwordHash':password_hash('synthetic-browser-password'),'role':'admin'}},
        origin=f'http://127.0.0.1:{port}',webhook_key='x'*48,read_key='y'*48,rate=1000,
        local_demo=bool(getattr(request, 'param', False)))
    pipe = FakePipeline(article)
    server = uvicorn.Server(uvicorn.Config(create_app(cfg,pipe),host='127.0.0.1',port=port,log_level='error',access_log=False))
    thread = threading.Thread(target=server.run,daemon=True)
    thread.start()
    deadline = time.monotonic()+10
    while not server.started and time.monotonic()<deadline:
        time.sleep(.02)
    assert server.started
    with sync_playwright() as p:
        chrome = os.getenv('PLAYWRIGHT_CHROME_PATH', r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        browser = p.chromium.launch(headless=True, executable_path=chrome if Path(chrome).exists() else None)
        context = browser.new_context(viewport={'width':1280,'height':900})
        page = context.new_page()
        page.goto(cfg.origin)
        yield page, pipe, cfg.origin
        context.close()
        browser.close()
    server.should_exit=True
    thread.join(timeout=5)


def begin_sign_in(page, name='demo'):
    page.locator('#username').fill(name)
    page.locator('#password').fill('synthetic-browser-password')
    page.locator('#loginForm button').click()


def sign_in(page, name='demo'):
    begin_sign_in(page, name)
    page.locator('#loginPanel').wait_for(state='hidden')
    page.locator('.history-item').first.wait_for()


def wait_for_held_route(page, pending):
    # The request event precedes its route callback; pump the browser until the handler owns it.
    deadline = time.monotonic() + 5
    while not pending and time.monotonic() < deadline:
        page.wait_for_timeout(10)
    assert len(pending) == 1


@pytest.mark.parametrize('method', ['typed', 'shortcut'])
def test_signed_out_questions_focus_login_without_losing_input(browser_page, method):
    from playwright.sync_api import expect
    page, pipe, _ = browser_page
    if method == 'typed':
        question = '正常工時上限？'
        page.locator('#userInput').fill(question)
        page.locator('#sendBtn').click()
    else:
        button = page.locator('.suggestion-chip').first
        question = button.get_attribute('data-question') or button.inner_text()
        button.click()
    expect(page.locator('#username')).to_be_focused()
    expect(page.locator('#loginPanel')).to_be_visible()
    expect(page.locator('#userInput')).to_have_value(question)
    assert not pipe.calls


def test_expired_login_preserves_question_and_focuses_login(browser_page):
    from playwright.sync_api import expect
    page, _, origin = browser_page
    sign_in(page)
    page.request.post(origin+'/api/logout', headers={'X-Requested-With':'legal-ui'})
    page.locator('#userInput').fill('正常工時上限？')
    page.locator('#sendBtn').click()
    expect(page.locator('#username')).to_be_focused()
    expect(page.locator('#userInput')).to_have_value('正常工時上限？')


@pytest.mark.parametrize('method', ['button', 'enter', 'shortcut'])
def test_logged_in_questions_reach_pipeline(browser_page, method):
    from playwright.sync_api import expect
    page, pipe, _ = browser_page
    sign_in(page)
    if method == 'shortcut':
        page.locator('.suggestion-chip').first.click()
    else:
        page.locator('#userInput').fill('正常工時上限？')
        if method == 'enter':
            page.locator('#userInput').press('Enter')
        else:
            page.locator('#sendBtn').click()
    expect(page.locator('#securityStatus')).to_contain_text('verified',timeout=10000)
    assert any(call[0]=='retrieve' for call in pipe.calls)
    assert any(call[0]=='generate' for call in pipe.calls)


@pytest.mark.parametrize('browser_page', [True], indirect=True)
def test_local_demo_needs_no_password_and_preserves_shortcuts(browser_page):
    from playwright.sync_api import expect
    page, _, origin = browser_page
    expect(page.locator('#demoLoginBtn')).to_be_visible()
    expect(page.locator('#loginForm')).to_be_hidden()
    page.locator('.suggestion-chip').first.click()
    expect(page.locator('#demoLoginBtn')).to_be_focused()
    expect(page.locator('#userInput')).not_to_have_value('')
    page.locator('#demoLoginBtn').click()
    expect(page.locator('#loginPanel')).to_be_hidden()
    expect(page.locator('.suggestion-chip')).to_have_count(3)
    page.locator('#sendBtn').click()
    expect(page.locator('#securityStatus')).to_contain_text('verified',timeout=10000)
    assert page.request.get(origin+'/api/admin/security').status == 403
    page.locator('#logoutBtn').click()
    expect(page.locator('#demoLoginBtn')).to_be_visible()
    assert page.request.get(origin+'/api/me').status == 401


def test_browser_login_citation_file_xss_and_admin(browser_page, tmp_path):
    from playwright.sync_api import expect
    page, pipe, origin = browser_page
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    sign_in(page)
    expect(page.locator('#adminBtn')).to_be_hidden()
    page.locator('#userInput').fill('侵權如何求償 A123456789')
    page.locator('#sendBtn').click()
    expect(page.locator('#securityStatus')).to_contain_text('verified',timeout=10000)
    expect(page.locator('.message-content a')).to_have_attribute('href',pipe.article['sourceUrl'])
    expect(page.locator('.message-content blockquote')).to_have_text(pipe.article['text'])
    assert page.evaluate('localStorage.getItem("chatSessions")') is None
    # The model returns attacker-controlled HTML as plain answer text. It must not create an element.
    pipe.malicious = json.dumps({'answer':'<img src=x onerror="window.xssExecuted=true"> 民法第184條',
        'citations':[{'lawName':'民法','articleNumber':'184','quote':pipe.article['text']}]})
    page.locator('#userInput').fill('再請分析侵權')
    page.locator('#sendBtn').click()
    expect(page.locator('.message-content').last).to_contain_text('<img src=x',timeout=10000)
    assert page.locator('.message-content img').count() == 0
    assert page.evaluate('window.xssExecuted === true') is False
    page.locator('#fileInput').set_input_files({'name':'<svg onload=alert(1)>.png','mimeType':'image/png','buffer':b'bad'})
    expect(page.locator('#filePreviewArea')).to_contain_text('<svg onload=alert(1)>.png')
    assert page.locator('#filePreviewArea svg').count() == 0
    page.locator('#userInput').fill('分析文件')
    page.locator('#sendBtn').click()
    expect(page.locator('#securityStatus')).to_contain_text('文件安全檢查未通過',timeout=10000)
    assert page.request.get(origin+'/api/admin/security').status == 403
    page.locator('#logoutBtn').click()
    expect(page.locator('#loginPanel')).to_be_visible()
    sign_in(page,'admin')
    expect(page.locator('#adminBtn')).to_be_visible()
    page.locator('#adminBtn').click()
    expect(page.locator('#adminPanel')).to_contain_text('完成請求')
    page.screenshot(path=str(tmp_path/'security-dashboard.png'),full_page=True)
    assert errors == []


def test_mobile_login_and_sidebar(browser_page):
    from playwright.sync_api import expect
    page, _, _ = browser_page
    page.set_viewport_size({'width':390,'height':844})
    sign_in(page)
    page.locator('#toggleSidebarBtn').click()
    expect(page.locator('#chatSidebar')).to_have_class('chat-sidebar open')
    page.locator('#newChatBtn').click()
    expect(page.locator('#chatSidebar')).to_have_class('chat-sidebar')


def test_late_history_keeps_reopened_mobile_sidebar(browser_page):
    from playwright.sync_api import expect
    page,_,_=browser_page
    page.set_viewport_size({'width':390,'height':844})
    pending=[]
    page.route('**/api/sessions/*',lambda route:pending.append(route))
    with page.expect_request(lambda r:'/api/sessions/' in r.url and r.method=='GET'):
        begin_sign_in(page)
    wait_for_held_route(page, pending)
    page.locator('#toggleSidebarBtn').click()
    expect(page.locator('#chatSidebar')).to_have_class('chat-sidebar open')
    pending.pop().fulfill(status=200,json={'messages':[]})
    expect(page.locator('.message-content')).to_contain_text('請描述法律問題')
    expect(page.locator('#chatSidebar')).to_have_class('chat-sidebar open')


def test_logout_revokes_session_while_chat_is_pending(browser_page):
    from playwright.sync_api import expect
    page, _, origin = browser_page
    sign_in(page)
    pending = []
    page.route('**/api/chat', lambda route: pending.append(route))
    page.locator('#userInput').fill('分析侵權問題')
    with page.expect_request(lambda r: r.url.endswith('/api/chat')):
        page.locator('#sendBtn').click()
    expect(page.locator('#sendBtn')).to_be_disabled()
    page.locator('#logoutBtn').click()
    expect(page.locator('#loginPanel')).to_be_visible()
    assert page.request.get(origin+'/api/me').status == 401
    with page.expect_response(lambda r: r.url.endswith('/api/chat')):
        pending.pop().fulfill(status=200, json={'answer':'previous-account-answer',
            'citations':[], 'verificationStatus':'verified'})
    page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
    expect(page.locator('#sendBtn')).to_be_enabled()
    expect(page.locator('#chatWindow')).not_to_contain_text('previous-account-answer')


def test_late_history_cannot_restore_previous_account_view_after_logout(browser_page):
    from playwright.sync_api import expect
    page,_,_=browser_page
    pending=[]
    page.route('**/api/sessions/*',lambda route:pending.append(route))
    with page.expect_request(lambda r:'/api/sessions/' in r.url and r.method=='GET'):
        begin_sign_in(page)
    wait_for_held_route(page, pending)
    page.locator('#logoutBtn').click()
    expect(page.locator('#loginPanel')).to_be_visible()
    route=pending.pop()
    with page.expect_response(lambda r:'/api/sessions/' in r.url):
        route.fulfill(status=200,json={'messages':[{'role':'assistant','content':'SYNTHETIC_PREVIOUS_ACCOUNT_NOTE'}]})
    page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
    expect(page.locator('#chatWindow')).to_be_empty()
    assert 'SYNTHETIC_PREVIOUS_ACCOUNT_NOTE' not in page.locator('body').inner_text()
