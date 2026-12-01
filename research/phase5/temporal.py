"""Official temporal facts sidecar only; never changes the 3320 indexed texts or guesses dates."""
import json,hashlib,re
from datetime import datetime,timezone
from pathlib import Path
import httpx
from bs4 import BeautifulSoup
from gateway.rag import LAWS

def main():
    dest=Path('/sources/temporal');dest.mkdir(exist_ok=True);rows=[]
    with httpx.Client(timeout=35,trust_env=False,follow_redirects=False) as client:
        for law,code in LAWS.items():
            url='https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode='+code
            row={'lawName':law,'sourceUrl':url,'retrievedAt':datetime.now(timezone.utc).isoformat(),'effectiveDate':None,'status':'PARTIAL'}
            try:
                response=client.get(url);response.raise_for_status();raw=response.content;(dest/(code+'.html')).write_bytes(raw)
                soup=BeautifulSoup(raw,'html.parser');table={}
                for tr in soup.select('tr'):
                    th=tr.find('th');td=tr.find('td')
                    if th and td:table[th.get_text(' ',strip=True).strip('：:')]=td.get_text(' ',strip=True)
                def roc(value):
                    match=re.search(r'民國\s*(\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日',value)
                    return f'{int(match[1])+1911:04}-{int(match[2]):02}-{int(match[3]):02}' if match else None
                row.update({'promulgationDate':roc(table.get('公布日期','')),'amendmentDate':roc(table.get('修正日期','')),
                    'officialTemporalStatement':table.get('生效狀態',''),'sourceHash':hashlib.sha256(raw).hexdigest(),
                    'historicalVersionUrls':sorted({'https://law.moj.gov.tw'+a['href'] if a['href'].startswith('/') else 'https://law.moj.gov.tw/LawClass/'+a['href'] for a in soup.select('a[href]') if 'LawOldVer' in a['href']}),
                    'reason':'Per-article commencement and historical applicability not established by a promulgation/amendment date; no model inference'})
            except Exception as exc:row.update({'status':'BLOCKED','errorType':type(exc).__name__})
            rows.append(row)
    (Path('/evidence')/'temporal-facts.json').write_text(json.dumps({'laws':rows,'indexedTextsModified':False,'approvedCurrentLawIndex':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'laws':len(rows),'officialPagesFetched':sum('sourceHash' in r for r in rows),'effectiveDatesApproved':0}))
if __name__=='__main__':main()
