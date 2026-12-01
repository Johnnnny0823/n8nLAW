"""Synthetic URL credentials for original Agent smoke; cloud placeholders cannot authenticate."""
import json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def main():
    tree=ROOT.parent/'phase4-baseline';records={}
    for file in ['n8n.json','sub.json']:
        workflow=json.loads((tree/'n8n'/file).read_text(encoding='utf-8'))
        for node in workflow['nodes']:
            for kind,reference in node.get('credentials',{}).items():
                if kind=='ollamaApi':data={'baseUrl':'http://ollama:11434','apiKey':''}
                elif kind=='qdrantApi':data={'qdrantUrl':'http://baseline-qdrant:6333','apiKey':''}
                else:data={'apiKey':'phase4-unused-not-a-real-key','clientId':'phase4-unused','clientSecret':'phase4-unused'}
                records[reference['id']]={'id':reference['id'],'name':reference['name'],'type':kind,'data':data}
    destination=ROOT/'runtime/phase4/config/baseline-credentials.json'
    if destination.exists():raise SystemExit('Refusing to overwrite baseline smoke configuration')
    destination.write_text(json.dumps(list(records.values())),encoding='utf-8')
    script="import pathlib,json,hashlib; p=pathlib.Path('/original/nodes/node_modules/n8n-nodes-qdrant/package.json'); b=p.read_bytes(); d=json.loads(b); print(json.dumps({'name':d['name'],'version':d['version'],'packageJsonSha256':hashlib.sha256(b).hexdigest(),'originalDatabaseOpened':False,'originalVolumeReadOnly':True}))"
    raw=subprocess.check_output(['docker','run','--rm','--network','none','--user','1000:1000','--read-only','--cap-drop','ALL',
        '--security-opt','no-new-privileges:true','--memory','128m','--cpus','0.5',
        '--mount','type=volume,src=n8n_data,dst=/original,readonly','--entrypoint','python','legal-phase4-gateway:ee079c5','-c',script],text=True)
    evidence={'recoveredPackage':json.loads(raw),'realInternalServices':['ollamaApi','qdrantApi'],
        'nonfunctionalUnusedCredentials':[r['type'] for r in records.values() if r['type'] not in ['ollamaApi','qdrantApi']],
        'scope':'Text-only original Agent smoke; cloud OCR/Drive remain unaccepted; no original credential/database read'}
    (ROOT/'runtime/phase4/evidence/baseline-local-package.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    print('Prepared synthetic URL/unused-cloud credentials; recovered package version',evidence['recoveredPackage']['version'])

if __name__=='__main__':main()
