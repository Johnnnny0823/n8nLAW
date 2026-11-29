"""Collect official six-law snapshots and independently audit their structural metadata.

No invented commencement dates; this is an audit index, not the production legal_current alias.
"""
import hashlib
import json
from pathlib import Path
import re
import time
from datetime import datetime, timezone
import httpx
from bs4 import BeautifulSoup

LAWS={'刑法':'C0000001','民法':'B0000001','民事訴訟法':'B0010001','刑事訴訟法':'C0010001',
      '勞動基準法':'N0030001','租賃住宅市場發展及管理條例':'D0060125'}
def sha(data): return hashlib.sha256(data).hexdigest()

def collect(root=Path('/sources'), out=Path('/evidence')):
    root.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    report=[]; corpus=[]
    with httpx.Client(timeout=35,follow_redirects=False,trust_env=False) as client:
        for law,code in LAWS.items():
            url='https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode='+code
            entry={'lawName':law,'sourceUrl':url,'retrievedAt':datetime.now(timezone.utc).isoformat()}
            try:
                response=client.get(url); response.raise_for_status()
                data=response.content
                if len(data)>4*1024**2: raise ValueError('source_size')
                (root/(code+'.html')).write_bytes(data)
                soup=BeautifulSoup(data,'html.parser')
                title=soup.select_one('#hlLawName'); version=soup.select_one('#trLNNDate')
                if not title or law not in title.get_text() or not version: raise ValueError('source_identity_or_version')
                version_text=version.get_text(' ',strip=True)
                match=re.search(r'(\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日',version_text)
                revision=f'{int(match[1])+1911:04}-{int(match[2]):02}-{int(match[3]):02}' if match else None
                status=next((row for row in soup.select('tr') if row.find('th') and '生效狀態' in row.find('th').get_text()),None)
                status_text=(status.find_parent('table') or status).get_text(' ',strip=True) if status else ''
                pending=sorted(set(re.findall(r'第\s*(\d+(?:-\d+)?)\s*條',status_text))) if '尚未生效' in status_text else []
                articles=[]; deleted=[]; ignored=[]
                for row in soup.select('.law-reg .row'):
                    no=row.select_one('.col-no'); body=row.select_one('.col-data .law-article')
                    if not no or not body: continue
                    number=re.fullmatch(r'第\s*(\d+(?:-\d+)?)\s*條',no.get_text(' ',strip=True))
                    if not number: ignored.append(no.get_text(' ',strip=True));continue
                    for br in body.find_all('br'): br.replace_with('\n')
                    text=body.get_text('\n',strip=True)
                    if text in ('（刪除）','(刪除)'): deleted.append(number[1]);continue
                    articles.append({'lawName':law,'articleNumber':number[1],'text':text,'sourceUrl':url,
                        'version':version_text,'lawRevisionDate':revision,'retrievedAt':entry['retrievedAt'],
                        'effectiveDate':None,'temporalReview':'pending' if number[1] in pending else 'not_individually_reviewed',
                        'contentHash':sha(text.encode()),'snapshotHash':sha(data)})
                # Independent numbering inventory uses article anchors, not the production row splitter.
                anchor_numbers=[a.get('name') for a in soup.select('.law-reg .col-no a[name]')
                                if re.fullmatch(r'\d+(?:-\d+)?',a.get('name',''))]
                active=[a['articleNumber'] for a in articles]
                duplicates=sorted({n for n in active if active.count(n)>1})
                missing=sorted(set(anchor_numbers)-set(active)-set(deleted))
                entry.update({'status':'PARTIAL','officialName':title.get_text(strip=True),'version':version_text,
                    'lawRevisionDate':revision,'rawBytes':len(data),'rawHash':sha(data),'chunks':len(articles),
                    'deletedArticles':deleted,'pendingArticles':pending,'officialStatusText':status_text[:2500],
                    'independentAnchorCount':len(anchor_numbers),'duplicates':duplicates,'missingFromAnchors':missing,
                    'unrecognizedRows':ignored,'metadataPresence':all(all(k in a for k in ['lawName','articleNumber','sourceUrl','version','retrievedAt','contentHash']) for a in articles),
                    'temporalGate':'NOT RUN: per-article commencement dates are not asserted from amendment dates',
                    'structurePass':len(articles)>5 and not duplicates and not missing and not ignored})
                corpus.extend(articles)
            except Exception as exc:
                entry.update({'status':'BLOCKED','errorType':type(exc).__name__,'reason':str(exc)[:180]})
            report.append(entry)
            print(json.dumps({k:entry.get(k) for k in ['lawName','status','chunks','structurePass','errorType']},ensure_ascii=False),flush=True)
            time.sleep(.5)
    payload='\n'.join(json.dumps(a,ensure_ascii=False,sort_keys=True) for a in corpus)+'\n'
    (root/'official-articles.jsonl').write_text(payload,encoding='utf-8')
    (out/'corpus-audit.json').write_text(json.dumps({'laws':report,'articles':len(corpus),'corpusHash':sha(payload.encode()),
        'scope':'Official text snapshots; commencement dates not fabricated; not approved for production alias'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__': collect()
