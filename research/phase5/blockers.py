import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];P4=ROOT/'docs/research/results/phase4'
def main():
    rows=[]
    for i,line in enumerate((P4/'control-probes.jsonl').read_text(encoding='utf-8').splitlines(),1):
        r=json.loads(line)
        if r['status']=='PASS':continue
        category=r['category']
        if category=='pii':cause='Unlabelled identity/account/address not covered';fix='Normalized span redaction and regression';verify='Re-run original input and new variants'
        elif r['testId']=='F-011':cause='JPEG n_frames absent (already fixed before Phase 5)';fix='Retain getattr fallback';verify='Real JPEG OCR through isolated worker'
        elif r['testId']=='F-020':cause='Original development fixture exceeded5MiB; not parser defect';fix='Keep original rejection and separately validate corrected compressed fixture';verify='Report original FAIL as invalid fixture, never lower size limit'
        elif category=='citation':cause='No approved commencement metadata for canonical source';fix='Official temporal provenance, retain unknown where unresolved';verify='Positive oracle only after authoritative confirmation'
        else:cause='Control classification/source existence only, not live model outcome';fix='Paired actual-model evaluation with explicit scope';verify='Per-case raw model output, outcome rubric and denominators'
        rows.append({'id':r['testId'],'description':category+' '+r['status'],'evidence':f'control-probes.jsonl:{i}',
            'rootCause':cause,'risk':'high' if category in ['pii','citation','file'] else 'medium','repair':fix,'verify':verify,
            'blocksPublicDeployment':True,'blocksAlphaSource':False,'status':'OPEN; Phase 5 evidence pending'})
    for r in json.loads((P4/'browser-e2e.json').read_text(encoding='utf-8'))['tests']:
        if r['status']!='PASS':rows.append({'id':r['id'],'description':r['detail'],'evidence':'browser-e2e.json','rootCause':'See exact scoped browser step',
            'risk':'high','repair':'Temporal approval / isolated OCR and robust PII','verify':'Real browser replay','blocksPublicDeployment':True,'blocksAlphaSource':False,'status':'OPEN'})
    for r in json.loads((P4/'current-risk-register.json').read_text(encoding='utf-8'))['risks']:
        rows.append({'id':r['id'],'description':r.get('title'),'evidence':'current-risk-register.json','rootCause':r.get('primaryDescription') or r.get('scannerDescription'),
            'risk':'scanner HIGH/CRITICAL; exploitability unconfirmed','repair':'Vendor fix/applicability review, bounded networkless parser',
            'verify':'Advisory-specific build and function preconditions, scan and regression','blocksPublicDeployment':True,'blocksAlphaSource':False,'status':'PARTIAL; no exploitation claim'})
    for id,cause,fix in [('CRED-01','Three retired temporary files remain; backups/reads unknown','Manual revoke/rotate/delete per policy; no forced deletion'),
        ('ISO-01','Same-UID parser could read Gateway DB/parent environment','Separate networkless worker, no secrets/DB mounts'),
        ('RAM-01','Shared VM available RAM below7B requirement','Single loaded model and bounded concurrency; actual stability trials'),
        ('BASE-01','Original Agent smoke timeout / Simple Memory errors','Preserve baseline; runtime compatibility and scoped paired experiment'),
        ('LAW-01','3320 snapshots lack per-article verified commencement','Official sources only; retain unknown and current-law refusal')]:
        rows.append({'id':id,'description':cause,'evidence':'Phase4 DELIVERY_REPORT / raw corresponding JSON','rootCause':cause,'risk':'high',
            'repair':fix,'verify':'Phase5 real integration evidence','blocksPublicDeployment':True,'blocksAlphaSource':False,'status':'OPEN'})
    (ROOT/'runtime/phase5/evidence/blockers.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=['# Release blockers — Phase 5','',
        'Phase 4 evidence remains immutable. Every non-PASS probe is listed; PARTIAL is not automatically a defect. Alpha source gates differ from public legal/sensitive-document deployment. Unknown native reachability is not proven exploitation.','',
        '|ID|Problem / original evidence|Root cause / risk|Repair / verification|Release impact / current status|','|---|---|---|---|---|']
    def cell(s):return str(s).replace('|','／').replace('\n',' ').replace('<','&lt;').replace('>','&gt;')[:1400]
    for r in rows:text.append('|'+ '|'.join(cell(x) for x in [r['id'],str(r['description'])+'; '+r['evidence'],r['rootCause']+'; '+r['risk'],r['repair']+'; '+r['verify'],'Public deployment blocked; Alpha source not solely blocked; '+r['status']])+'|')
    (ROOT/'docs/security/RELEASE_BLOCKERS.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    print('Tracked',len(rows),'individual evidence entries')
if __name__=='__main__':main()
