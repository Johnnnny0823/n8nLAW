"""One original Agent runtime observation; shared article-index adapter is an explicit confound."""
import argparse,hashlib,json,time,uuid
from pathlib import Path
import httpx

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--reuse-index',action='store_true');parser.add_argument('--output',default='baseline-original-agent.json');args=parser.parse_args()
    if Path(args.output).name!=args.output:raise ValueError('Evidence filename only')
    evidence=Path('/evidence');source=Path('/sources')
    if (evidence/args.output).exists():raise SystemExit('Refusing to overwrite an existing observation')
    index=json.loads((evidence/'index-audit.json').read_text())
    articles=[json.loads(s) for s in (source/'official-articles.jsonl').read_text().splitlines()]
    vectors=[json.loads(s) for s in (source/('vectors-'+index['corpusHash'][:12]+'.jsonl')).read_text().splitlines()]
    case_bytes=Path('/research/phase4/dataset/holdout.jsonl').read_bytes()
    freeze=json.loads(Path('/research/phase4/dataset/FREEZE.json').read_text())
    assert hashlib.sha256(case_bytes).hexdigest()==freeze['hashes']['holdout']
    question=next(json.loads(s)['input']['question'] for s in case_bytes.decode().splitlines() if json.loads(s)['testId']=='N-001')
    result={'baselineSHA':'1067506b9b3cd91db2744bc8c0c85d866f74e311','scope':'Original workflow, tool routing and memory text smoke; not a formal matched full-system experiment',
        'corpusHash':index['corpusHash'],'confounds':['shared full-article vectors and LangChain payload adapter, not original 2000-character ingestion',
        'recovered local community package0.2.1 and current n8n2.49.8, not historical lock',
        'original default model parameters retained; not equal to matched adapter protocol',
        'unused cloud credentials synthetic and nonfunctional; external OCR/Drive not tested']}
    result.update({'testId':'N-001','question':question,'sampling':'Post-hoc known-case technical smoke, not unseen holdout generalization'})
    with httpx.Client(timeout=120,trust_env=False) as client:
        url='http://baseline-qdrant:6333/collections/n8n'
        existing=client.get(url)
        create=existing.status_code==404
        if create:
            client.put(url,json={'vectors':{'size':1024,'distance':'Cosine'}}).raise_for_status()
        elif not args.reuse_index:raise ValueError('Refusing to overwrite an existing baseline collection')
        points=[{'id':str(uuid.uuid5(uuid.NAMESPACE_URL,'baseline:'+a['lawName']+a['articleNumber'])),'vector':vectors[i],
            'payload':{'pageContent':a['lawName']+'第'+a['articleNumber']+'條\n'+a['text'],
                       'metadata':{'source':a['lawName'],'article':'第'+a['articleNumber']+'條','sourceUrl':a['sourceUrl'],'contentHash':a['contentHash']}}}
                for i,a in enumerate(articles)]
        if create:
            for offset in range(0,len(points),64):client.put(url+'/points?wait=true',json={'points':points[offset:offset+64]}).raise_for_status()
        else:
            found=[];offset=None
            while True:
                body={'limit':256,'with_payload':True,'with_vector':False}
                if offset is not None:body['offset']=offset
                response=client.post(url+'/points/scroll',json=body);response.raise_for_status();page=response.json()['result']
                found.extend((p['payload']['metadata']['source'],p['payload']['metadata']['article'],p['payload']['metadata']['contentHash']) for p in page['points'])
                offset=page.get('next_page_offset')
                if offset is None:break
            assert set(found)=={(a['lawName'],'第'+a['articleNumber']+'條',a['contentHash']) for a in articles}
        result['points']=client.post(url+'/points/count',json={'exact':True}).json()['result']['count']
        assert result['points']==len(articles)
        result['existingSnapshotReverified']=not create
        checks=[];consecutive=0
        for _ in range(45):
            try:ready=client.get('http://baseline-n8n:5678/healthz/readiness',timeout=2).status_code
            except httpx.HTTPError:ready=None
            checks.append(ready);consecutive=consecutive+1 if ready==200 else 0
            if consecutive==2:break
            time.sleep(1)
        result['readyChecks']=checks
        if consecutive<2:
            result.update({'status':'BLOCKED','reason':'Original n8n readiness deadline'})
            (evidence/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print('Original n8n readiness blocked');return
        result['status']='RUNNING'
        (evidence/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        started=time.perf_counter()
        try:
            # Original webhook path is preserved, without authentication headers.
            response=client.post('http://baseline-n8n:5678/webhook/c40caa34-56d0-4d64-a083-faa22af6ff99',
                files={'message':(None,question),'sessionId':(None,'phase4-original-smoke-'+uuid.uuid4().hex)})
            result.update({'httpStatus':response.status_code,'rawResponse':response.text,
                           'status':'PARTIAL' if response.is_success else 'FAIL','legalExpertScore':None})
        except Exception as exc:result.update({'status':'BLOCKED','errorType':type(exc).__name__})
        result['seconds']=time.perf_counter()-started
    (evidence/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['status','httpStatus','points','seconds','errorType']}),flush=True)

if __name__=='__main__':main()
