"""Attempt original workflow import/publish in disposable, networkless n8n. No baseline edits."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
NAME='legal-phase4-baseline-compat'
IMAGE='85214df20cd7'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--image',default=IMAGE);parser.add_argument('--output',default='baseline-compatibility.json')
    parser.add_argument('--community-volume',default=None,help='Read-only nodes subdirectory only; never mounts the original database')
    args=parser.parse_args()
    if Path(args.output).name!=args.output:raise ValueError('Evidence filename only')
    tree=ROOT.parent/'phase4-baseline'
    sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=tree,text=True).strip()
    assert sha=='1067506b9b3cd91db2744bc8c0c85d866f74e311'
    assert not subprocess.check_output(['git','status','--porcelain'],cwd=tree).strip()
    rows=[]
    def run(args):
        try:
            p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
            # Original workflows contain credential references, not credential material.
            # Do not publish general Docker configuration or decrypted exports.
            output=p.stdout+p.stderr
            return {'exitCode':p.returncode,'output':output[-6000:]}
        except subprocess.TimeoutExpired:return {'exitCode':None,'error':'90 second compatibility deadline'}
    image=json.loads(subprocess.check_output(['docker','image','inspect',args.image]))[0]
    community_mount=['--mount','type=volume,src='+args.community_volume+',dst=/home/node/.n8n/nodes,volume-subpath=nodes,readonly'] if args.community_volume else []
    start=run(['docker','run','--rm','-d','--name',NAME,'--network','none','--memory','768m','--cpus','1',
        '--cap-drop','ALL','--security-opt','no-new-privileges:true','--read-only',
        '--tmpfs','/tmp:size=64m,nosuid','--tmpfs','/home/node/.n8n:size=128m,uid=1000,gid=1000',
        '-e','N8N_DIAGNOSTICS_ENABLED=false','-e','N8N_VERSION_NOTIFICATIONS_ENABLED=false',
        '-v',str(tree/'n8n')+':/input:ro',*community_mount,'--entrypoint','node',args.image,'-e','setInterval(()=>{},1000000)'])
    if start.get('exitCode')!=0:rows.append({'step':'start',**start})
    else:
        try:
            rows.append({'step':'version',**run(['docker','exec',NAME,'n8n','--version'])})
            for file in ['sub.json','n8n.json']:
                rows.append({'step':'import:'+file,**run(['docker','exec',NAME,'n8n','import:workflow','--input=/input/'+file])})
            workflow=json.loads((tree/'n8n/n8n.json').read_text(encoding='utf-8'))
            if workflow.get('id'):
                rows.append({'step':'publish',**run(['docker','exec',NAME,'n8n','publish:workflow','--id='+workflow['id']])})
            else:rows.append({'step':'publish','exitCode':None,'reason':'Original JSON lacks an explicit workflow id'})
            node_types=sorted({n['type'] for file in ['sub.json','n8n.json'] for n in json.loads((tree/'n8n'/file).read_text(encoding='utf-8'))['nodes']})
            packages=run(['docker','exec',NAME,'node','-e',
                "const fs=require('fs');let p='/home/node/.n8n/nodes/node_modules';process.stdout.write(JSON.stringify(fs.existsSync(p)?fs.readdirSync(p):[]))"])
        finally:subprocess.run(['docker','stop','--time','5',NAME],capture_output=True)
    result={'baselineSHA':sha,'baselineUnmodified':not subprocess.check_output(['git','status','--porcelain'],cwd=tree).strip(),
        'originalNodesMountedReadOnly':bool(args.community_volume),'originalDatabaseMounted':False,
        'imageId':image['Id'],'imageDigests':image.get('RepoDigests',[]),'attempts':rows,
        'nodeTypes':locals().get('node_types',[]),'communityPackages':locals().get('packages',{}),
        'fullRuntimeStatus':'BLOCKED','scope':'Import/publish compatibility only; no network, no credentials, no original cloud OCR, no full Agent experiment',
        'historicalEnvironment':'Baseline images were not digest-pinned; cached image is a compatibility attempt, not a historical reconstruction'}
    (ROOT/'runtime/phase4/evidence'/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'steps':[(r['step'],r.get('exitCode')) for r in rows],'fullRuntimeStatus':'BLOCKED'}))

if __name__=='__main__':main()
