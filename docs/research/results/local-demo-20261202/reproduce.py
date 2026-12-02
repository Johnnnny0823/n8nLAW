"""Live local-demo browser, no account/password or mock responses."""
import json,time,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(os.environ['QA_EVIDENCE_DIR']);OUT.mkdir(parents=True,exist_ok=True)
ORIGIN=os.environ['QA_ORIGIN']
path=OUT/'demo-live.jsonl'
if path.exists():raise SystemExit('Preserve prior results')
with sync_playwright() as p,path.open('w',encoding='utf-8') as out:
    browser=p.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    page=browser.new_page(viewport={'width':1365,'height':1000});errors=[]
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    page.goto(ORIGIN)
    expect(page.locator('#demoLoginBtn')).to_be_visible()
    expect(page.locator('#loginForm')).to_be_hidden()
    page.locator('#demoLoginBtn').click()
    expect(page.locator('#loginPanel')).to_be_hidden()
    expect(page.locator('.suggestion-chip')).to_have_count(3)
    for method,number in [('shortcut','30'),('typed','38')]:
        start=time.perf_counter();row={'method':method,'model':'qwen2.5:7b','passwordEntered':False,'passed':False}
        try:
            with page.expect_response(lambda r:r.url.endswith('/api/chat'),timeout=120000) as response:
                if method=='shortcut':page.locator('.suggestion-chip').first.click()
                else:
                    page.locator('#userInput').fill('依勞動基準法，現在工作滿一年未滿兩年的勞工，有幾天特別休假？請簡短回答並引用條文。')
                    page.locator('#sendBtn').click()
            body=response.value.json();row.update({'httpStatus':response.value.status,'result':body})
            row['passed']=response.value.status==200 and body.get('verificationStatus')=='verified' and any(c['articleNumber']==number for c in body.get('citations',[]))
            expect(page.locator('#sendBtn')).to_be_enabled(timeout=10000)
            if row['passed']:page.screenshot(path=str(OUT/('demo-'+method+'.png')),full_page=True)
        except Exception as exc:row['errorType']=type(exc).__name__
        row['seconds']=time.perf_counter()-start;out.write(json.dumps(row,ensure_ascii=False)+'\n');out.flush()
        print(json.dumps({k:row.get(k) for k in ['method','passed','httpStatus','seconds','errorType']}),flush=True)
    denied=page.request.get(ORIGIN+'/api/admin/security').status
    page.locator('#logoutBtn').click();expect(page.locator('#demoLoginBtn')).to_be_visible()
    revoked=page.request.get(ORIGIN+'/api/me').status
    row={'method':'authorization','adminStatus':denied,'afterLogoutStatus':revoked,'pageErrors':errors,'passed':denied==403 and revoked==401 and not errors}
    out.write(json.dumps(row)+'\n');print(json.dumps(row),flush=True);browser.close()
