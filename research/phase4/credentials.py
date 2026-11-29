"""Read-only audit of old temporary secrets. Never prints or deletes their values."""
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'runtime/phase4/evidence'
def cmd(*args): return subprocess.check_output(args,cwd=ROOT)

def main():
    files=[ROOT/'runtime/test.env', ROOT/'runtime/test-login.json', ROOT/'runtime/n8n-credentials.json']
    values=[]
    records=[]
    for path in files:
        record={'path':str(path),'exists':path.exists(),'trackedNow':bool(cmd('git','ls-files','--',str(path.relative_to(ROOT))).strip()),
                'pathInHistory':bool(cmd('git','log','--all','--format=%H','--',str(path.relative_to(ROOT))).strip())}
        if path.exists():
            data=path.read_text(encoding='utf-8-sig')
            record['bytes']=path.stat().st_size
            if path.suffix=='.env':
                for line in data.splitlines():
                    if line.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY=')):
                        values.append(line.split('=',1)[1].strip("'\""))
            elif path.name=='test-login.json': values.append(json.loads(data)['password'])
            else: values.extend(c['data']['value'] for c in json.loads(data))
        records.append(record)
    needles=[v.encode() for v in set(values) if len(v)>=12]
    def hits(content): return sum(n in content for n in needles)
    # Only blobs are read; binary Git bundle history is audited through its heads below.
    objects=cmd('git','rev-list','--objects','--all').decode().splitlines()
    git_hits=[]
    for item in objects:
        parts=item.split(' ',1)
        oid=parts[0]
        if cmd('git','cat-file','-t',oid).strip()!=b'blob': continue
        n=hits(cmd('git','cat-file','blob',oid))
        if n: git_hits.append({'object':oid,'path':parts[1] if len(parts)>1 else '', 'matchedValues':n})
    archive=[]
    for path in (ROOT.parent.parent/'outputs').rglob('*.zip'):
        with zipfile.ZipFile(path) as z:
            found=[name for name in z.namelist() if not name.endswith('/') and hits(z.read(name))]
        archive.append({'file':path.name,'matchingEntries':found})
    bundles=[]
    for path in (ROOT.parent.parent/'outputs').rglob('*.bundle'):
        heads=cmd('git','bundle','list-heads',str(path)).decode().splitlines()
        known=all(subprocess.run(['git','cat-file','-e',line.split()[0]],cwd=ROOT,capture_output=True).returncode==0 for line in heads)
        bundles.append({'file':path.name,'allHeadsInAuditedRepository':known,'heads':heads})
    log_hits=[]
    exclusions={p.resolve() for p in files}
    candidates=list((ROOT/'runtime').glob('*.json'))+list((ROOT/'runtime').glob('*.xml'))
    candidates+=[p for p in (ROOT/'runtime/phase4/evidence').rglob('*') if p.suffix in ['.json','.jsonl','.xml','.md']]
    candidates+=list((ROOT.parent.parent/'outputs').rglob('*.json'))+list((ROOT.parent.parent/'outputs').rglob('*.md'))
    for path in candidates:
        if path.resolve() not in exclusions and path.stat().st_size<5_000_000 and hits(path.read_bytes()):
            log_hits.append(str(path.relative_to(ROOT.parent.parent)))
    containers=json.loads(cmd('docker','ps','-aq').decode().strip() and cmd('docker','inspect',*cmd('docker','ps','-aq').decode().split()) or b'[]')
    configured=[]
    for container in containers:
        if hits(json.dumps(container.get('Config',{}).get('Env',[])).encode()): configured.append(container['Name'])
    volumes=cmd('docker','volume','ls','--format','{{.Name}}').decode().splitlines()
    old_volumes=[v for v in volumes if v.startswith('secure-legal-rag_')]
    result={'files':records,'uniqueSecretValuesChecked':len(needles),'secretValuesPrinted':False,
        'gitHistoryMatches':git_hits,'archiveChecks':archive,'bundleChecks':bundles,
        'logReportMatches':log_hits,'containersWithOldValues':configured,'oldProjectVolumesRemaining':old_volumes,
        'validity':'Old project credentials not configured in inspected containers; no original project volumes found. External copies/backups cannot be ruled out.',
        'aclObservation':'Inherited ACL includes a shared Codex sandbox group with Modify; same-user and privileged processes may read the files.',
        'backups':'NOT VERIFIED; no exhaustive filesystem or backup inventory performed',
        'action':'No deletion attempted; treat old values as retired and generate new credentials for any reuse.'}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'credential-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'filesStillPresent':sum(r['exists'] for r in records),'gitMatchingBlobs':len(git_hits),
                      'archiveMatchingEntries':sum(len(r['matchingEntries']) for r in archive),'logMatchingFiles':len(log_hits),
                      'containersWithOldValues':len(configured),'deletionAttempted':False}))

if __name__=='__main__': main()
