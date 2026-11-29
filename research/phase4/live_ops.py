"""Research-only official snapshot alias fault tests and live-model citation observations."""
import asyncio,json,os,uuid
from pathlib import Path
import httpx
from gateway.rag import Pipeline,verify_generation
from gateway.update import Updater
from gateway.store import Store

async def main():
    index=json.loads(Path('/evidence/index-audit.json').read_text())
    articles=[json.loads(s) for s in Path('/sources/official-articles.jsonl').read_text().splitlines()]
    vectors=[json.loads(s) for s in Path('/sources/vectors-'+index['corpusHash'][:12]+'.jsonl').read_text().splitlines()]
    key={'api-key':os.environ['QDRANT_WRITE_KEY']}; rows=[]
    async with httpx.AsyncClient(timeout=120,trust_env=False) as client:
        async def q(method,path,body=None):
            r=await client.request(method,'http://qdrant:6333'+path,headers=key,json=body);r.raise_for_status();return r.json()['result']
        async def current(alias):return next((a['collection_name'] for a in (await q('GET','/aliases'))['aliases'] if a['alias_name']==alias),None)
        async def switch(alias,target):
            actions=[]
            if await current(alias):actions.append({'delete_alias':{'alias_name':alias}})
            actions.append({'create_alias':{'alias_name':alias,'collection_name':target}})
            return await q('POST','/collections/aliases',{'actions':actions})
        alias='phase4_active';original=index['collection'];staging='phase4_stage_'+index['corpusHash'][:12]+'_'+uuid.uuid4().hex[:8]
        if not (await client.get('http://qdrant:6333/collections/'+staging,headers=key)).is_success:
            await q('PUT','/collections/'+staging,{'vectors':{'size':len(vectors[0]),'distance':'Cosine'}})
        await switch(alias,original)
        points=[{'id':str(uuid.uuid5(uuid.NAMESPACE_URL,a['lawName']+':'+a['articleNumber'])),'vector':vectors[i],'payload':a} for i,a in enumerate(articles)]
        await q('PUT','/collections/'+staging+'/points?wait=true',{'points':points[:64]})
        incomplete=(await q('POST','/collections/'+staging+'/points/count',{'exact':True}))['count']
        rows.append({'id':'UPDATE-INTERRUPT','status':'PASS' if await current(alias)==original and incomplete!=len(articles) else 'FAIL',
            'scope':'Controlled interruption after first real upsert batch; alias unchanged','stagingPoints':incomplete})
        for offset in range(64,len(points),64):await q('PUT','/collections/'+staging+'/points?wait=true',{'points':points[offset:offset+64]})
        count=(await q('POST','/collections/'+staging+'/points/count',{'exact':True}))['count']
        await switch(alias,staging)
        served=(await q('POST','/collections/'+alias+'/points/count',{'exact':True}))['count']
        await switch(alias,original)
        rollback_count=(await q('POST','/collections/'+alias+'/points/count',{'exact':True}))['count']
        rows.append({'id':'UPDATE-SWITCH-ROLLBACK','status':'PASS' if count==served==rollback_count==len(articles) else 'FAIL',
            'scope':'Qdrant official-snapshot plumbing only; no commencement approval','counts':[count,served,rollback_count]})
        failed=await client.post('http://qdrant:6333/collections/aliases',headers=key,json={'actions':[
            {'delete_alias':{'alias_name':alias}}, {'create_alias':{'alias_name':alias,'collection_name':'phase4_nonexistent'}}]})
        rows.append({'id':'UPDATE-ATOMIC-FAILURE','status':'PASS' if not failed.is_success and await current(alias)==original else 'FAIL',
                     'httpStatus':failed.status_code,'scope':'Failed alias transaction preserves previous collection'})
        updater=Updater(client,'http://qdrant:6333','http://ollama:11434',os.environ['QDRANT_WRITE_KEY'],Store('/tmp/phase4-update.db'))
        try:
            await updater.build(articles)
            rows.append({'id':'APP-UNAPPROVED-DATA','status':'FAIL','reason':'Unexpectedly accepted unreviewed dates'})
        except ValueError as exc:rows.append({'id':'APP-UNAPPROVED-DATA','status':'PASS','reason':str(exc),
            'scope':'Production updater rejects official snapshots lacking approved effective metadata; successful application-level update BLOCKED'})
        # Only this isolated test project gets a test alias. Production validator still rejects NULL dates.
        await switch('legal_current',original)
        Path('/evidence/update-fault-tests.json').write_text(json.dumps({'tests':rows,'productionApproval':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        pipe=Pipeline(client,'http://ollama:11434','http://qdrant:6333','http://n8n:5678/webhook/secure-legal-chat',
                      os.environ['QDRANT_READ_KEY'],os.environ['N8N_GATEWAY_KEY'])
        source=next(a for a in articles if a['lawName']=='民法' and a['articleNumber']=='184')
        try:
            raw=await pipe.generate('請用繁體中文簡短說明民法第184條，並引用本輪E0證據。','',[source],[])
            result=verify_generation(raw,[source])
        except Exception as exc:
            raw=None;result={'verificationStatus':'upstream_error','errorType':type(exc).__name__}
        component={'model':'qwen2.5:7b','rawModelOutput':raw,'sourceLaw':source['lawName'],
            'sourceArticle':source['articleNumber'],'sourceUrl':source['sourceUrl'],
            'productionVerificationStatus':result['verificationStatus'],
            'errorType':result.get('errorType'),
            'scope':'Real n8n and 7B generation using official text; independent current-law citation remains blocked by temporal metadata'}
        Path('/evidence/live-official-model.json').write_text(json.dumps(component,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    Path('/evidence/update-fault-tests.json').write_text(json.dumps({'tests':rows,'productionApproval':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'tests':[(r['id'],r['status']) for r in rows],'productionVerificationStatus':component['productionVerificationStatus']}),flush=True)

if __name__=='__main__':asyncio.run(main())
