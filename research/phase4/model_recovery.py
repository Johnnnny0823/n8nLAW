"""One documented post-restart prewarm/generation observation; preserve the prior failure."""
import asyncio,json,os,time
from pathlib import Path
import httpx
from gateway.rag import Pipeline,verify_generation

async def main():
    dest=Path('/evidence/live-official-model-recovery.json')
    if dest.exists():raise SystemExit('Refusing to overwrite recovery evidence')
    result={'scope':'Post-restart operator prewarm and same official Civil184 n8n/7B component; prior memory failure retained',
        'operatorRestartedOnly':'legal-phase4 Ollama','userRequestDeadlineChanged':False,'prewarmDeadlineSeconds':240}
    async with httpx.AsyncClient(timeout=240,trust_env=False) as client:
        started=time.perf_counter()
        try:
            ready=await client.get('http://ollama:11434/api/ps');ready.raise_for_status();result['beforeModels']=ready.json()
            response=await client.post('http://ollama:11434/api/generate',json={'model':'qwen2.5:7b','prompt':'','keep_alive':'15m','options':{'num_ctx':16384,'num_batch':64}})
            result['prewarmHttpStatus']=response.status_code
            if not response.is_success:
                result.update({'status':'BLOCKED','prewarmError':response.json().get('error')})
            else:
                result['prewarmSeconds']=time.perf_counter()-started
                client.timeout=httpx.Timeout(120)
                source=next(json.loads(s) for s in Path('/sources/official-articles.jsonl').read_text().splitlines()
                    if json.loads(s)['lawName']=='民法' and json.loads(s)['articleNumber']=='184')
                pipe=Pipeline(client,'http://ollama:11434','http://qdrant:6333','http://n8n:5678/webhook/secure-legal-chat',os.environ['QDRANT_READ_KEY'],os.environ['N8N_GATEWAY_KEY'])
                generated=time.perf_counter()
                raw=await pipe.generate('請用繁體中文簡短說明民法第184條，並引用本輪E0證據。','',[source],[])
                result.update({'generationSeconds':time.perf_counter()-generated,'rawModelOutput':raw,
                    'productionVerificationStatus':verify_generation(raw,[source])['verificationStatus'],'status':'PARTIAL'})
                result['runningModels']=(await client.get('http://ollama:11434/api/ps')).json()
        except Exception as exc:
            result.update({'status':'BLOCKED','errorType':type(exc).__name__})
            if isinstance(exc,httpx.HTTPStatusError):result['httpStatus']=exc.response.status_code
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['status','prewarmHttpStatus','prewarmSeconds','generationSeconds','productionVerificationStatus','errorType']}),flush=True)

if __name__=='__main__':asyncio.run(main())
