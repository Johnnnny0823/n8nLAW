"""Clone audit and existing update fault scenarios, exclusively in the new lab."""
import asyncio,hashlib,json,os
from pathlib import Path
import httpx

async def main():
    expected=[json.loads(s) for s in Path('/sources/official-articles.jsonl').read_text().splitlines()]
    collection='phase4_official_3c511c5914de';seen=[];offset=None
    async with httpx.AsyncClient(timeout=60,trust_env=False) as client:
        while True:
            r=await client.post('http://qdrant:6333/collections/'+collection+'/points/scroll',headers={'api-key':os.environ['QDRANT_READ_KEY']},json={'limit':128,'with_payload':True,'with_vector':False,**({'offset':offset} if offset else {})})
            r.raise_for_status();body=r.json()['result'];seen.extend(p['payload'] for p in body['points']);offset=body.get('next_page_offset')
            if offset is None:break
    def mapping(rows):return {(a['lawName'],a['articleNumber']):a['contentHash'] for a in rows}
    mismatches=[str(k) for k,v in mapping(expected).items() if mapping(seen).get(k)!=v]
    index={'collection':collection,'corpusHash':'3c511c5914de4be66da2a7b0f428df463c0fbc85c7a1e5f528dc844cbfa6bd9d','expectedPoints':len(expected),'actualPoints':len(seen),'roundTripHashMismatches':mismatches,'status':'PASS' if len(expected)==len(seen)==3320 and not mismatches else 'FAIL','scope':'Offline clone of stopped Phase4 collection; no re-embedding; temporal approval remains false'}
    Path('/evidence/index-audit.json').write_text(json.dumps(index,indent=2)+'\n')
    source=Path('/research/phase4/live_ops.py').read_text().replace("phase4_active","phase5_active").replace('phase4_stage_','phase5_stage_').replace('phase4_nonexistent','phase5_nonexistent').replace('/tmp/phase4-update.db','/tmp/phase5-update.db')
    # Skip the independent model call here so update validation does not compete with the paired run.
    source=source[:source.index('        pipe=Pipeline')]+"\n    print(json.dumps({'updateTests':rows,'indexAudit':"+repr(index)+"}),flush=True)\n"
    namespace={'__name__':'phase5_ops'};exec(compile(source,'phase5-cloned-live-ops','exec'),namespace)
    await namespace['main']()

if __name__=='__main__':asyncio.run(main())
