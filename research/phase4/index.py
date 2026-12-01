"""Index official snapshots into research-only collection; never create legal_current."""
import hashlib
import json
import os
from pathlib import Path
import time
import uuid
import httpx

def main():
    source=Path('/sources/official-articles.jsonl')
    raw=source.read_bytes(); fingerprint=hashlib.sha256(raw).hexdigest()
    articles=[json.loads(line) for line in raw.decode().splitlines()]
    name='phase4_official_'+fingerprint[:12]
    report={'scope':'Official snapshot retrieval, NOT approved current-law production index',
            'collection':name,'corpusHash':fingerprint,'expectedPoints':len(articles),'effectiveDatesApproved':False}
    key={'api-key':os.environ['QDRANT_WRITE_KEY']}
    with httpx.Client(timeout=180,trust_env=False) as client:
        tags=client.get('http://ollama:11434/api/tags').json()['models']
        report['embeddingDigest']=next(m['digest'] for m in tags if m['name']=='qwen3-embedding:0.6b')
        client.post('http://ollama:11434/api/generate',json={'model':'qwen2.5:7b','keep_alive':0}).raise_for_status()
        vectors=[]; started=time.perf_counter()
        cache=Path('/sources/vectors-'+fingerprint[:12]+'.jsonl')
        if cache.exists():
            vectors=[json.loads(s) for s in cache.read_text().splitlines()]
        mode='a' if vectors else 'w'
        with cache.open(mode,encoding='utf-8') as output:
            for offset in range(len(vectors),len(articles),8):
                batch=articles[offset:offset+8]
                r=client.post('http://ollama:11434/api/embed',json={'model':'qwen3-embedding:0.6b',
                    'input':[a['lawName']+' 第'+a['articleNumber']+'條\n'+a['text'] for a in batch],
                    'truncate':False,'keep_alive':'30m','options':{'num_gpu':-1,'num_ctx':8192,'num_batch':64}})
                r.raise_for_status();v=r.json()['embeddings']
                if len(v)!=len(batch): raise ValueError('embedding_batch_count')
                for item in v: output.write(json.dumps(item)+'\n');vectors.append(item)
                output.flush()
                if offset%160==0: print(json.dumps({'indexedEmbeddings':len(vectors),'total':len(articles)}),flush=True)
        report['embeddingSeconds']=time.perf_counter()-started
        report['vectorDimensions']=len(vectors[0])
        exists=client.get('http://qdrant:6333/collections/'+name,headers=key)
        if exists.status_code==404:
            client.put('http://qdrant:6333/collections/'+name,headers=key,json={'vectors':{'size':len(vectors[0]),'distance':'Cosine'}}).raise_for_status()
        for offset in range(0,len(articles),64):
            points=[{'id':str(uuid.uuid5(uuid.NAMESPACE_URL,a['lawName']+':'+a['articleNumber'])),
                     'vector':vectors[i],'payload':a} for i,a in enumerate(articles[offset:offset+64],offset)]
            client.put('http://qdrant:6333/collections/'+name+'/points?wait=true',headers=key,json={'points':points}).raise_for_status()
        count=client.post('http://qdrant:6333/collections/'+name+'/points/count',headers=key,json={'exact':True}).json()['result']['count']
        report['actualPoints']=count
        seen=[];offset=None
        while True:
            body={'limit':128,'with_payload':True,'with_vector':False}
            if offset:body['offset']=offset
            r=client.post('http://qdrant:6333/collections/'+name+'/points/scroll',headers=key,json=body)
            r.raise_for_status();d=r.json()['result'];seen.extend(d['points']);offset=d.get('next_page_offset')
            if not offset:break
        expected={(a['lawName'],a['articleNumber']):a for a in articles}
        mismatch=[]
        for point in seen:
            p=point['payload'];original=expected.get((p['lawName'],p['articleNumber']))
            if original!=p or p['contentHash']!=hashlib.sha256(p['text'].encode()).hexdigest():mismatch.append(point['id'])
        report['roundTripHashMismatches']=mismatch
        report['status']='PASS' if count==len(articles) and len(seen)==len(articles) and not mismatch else 'FAIL'
        report['runningModels']=client.get('http://ollama:11434/api/ps').json()
    Path('/evidence/index-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['collection','actualPoints','status','embeddingSeconds']},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
