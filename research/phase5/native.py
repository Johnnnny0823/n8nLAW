"""Reconcile new Worker scan with unchanged image provenance and prior primary triage."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'runtime/phase5/evidence';P4=ROOT/'docs/research/results/phase4'
def main():
    current=json.loads((E/'fresh-scans.json').read_text(encoding='utf-8'))['scans'];old=json.loads((P4/'fresh-scans.json').read_text(encoding='utf-8'))['scans']
    env=json.loads((E/'environment.json').read_text(encoding='utf-8'));services={r['service']:r for r in env['services']}
    retained=[r for r in old if r['name'] in ['qdrant','n8n','ollama']]
    provenance=[{'service':r['name'],'previousScannedImageId':r['imageId'],'runningImageId':services[r['name']]['imageId'],'sameImage':r['imageId']==services[r['name']]['imageId']} for r in retained]
    prior={r['id']:r for r in json.loads((P4/'current-risk-register.json').read_text(encoding='utf-8'))['risks']};items={}
    for scan in retained+current:
        if scan['status']!='PASS':continue
        for f in scan['findings']:
            id=f['VulnerabilityID'];r=items.setdefault(id,{'id':id,'currentPackages':[],'previousPrimaryTriage':prior.get(id),'status':'PARTIAL','exploitationReproduced':False,
                'releaseImpact':'Blocks public untrusted-document deployment pending advisory-specific resolution; not alone an Alpha source blocker',
                'mitigation':'Networkless non-root resource-bounded parser without Gateway DB/credential mounts; fixed workflow and least privilege',
                'limitations':'Isolation lowers impact; does not prove native vulnerability unreachable, patched or safe. Bundled wheel native libraries may be outside scanner coverage.'})
            r['currentPackages'].append({'image':scan['name'],'imageId':scan['imageId'],'package':f['PkgName'],'installedVersion':f['InstalledVersion'],'fixedVersion':f.get('FixedVersion'),'severity':f['Severity'],'primaryUrl':f.get('PrimaryURL')})
    result={'unchangedImageProvenance':provenance,'currentDistinctAdvisories':len(items),'risks':list(items.values()),'coverage':'Changed Gateway/Worker freshly scanned; identical Qdrant/n8n/Ollama image scans retained, not represented as freshly rescanned; primary conditions inherited with explicit provenance'}
    (E/'native-risk-register.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=['# Phase 5 原生依賴風險','','Changed Gateway/Worker fresh scan; other image IDs verified against previous scans. This is package inventory and mitigation evidence, not exploit testing. Primary trigger/build/function conditions remain in the per-ID original triage linked in JSON.','','|CVE / advisory|Current package/version/fix|Trigger and compatibility review|Mitigation / residual / release|','|---|---|---|---|']
    for id,r in sorted(items.items()):
        package='; '.join(f"{p['image']}: {p['package']} {p['installedVersion']} → {p['fixedVersion'] or 'no vendor fix listed'}" for p in r['currentPackages'])
        conditions='See native-risk-register.json previousPrimaryTriage and Phase4 CURRENT_RISK_REGISTER; unchanged conditions require build/function revalidation. Upgrade compatibility not yet tested.'
        text.append(f"|{id}|{package}|{conditions}|Networkless low-privilege Worker; reachability/exploitation unconfirmed; PARTIAL; blocks public deployment, not solely Alpha source|")
    (ROOT/'docs/security/PHASE5_NATIVE_REVIEW.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    print(json.dumps({'distinctAdvisories':len(items),'unchangedImagesVerified':all(p['sameImage'] for p in provenance),'newIds':sorted(set(items)-set(prior))}))
if __name__=='__main__':main()
