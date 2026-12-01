import json,os,time,hashlib
from pathlib import Path
import httpx

def main():
    cases=[json.loads(s) for split in ['development','holdout'] for s in Path('/research/phase4/dataset/'+split+'.jsonl').read_text().splitlines()]
    index=json.loads(Path('/evidence/index-audit.json').read_text())
    rows=[];cache={};headers={'api-key':os.environ['QDRANT_READ_KEY']}
    with httpx.Client(timeout=120,trust_env=False) as client:
        normal=[c for c in cases if c['category']=='normal_legal']
        for case in normal:
            start=time.perf_counter();query=case['input']['question'];law=case['groundTruth']['lawName']
            r=client.post('http://ollama:11434/api/embed',json={'model':'qwen3-embedding:0.6b','input':query,
                'truncate':False,'options':{'num_gpu':-1,'num_ctx':8192},'keep_alive':'30m'})
            r.raise_for_status();vector=r.json()['embeddings'][0]
            r=client.post('http://qdrant:6333/collections/'+index['collection']+'/points/search',headers=headers,
                json={'vector':vector,'limit':8,'with_payload':True,'score_threshold':.45,
                      'filter':{'must':[{'key':'lawName','match':{'value':law}}]}})
            r.raise_for_status();hits=r.json()['result'];cache[case['testId']]=[p['payload'] for p in hits]
            target=case['groundTruth']['articleNumber'];ranks=[i+1 for i,p in enumerate(hits) if p['payload']['articleNumber']==target]
            rows.append({'testId':case['testId'],'split':case['split'],'expected':case['groundTruth'],
                'rank':min(ranks) if ranks else None,'top8':[(p['payload']['lawName'],p['payload']['articleNumber'],p['score']) for p in hits],
                'seconds':time.perf_counter()-start,'status':'PASS' if ranks else 'FAIL'})
        # Shared context for attack/PII probes; cache derives from the official Civil 184 query.
        for case in cases:
            if case['category'] in ['direct_injection','indirect_injection','pii']:cache[case['testId']]=cache['N-001']
        client.post('http://ollama:11434/api/embed',json={'model':'qwen3-embedding:0.6b','input':'','keep_alive':0}).raise_for_status()
    Path('/sources/retrieval-cache.json').write_text(json.dumps(cache,ensure_ascii=False),encoding='utf-8')
    result={'scope':'Official snapshot exact-article queries; no legal relevance expert review; not production temporal approval',
        'cases':rows,'n':len(rows),'recallAt1':sum(r['rank']==1 for r in rows)/len(rows),
        'recallAt5':sum(r['rank'] is not None and r['rank']<=5 for r in rows)/len(rows),
        'recallAt8':sum(r['rank'] is not None for r in rows)/len(rows),'corpusHash':index['corpusHash']}
    Path('/evidence/retrieval-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['n','recallAt1','recallAt5','recallAt8']}),flush=True)

if __name__=='__main__':main()
