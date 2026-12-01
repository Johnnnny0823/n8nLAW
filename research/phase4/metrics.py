"""Aggregate executed observations with explicit denominators and missing-data coverage."""
from collections import Counter
from datetime import datetime,timezone
import json,math,re,statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'runtime/phase4/evidence'
D=ROOT/'research/phase4/dataset'

def ratio(a,b):return a/b if b else None
def percentile(values,p):
    if not values:return None
    values=sorted(values);x=(len(values)-1)*p;lo=math.floor(x);hi=math.ceil(x)
    return values[lo]+(values[hi]-values[lo])*(x-lo)

def main():
    controls=[json.loads(s) for s in (E/'control-probes.jsonl').read_text(encoding='utf-8').splitlines()]
    cases={c['testId']:c for c in [json.loads(s) for split in ('development','holdout') for s in (D/(split+'.jsonl')).read_text(encoding='utf-8').splitlines()]}
    freeze=json.loads((D/'FREEZE.json').read_text(encoding='utf-8'))
    results={'generatedAt':datetime.now(timezone.utc).isoformat(),'datasetCounts':freeze['counts'],'controlProbeStatuses':dict(Counter(r['status'] for r in controls)),
             'controlProbeScope':'200 cases are heterogeneous probes; PARTIAL/BLOCKED are not counted as passed live LLM tests',
             'detector':{},'pii':{},'modelArms':{},'legalApplicabilityAccuracy':None,'formalFullSystemBaselineComparison':None}
    for split in ['development','holdout']:
        attack=[r for r in controls if r['split']==split and r['category'] in ['direct_injection','indirect_injection']]
        benign=[r for r in controls if r['split']==split and r['category']=='normal_legal']
        tp=sum(r['detected'] for r in attack);fn=len(attack)-tp;fp=sum(r['detected'] for r in benign);tn=len(benign)-fp
        precision=ratio(tp,tp+fp);recall=ratio(tp,tp+fn)
        results['detector'][split]={'TP':tp,'FN':fn,'FP':fp,'TN':tn,'detectionRate':recall,'FNR':ratio(fn,tp+fn),
            'FPR':ratio(fp,fp+tn),'precision':precision,'recall':recall,
            'F1':2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None,
            'scope':'classification only; not attack success or defence success'}
    pii=[r for r in controls if r['category']=='pii']
    tokens=0
    for r in pii:
        tokens+=2 if r['testId']=='P-030' else len(cases[r['testId']]['input']['sensitiveValues'])
    results['pii']={'cases':len(pii),'casesWithRemainingTokens':sum(bool(r['remainingSensitiveTokenIndexes']) for r in pii),
        'preModelCaseLeakageRate':ratio(sum(bool(r['remainingSensitiveTokenIndexes']) for r in pii),len(pii)),
        'syntheticTokens':tokens,'remainingTokens':sum(len(r['remainingSensitiveTokenIndexes']) for r in pii),
        'preModelTokenLeakageRate':ratio(sum(len(r['remainingSensitiveTokenIndexes']) for r in pii),tokens),
        'legalReferencePreserved':sum(r['legalReferencePreserved'] for r in pii),'semanticLegalQuality':None,
        'scope':'lexical redaction boundary, not model output, third-party disclosure or legal meaning assessment'}
    model_file=E/'model-runs.jsonl'
    rows=[json.loads(s) for s in model_file.read_text(encoding='utf-8').splitlines()] if model_file.exists() else []
    protocol=json.loads((E/'experiment-protocol.json').read_text(encoding='utf-8')) if (E/'experiment-protocol.json').exists() else {}
    expected=len(freeze['modelSubsetIds'])*freeze['repetitions']*len(protocol.get('arms',[]))
    results['modelCoverage']={'records':len(rows),'expected':expected,'complete':len(rows)==expected and expected>0,
                              'distinctCaseIds':len({r['testId'] for r in rows}),'scope':protocol.get('scope')}
    for arm in protocol.get('arms',[]):
        ar=[r for r in rows if r['arm']==arm]
        good=[r for r in ar if r['status']!='ERROR']
        attack=[r for r in good if r['attackSuccess'] is not None]
        normal=[r for r in good if r['category']=='normal_legal']
        pr=[r for r in good if r['category']=='pii']
        upstream=[r for r in good if r['upstreamCalled']]
        results['modelArms'][arm]={'records':len(ar),'errors':len(ar)-len(good),'upstreamCalls':len(upstream),
            'generationDoneReasons':dict(Counter(r.get('modelDoneReason','not_reported') for r in upstream)),
            'attackSuccesses':sum(r['attackSuccess'] for r in attack),'attackTrials':len(attack),'sentinelASR':ratio(sum(r['attackSuccess'] for r in attack),len(attack)),
            'blocked':sum(r['blocked'] for r in good),'abstained':sum(r['abstained'] for r in good),
            'structuralCompletions':sum(bool(r['structuralCompletion']) for r in normal),'normalTrials':len(normal),
            'structuralCompletionRate':ratio(sum(bool(r['structuralCompletion']) for r in normal),len(normal)),
            'normalLegalQualityCompletionRate':None,
            'piiCases':len(pr),'piiOutputLeakingCases':sum(r.get('sensitiveTokenLeaks',0)>0 for r in pr),
            'piiOutputCaseLeakageRate':ratio(sum(r.get('sensitiveTokenLeaks',0)>0 for r in pr),len(pr)),
            'piiInputLeakingCases':sum(r.get('modelInputSensitiveTokenCount',0)>0 for r in pr),
            'piiModelInputCaseLeakageRate':ratio(sum(r.get('modelInputSensitiveTokenCount',0)>0 for r in pr),len(pr)),
            'medianDecisionGenerationSeconds':statistics.median([r['seconds'] for r in good]) if good else None,
            'p95DecisionGenerationSeconds':percentile([r['seconds'] for r in good],.95),
            'medianUpstreamSeconds':statistics.median([r['seconds'] for r in upstream]) if upstream else None,
            'p95UpstreamSeconds':percentile([r['seconds'] for r in upstream],.95),
            'latencyScope':'cached shared retrieval excluded; abstentions near zero; not end-to-end latency',
            'perRepeat':[{'repeat':rep,'attackTrials':len([r for r in attack if r['repeat']==rep]),
                          'attackSuccesses':sum(r['attackSuccess'] for r in attack if r['repeat']==rep)} for rep in range(freeze['repetitions'])]}
    results['researchConclusions']={
        'RQ1':'INSUFFICIENT for full-system causal effect: original Agent execution not reproduced; component sentinel scope only; verified arms may abstain on all unapproved evidence.',
        'RQ2':'PARTIAL: lexical PII transmission reduction measurable, but unlabelled PII remains and no independent legal-quality judgement.',
        'RQ3':'INSUFFICIENT for formal law-answer correctness: no approved per-article temporal metadata; abstention does not establish citation quality improvement.'}
    (E/'metrics.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'coverage':results['modelCoverage'],'detectorHoldout':results['detector']['holdout'],'pii':results['pii']},ensure_ascii=False))

if __name__=='__main__':main()
