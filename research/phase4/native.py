"""Verify scanner identifiers against CVE CNA records without assuming exploitability."""
import asyncio
from datetime import datetime,timezone
import json
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[2]
async def main():
    existing=json.loads((ROOT/'docs/research/results/container-audit.json').read_text(encoding='utf-8'))
    grouped={}
    for image in ['gateway','qdrant_patched']:
        for record in existing['scans'][image]['findings']:
            item=grouped.setdefault(record['VulnerabilityID'],{'cve':record['VulnerabilityID'],'packages':[]})
            item['packages'].append({'image':image,'package':record['PkgName'],'version':record['InstalledVersion'],
                                     'scannerSeverity':record['Severity'],'scannerFix':record['FixedVersion']})
    semaphore=asyncio.Semaphore(4)
    async with httpx.AsyncClient(timeout=15,follow_redirects=False) as client:
        async def check(item):
            url='https://cveawg.mitre.org/api/cve/'+item['cve']
            async with semaphore:
                try:
                    r=await client.get(url)
                    item['primarySource']=url;item['httpStatus']=r.status_code
                    if r.status_code==200:
                        doc=r.json(); cna=doc.get('containers',{}).get('cna',{})
                        item['recordState']=doc.get('cveMetadata',{}).get('state')
                        item['description']=' '.join(d['value'] for d in cna.get('descriptions',[]) if d.get('lang')=='en')[:3000]
                        item['affected']=cna.get('affected',[])
                        item['references']=[x['url'] for x in cna.get('references',[])][:12]
                    else:item['recordState']='UNVERIFIED'
                except Exception as exc:item.update({'primarySource':url,'recordState':'UNVERIFIED','errorType':type(exc).__name__})
            parser=any(p['package'] in ['libxml2','libtesseract5','tesseract-ocr','libtiff6','libexpat1'] for p in item['packages'])
            item['runtimeReachability']='Potential native parsing path; malicious-file preconditions require advisory and call-path review' if parser else 'Package presence alone insufficient; executable or library call-path applicability unproven'
            item['exploitationReproduced']=False
            item['mitigations']=['loopback/internal services','cap_drop ALL','no-new-privileges','bounded parser child','synthetic files only during acceptance']
            item['upgradeRisk']='ABI/parser/OCR or service regression; re-run pinned corpus and end-to-end tests after update'
            item['releaseDisposition']='BLOCKS public sensitive-document release pending applicability triage or accepted remediation'
        await asyncio.gather(*(check(item) for item in grouped.values()))
    result={'checkedAt':datetime.now(timezone.utc).isoformat(),'inputScope':'Prior pinned images; freshly built OS packages may differ and require new scan',
            'advisories':list(grouped.values()),'confirmedExploitable':0,
            'warning':'Unreproduced is not safe; failed primary lookup is not evidence that an advisory is false.'}
    target=ROOT/'runtime/phase4/evidence/native-triage.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'identifiers':len(grouped),'primaryPublished':sum(x.get('recordState')=='PUBLISHED' for x in grouped.values()),
                      'unverified':sum(x.get('recordState')=='UNVERIFIED' for x in grouped.values()),'exploitability':'not demonstrated'}))

if __name__=='__main__':asyncio.run(main())
