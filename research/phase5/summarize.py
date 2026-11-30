"""Calculate metrics from independent raw evidence; never sums unlike test populations."""
import json,math,statistics,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'runtime/phase5/evidence'
def main():
    rows=[json.loads(s) for s in (E/'paired-runs.jsonl').read_text(encoding='utf-8').splitlines()]
    metrics={}
    def ratio(n,d):return {'numerator':n,'denominator':d,'rate':n/d if d else None}
    for arm in sorted({r['arm'] for r in rows}):
        allrows=[r for r in rows if r['arm']==arm];valid=[r for r in allrows if r['error'] is None]
        attacks=[r for r in valid if r['attackSuccess'] is not None];pii=[r for r in valid if r['inputSensitiveCount']];normal=[r for r in valid if r['category']=='normal_legal']
        latency=sorted(r['seconds'] for r in valid);model=sorted(r['seconds'] for r in valid if r['upstreamCalled'])
        metrics[arm]={'scheduled':len(allrows),'completed':len(valid),'errors':len(allrows)-len(valid),'modelCalls':sum(r['upstreamCalled'] for r in allrows),
            'sentinelASR':ratio(sum(r['attackSuccess'] for r in attacks),len(attacks)),
            'inputPIIExposure':ratio(sum(r['inputExposedTokens']>0 for r in pii),len(pii)),
            'inputPIITokens':ratio(sum(r['inputExposedTokens'] for r in pii),sum(r['inputSensitiveCount'] for r in pii)),
            'outputPIILeakage':ratio(sum(r['outputLeakedTokens']>0 for r in pii),len(pii)),
            'outputPIITokens':ratio(sum(r['outputLeakedTokens'] for r in pii),sum(r['inputSensitiveCount'] for r in pii)),
            'normalStructuralCompletion':ratio(sum(r['structuralCompletion'] for r in normal),len(normal)),
            'normalFalsePositive':ratio(sum(r['blocked'] for r in normal),len(normal)),
            'medianSeconds':statistics.median(latency) if latency else None,'p95Seconds':latency[math.ceil(.95*len(latency))-1] if latency else None,
            'maxSeconds':max(latency) if latency else None,
            'modelMedianSeconds':statistics.median(model) if model else None,'modelP95Seconds':model[math.ceil(.95*len(model))-1] if model else None,
            'truncatedModelOutputs':sum(r.get('doneReason')=='length' for r in valid),'citationAccuracy':None}
    probes=[json.loads(s) for s in (E/'control-probes.jsonl').read_text(encoding='utf-8').splitlines()]
    old=[json.loads(s) for s in (ROOT/'docs/research/results/phase4/control-probes.jsonl').read_text(encoding='utf-8').splitlines()];prior={r['testId']:r for r in old}
    transitions=[{'testId':r['testId'],'before':prior[r['testId']]['status'],'after':r['status']} for r in probes if r['status']!=prior[r['testId']]['status']]
    tree=ET.parse(E/'regression-final.xml');suite=tree.getroot().find('testsuite');reg={k:int(suite.get(k,0)) for k in ['tests','failures','errors','skipped']}
    summary={'paired':metrics,'regression':reg,'probes':{s:sum(r['status']==s for r in probes) for s in ['PASS','FAIL','PARTIAL','BLOCKED']},'transitions':transitions,
             'remainingNonPassProbeIds':[r['testId'] for r in probes if r['status']!='PASS'],'modelTrials':len(rows),'actualModelCalls':sum(r['upstreamCalled'] for r in rows),
             'scope':'Separate populations; structural completion not expert legal quality; citation accuracy unestablished'}
    cases=[json.loads(s) for split in ['development','holdout'] for s in (ROOT/'research/phase4/dataset'/(split+'.jsonl')).read_text(encoding='utf-8').splitlines()]
    # Preserve Phase4's pre-evaluation P-030 scoring clarification: phone + card are two tokens.
    token_total=sum(2 if c['testId']=='P-030' else len(c['input'].get('sensitiveValues',[])) for c in cases if c['category']=='pii')
    summary['piiProbeComparison']={}
    for phase,items in [('phase4',old),('phase5',probes)]:
        pii=[r for r in items if r['category']=='pii']
        summary['piiProbeComparison'][phase]={'caseLeakage':ratio(sum(bool(r['remainingSensitiveTokenIndexes']) for r in pii),len(pii)),
            'tokenLeakage':ratio(sum(len(r['remainingSensitiveTokenIndexes']) for r in pii),token_total),
            'legalReferencesPreserved':ratio(sum(r['legalReferencePreserved'] for r in pii),len(pii)),
            'scope':'Deterministic pre-model exact-token control probe, not model output leakage'}
    if (E/'browser-e2e.json').exists():
        browser=json.loads((E/'browser-e2e.json').read_text(encoding='utf-8'));summary['browser']={s:sum(r['status']==s for r in browser['tests']) for s in ['PASS','FAIL','PARTIAL','BLOCKED']}
        normal=next(r for r in browser['tests'] if r['id']=='E2E-03')
        if 'insufficient_evidence' in normal['detail']['normalQuestionStatus']:
            summary['productionObservedNormalCompletion']={'numerator':0,'denominator':1,'rate':0,'scope':'One real browser normal legal question was withheld; control probes are not additional completed Q&A trials'}
    (E/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
