"""Run with docker compose exec gateway python /tmp/gateway_smoke.py.
Only invoke against the disposable synthetic corpus created by container_smoke.py.
"""
import asyncio
import json
import os

import httpx

from gateway.rag import Pipeline, SYSTEM, verify_generation


async def main():
    result={'scope':'live local n8n/Ollama/Qdrant on synthetic fixtures; not legal accuracy'}
    async with httpx.AsyncClient(timeout=105,trust_env=False) as client:
        url='http://n8n:5678/webhook/secure-legal-chat'
        r=await client.post(url,json={'messages':[]})
        result['unauthorized_webhook_status']=r.status_code
        key=os.environ['N8N_GATEWAY_KEY']
        read=os.environ['QDRANT_READ_KEY']
        r=await client.put('http://qdrant:6333/collections/unauthorized_write',
            headers={'api-key':read},json={'vectors':{'size':3,'distance':'Cosine'}})
        result['read_key_write_status']=r.status_code
        pipe=Pipeline(client,'http://ollama:11434','http://qdrant:6333',url,read,key)
        # Exact text query makes this a connectivity/retrieval test, not Recall@K measurement.
        evidence=await pipe.retrieve('民法 此為合成測試資料，僅供驗證系統連線與引用比對，不能作為法律依據。')
        result['valid_retrieval_count']=len(evidence)
        raw=await pipe.generate('請說明提供的民法第184條測試資料，只能說明它是合成測試。','',evidence,[])
        checked=verify_generation(raw,evidence,True)
        result['legal_response_status']=checked['verificationStatus']
        result['verified_citations']=len(checked['citations'])
        result['model']=pipe.chat_model
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__': asyncio.run(main())
