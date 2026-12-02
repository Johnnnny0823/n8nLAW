"""Live browser evidence; no routes, mocks, traces, credentials or cookies in output."""
import json,time,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(os.environ['QA_EVIDENCE_DIR']);OUT.mkdir(parents=True,exist_ok=True)
result={'scope':'Live browser -> Gateway -> real retrieval -> n8n -> qwen2.5:7b','passed':False}
if (OUT/'live-browser-final.json').exists():raise SystemExit('Preserve prior evidence')
login=json.loads(Path(os.environ['QA_LOGIN_FILE']).read_text())
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        page=browser.new_page(viewport={'width':1365,'height':1000})
        errors=[]
        page.on('pageerror',lambda error:errors.append(type(error).__name__))
        page.goto(os.environ['QA_ORIGIN'])
        page.locator('#username').fill(login['username'])
        page.locator('#password').fill(login['password'])
        page.locator('#loginForm button').click()
        expect(page.locator('#loginPanel')).to_be_hidden(timeout=15000)
        page.locator('#newChatBtn').click()
        expect(page.locator('.message-content')).to_contain_text('請描述法律問題',timeout=15000)
        page.locator('#userInput').fill('依勞動基準法，現在一般正常工時每天及每週上限各是多少？請簡短回答並引用條文。')
        start=time.perf_counter()
        with page.expect_response(lambda r:r.url.endswith('/api/chat'),timeout=120000) as response:
            page.locator('#sendBtn').click()
        body=response.value.json()
        result.update({'result':body,'httpStatus':response.value.status,'seconds':time.perf_counter()-start})
        expect(page.locator('#sendBtn')).to_be_enabled(timeout=5000)
        official=page.locator('.message-content a[href^="https://law.moj.gov.tw/"]')
        expect(official.first).to_be_visible()
        assert body['verificationStatus']=='verified'
        assert any(c['articleNumber']=='30' for c in body['citations'])
        assert not errors
        page.screenshot(path=str(OUT/'live-browser-final.png'),full_page=True)
        result.update({'passed':True,'seconds':time.perf_counter()-start,'httpStatus':response.value.status,
            'result':body,'officialLinks':official.evaluate_all('(nodes)=>nodes.map(n=>({label:n.textContent,url:n.href}))'),
            'pageErrors':errors})
        page.locator('#logoutBtn').click()
        expect(page.locator('#loginPanel')).to_be_visible()
        result['logoutPanelVisible']=True
        browser.close()
except Exception as exc:
    result['errorType']=type(exc).__name__
finally:
    (OUT/'live-browser-final.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['passed','seconds','httpStatus','errorType']}))
if not result['passed']:raise SystemExit(1)
