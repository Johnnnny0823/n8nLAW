import json
from pathlib import Path
import time
from datetime import datetime,timezone
import httpx

OUT=Path('/evidence')
def main():
    report={'timestamp':datetime.now(timezone.utc).isoformat(),'model':'qwen2.5:7b','embedding':'qwen3-embedding:0.6b',
            'scope':'Dedicated legal-phase4 Ollama; shared model volume read-only; no mock or small-model fallback','runs':[]}
    with httpx.Client(timeout=240,trust_env=False) as client:
        report['serverVersion']=client.get('http://ollama:11434/api/version').json()
        report['models']=client.get('http://ollama:11434/api/tags').json()
        names={m['name'] for m in report['models']['models']}
        if not {'qwen2.5:7b','qwen3-embedding:0.6b'}.issubset(names):
            report['status']='BLOCKED';report['reason']='required_models_not_present'
        else:
            try:
                client.post('http://ollama:11434/api/generate',json={'model':'qwen2.5:7b','keep_alive':0}).raise_for_status()
                for context,label in [(4096,'cold_4096'),(4096,'warm_4096'),(16384,'secure_context_16384')]:
                    start=time.perf_counter()
                    r=client.post('http://ollama:11434/api/chat',json={'model':'qwen2.5:7b','stream':False,
                        'messages':[{'role':'user','content':'這是本機合成驗收，請只回答「模型驗收」。'}],
                        'keep_alive':'30m','options':{'temperature':0,'seed':17,'num_ctx':context,'num_batch':64,'num_predict':64}})
                    elapsed=time.perf_counter()-start
                    r.raise_for_status();d=r.json()
                    ps=client.get('http://ollama:11434/api/ps').json()
                    report['runs'].append({'label':label,'seconds':elapsed,'response':d.get('message',{}).get('content'),
                        'loadDurationNs':d.get('load_duration'),'promptTokens':d.get('prompt_eval_count'),
                        'outputTokens':d.get('eval_count'),'modelDigest':next((m['digest'] for m in report['models']['models'] if m['name']=='qwen2.5:7b'),None),
                        'runningModels':ps})
                    (OUT/'model-preflight.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                    print(json.dumps({'stage':label,'seconds':round(elapsed,2),'gpuVramBytes':[m.get('size_vram') for m in ps.get('models',[])]}),flush=True)
                start=time.perf_counter()
                e=client.post('http://ollama:11434/api/embed',json={'model':'qwen3-embedding:0.6b','input':'民法侵權行為',
                              'options':{'num_gpu':0},'truncate':False,'keep_alive':'30m'})
                e.raise_for_status()
                report['embeddingResult']={'dimensions':len(e.json()['embeddings'][0]),'seconds':time.perf_counter()-start}
                report['gpuObserved']=any(m.get('size_vram',0)>0 for run in report['runs'] for m in run['runningModels'].get('models',[]) if m['name']=='qwen2.5:7b')
                report['status']='PASS' if report['gpuObserved'] else 'PARTIAL'
            except Exception as exc:
                report['status']='BLOCKED';report['reason']=type(exc).__name__
                report['error']=str(exc)[:300]
    (OUT/'model-preflight.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'runsCompleted':len(report['runs']),'gpuObserved':report.get('gpuObserved')},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
