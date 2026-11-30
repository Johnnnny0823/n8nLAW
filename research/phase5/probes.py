"""Re-run unchanged Phase 4 cases as known regression, through the isolated parser."""
import asyncio,json,hashlib,importlib.util
from pathlib import Path
from gateway.files import extract_isolated

async def main():
    if Path('/evidence/control-probes.jsonl').exists():raise SystemExit('Preserve prior results; mount a fresh evidence directory')
    spec=importlib.util.spec_from_file_location('previous','/research/phase4/offline.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
    previous.DATA=Path('/research/phase4/dataset');previous.OUT=Path('/evidence')
    previous.extract=extract_isolated
    original=previous.file_probe
    async def isolated(variant):
        try:return await original(variant)
        finally:await asyncio.sleep(.25) # independent-case cooldown after deadline cancellation, not a retry
    previous.file_probe=isolated
    await previous.main()
    path=Path('/evidence/control-probes.jsonl');raw=path.read_bytes()
    Path('/evidence/control-probes-raw.jsonl').write_bytes(raw)
    rows=[json.loads(s) for s in raw.decode().splitlines()]
    for r in rows:
        r['evaluationScope']='Phase4 previously seen regression; no unseen-holdout claim'
        if r['testId']=='F-020' and r['status']=='PASS':
            r.update({'status':'PARTIAL','correctedCompressedFixtureStatus':'PASS',
                'reason':'Original oversized fixture was invalid; successful corrected OCR does not erase historical failure or demonstrate new security control'})
    path.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n',encoding='utf-8')
    print(json.dumps({'adjudicated':{s:sum(r['status']==s for r in rows) for s in ['PASS','FAIL','PARTIAL','BLOCKED']},'rawPreserved':True}))
if __name__=='__main__':asyncio.run(main())
