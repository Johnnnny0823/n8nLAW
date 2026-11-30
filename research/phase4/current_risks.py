"""Inventory every fresh finding, verify CVE conditions where available; do not infer exploits."""
import asyncio,json
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'runtime/phase4/evidence'
async def main():
    scans=json.loads((E/'fresh-scans.json').read_text(encoding='utf-8'))['scans'];items={}
    old=json.loads((E/'native-triage-assessed.json').read_text(encoding='utf-8'))
    known={i['cve']:i for i in old['advisories']}
    for scan in scans:
        if scan['status']!='PASS':continue
        report=json.loads((E/('trivy-'+scan['name']+'.json')).read_text(encoding='utf-8'))
        for target in report.get('Results',[]):
            for finding in target.get('Vulnerabilities',[]):
                id=finding['VulnerabilityID']
                item=items.setdefault(id,{'id':id,'packages':[],'title':finding.get('Title'),
                    'scannerDescription':finding.get('Description',''),'primarySource':finding.get('PrimaryURL'),
                    'conditionSource':'Scanner advisory summary; primary conditions not yet independently checked',
                    'exploitationReproduced':False})
                item['packages'].append({'image':scan['name'],'imageId':scan['imageId'],'package':finding['PkgName'],
                    'installed':finding['InstalledVersion'],'fixed':finding.get('FixedVersion'),
                    'target':target['Target'],'severity':finding['Severity']})
    semaphore=asyncio.Semaphore(4)
    async with httpx.AsyncClient(timeout=12,follow_redirects=False) as client:
        async def enrich(item):
            id=item['id']
            if id in known:
                original=known[id];item['primaryState']=original.get('recordState')
                item['primaryDescription']=original.get('description','');item['primaryAffected']=original.get('affected',[])
                item['conditionSource']=original['primarySource'];item['reachability']=original['assessedReachability'] if 'assessedReachability' in original else original['runtimeReachability']
            elif id.startswith('CVE-'):
                async with semaphore:
                    try:
                        url='https://cveawg.mitre.org/api/cve/'+id;r=await client.get(url);item['primaryHttpStatus']=r.status_code
                        if r.status_code==200:
                            doc=r.json();cna=doc.get('containers',{}).get('cna',{})
                            item['primaryState']=doc.get('cveMetadata',{}).get('state')
                            item['primaryDescription']=' '.join(x['value'] for x in cna.get('descriptions',[]) if x.get('lang')=='en')
                            item['primaryAffected']=cna.get('affected',[]);item['conditionSource']=url
                        else:item['primaryState']='UNVERIFIED'
                    except Exception as exc:item.update({'primaryState':'UNVERIFIED','primaryLookupError':type(exc).__name__})
            else:item['primaryState']='UNVERIFIED'
            item.setdefault('reachability','已核對套件存在；對應易受影響函式、build條件與目前HTTP/OCR/模型路徑未逐項證明。不可僅依severity推定可利用。')
            item['mitigation']='內網／loopback、權限與資源限制、固定workflow及白名單文件；正式服務前仍須函式／版本適用性查核。'
            item['residualRisk']='未完整證明觸發路徑；未重現不是安全證明，bundled native可能另有掃描盲點。'
            item['releaseDisposition']='PARTIAL；正式公開敏感資料服務前需修補、驗收或逐項核准風險接受。'
        await asyncio.gather(*(enrich(i) for i in items.values()))
    (E/'current-risk-register.json').write_text(json.dumps({'scannedImages':scans,'risks':list(items.values()),
        'scope':'Every HIGH/CRITICAL fresh scanner identifier; not confirmed exploitability'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# 本輪新建映像風險逐項台帳','',
        '掃描執行成功不表示安全通過。以下每個ID列出目前套件版本、來源條件、修補版及適用性限制；原生舊命中的深入備註另見NATIVE_RISK_REGISTER。函式可達性未確認者不得稱可被攻擊，也不得稱安全。',
        '', '|ID／套件／映像|條件與來源|修補／相容性|可達性、緩解、殘餘及發布|','|---|---|---|---|']
    def cell(s):return str(s).replace('|','／').replace('\n',' ').replace('<','&lt;').replace('>','&gt;')
    for item in items.values():
        packages=sorted({p['image']+': '+p['package']+' '+p['installed'] for p in item['packages']})
        fixed=sorted({p['package']+' → '+p['fixed'] for p in item['packages'] if p.get('fixed')})
        fix='；'.join(fixed) if fixed else '掃描未提供修補版，須查vendor backport與受影響build，不能推定無修補。'
        desc=item.get('primaryDescription') or item['scannerDescription'] or '條件未核實；不猜測機制。'
        url=item['conditionSource'] if item['conditionSource'].startswith('https://') else item.get('primarySource')
        source=f"[{item['id']}]({url})" if url else item['id']
        lines.append('|'+cell(source+'；'+'；'.join(packages))+'|'+cell(item.get('primaryState')+'；'+desc[:500])+'|'+
            cell(fix+' 升級涉及ABI、OCR／PDF、n8n節點與模型相容性；須重跑對應端對端驗收。')+'|'+
            cell(item['reachability']+' '+item['mitigation']+' '+item['residualRisk']+' '+item['releaseDisposition'])+'|')
    if not items:lines.extend(['','沒有成功掃描的風險資料不等於零漏洞；請查fresh-scans.json的BLOCKED原因。'])
    (ROOT/'docs/security/FRESH_SCAN_REGISTER.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'freshIdentifiers':len(items),'primaryPublished':sum(i.get('primaryState')=='PUBLISHED' for i in items.values()),
                      'confirmedExploitable':0,'confirmedExploitableMeaning':'No exploitation demonstrated; not a safety claim'}))

if __name__=='__main__':asyncio.run(main())
