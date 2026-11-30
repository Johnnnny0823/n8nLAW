"""Add explicit unknown temporal status and retain official historic source references."""
import hashlib,json
from pathlib import Path
from datetime import datetime,timezone
import httpx
from bs4 import BeautifulSoup

def main():
    facts=json.loads(Path('/evidence/temporal-facts.json').read_text())
    articles=[json.loads(s) for s in Path('/sources/official-articles.jsonl').read_text().splitlines()]
    output=[]
    for a in articles:
        law=next(x for x in facts['laws'] if x['lawName']==a['lawName'])
        pending=a['lawName']=='民法' and a['articleNumber'] in ['166-1','1223']
        output.append({k:a[k] for k in ['lawName','articleNumber','contentHash','sourceUrl','retrievedAt','version']} | {
            'promulgationDate':law.get('promulgationDate'),'amendmentDate':law.get('amendmentDate'),
            'dateScope':'whole-law header dates, not an article commencement date','effectiveDate':None,
            'effectStatus':'official_pending_amendment_notice' if pending else 'unknown_not_reviewed',
            'repealStatus':'unknown_not_individually_reviewed','historicalApplicability':'unknown',
            'evidenceUrl':law['sourceUrl'],'temporalSourceHash':law.get('sourceHash')})
    Path('/evidence/article-temporal-inventory.jsonl').write_text('\n'.join(json.dumps(a,ensure_ascii=False) for a in output)+'\n',encoding='utf-8')
    url='https://law.moj.gov.tw/LawClass/LawOldVer.aspx?pcode=B0000001'
    with httpx.Client(timeout=35,trust_env=False) as client:
        response=client.get(url);response.raise_for_status();raw=response.content
        Path('/sources/temporal/civil-official-old-version.html').write_bytes(raw)
        historic={'url':url,'retrievedAt':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(raw).hexdigest(),
                  'status':'PARTIAL','scope':'Official old-version page saved; not a full historical corpus or case-time legal opinion',
                  'currentIndexChanged':False,'approvedArticleEffectiveDates':0,'articleInventoryRows':len(output),
                  'pendingCivilArticles':['166-1','1223'],'deletedArticlesCoverage':'Deleted entries excluded from prior nondeleted corpus; no claim of complete historical/repeal mapping'}
        Path('/evidence/temporal-inventory.json').write_text(json.dumps(historic,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(historic,ensure_ascii=False))
if __name__=='__main__':main()
