"""Two real sequential embedding/7B cycles; explicit prewarm is not end-user latency."""
import json,os,time
from pathlib import Path
import httpx

def main():
    dest=Path('/evidence/resource-cycles.json')
    if dest.exists():raise SystemExit('Preserve previous resource cycle evidence')
    rows=[]
    with httpx.Client(timeout=240,trust_env=False) as client:
        for cycle in range(2):
            row={'cycle':cycle,'model':'qwen2.5:7b','embedding':'qwen3-embedding:0.6b','status':'RUNNING'}
            try:
                start=time.perf_counter()
                r=client.post('http://ollama:11434/api/embed',json={'model':'qwen3-embedding:0.6b','input':'民法第184條侵權行為','truncate':False,'keep_alive':0,'options':{'num_gpu':0}})
                r.raise_for_status();row['embeddingSeconds']=time.perf_counter()-start;row['embeddingDimensions']=len(r.json()['embeddings'][0])
                start=time.perf_counter()
                r=client.post('http://ollama:11434/api/generate',json={'model':'qwen2.5:7b','prompt':'','keep_alive':'15m','options':{'num_ctx':16384,'num_batch':64}})
                r.raise_for_status();row['prewarmSeconds']=time.perf_counter()-start
                start=time.perf_counter()
                r=client.post('http://n8n:5678/webhook/secure-legal-chat',headers={'X-Gateway-Key':os.environ['N8N_GATEWAY_KEY']},json={'model':'qwen2.5:7b','messages':[{'role':'system','content':'Only output JSON with answer and citations. This is a synthetic component health test, not legal advice.'},{'role':'user','content':'Return {"answer":"synthetic OK","citations":[]}'}]})
                row['n8nHttpStatus']=r.status_code;r.raise_for_status();body=r.json();row['n8nSeconds']=time.perf_counter()-start;row['rawModelOutput']=body.get('message',{}).get('content');row['runningModels']=client.get('http://ollama:11434/api/ps').json()
                row['status']='PASS' if row['rawModelOutput'] and row['embeddingDimensions']==1024 and len(row['runningModels']['models'])<=1 else 'FAIL'
            except Exception as exc:row.update({'status':'BLOCKED','errorType':type(exc).__name__})
            rows.append(row);dest.write_text(json.dumps({'cycles':rows,'scope':'Explicit prewarm outside user request timeout; short synthetic n8n component calls only, not approved legal Q&A or sustained multi-user load'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({k:v for k,v in row.items() if k not in ['rawModelOutput','runningModels']}),flush=True)
if __name__=='__main__':main()
