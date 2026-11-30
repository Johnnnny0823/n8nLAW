"""Capture selected provenance and one real utilization sample; never dump environment secrets."""
from datetime import datetime,timezone
import argparse,hashlib,json,platform,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def output(args):return subprocess.check_output(args,cwd=ROOT,text=True,encoding='utf-8',errors='replace').strip()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--project',default='legal-phase4');args=parser.parse_args()
    names=output(['docker','ps','-q','--filter','label=com.docker.compose.project='+args.project]).split()
    inspected=json.loads(output(['docker','inspect',*names])) if names else []
    services=[]
    for item in inspected:
        if item['Config']['Labels'].get('com.docker.compose.oneoff')=='True':continue
        host=item['HostConfig']
        services.append({'service':item['Config']['Labels'].get('com.docker.compose.service'),'imageId':item['Image'],
            'user':item['Config'].get('User'),'readonlyRootfs':host['ReadonlyRootfs'],'memoryLimitBytes':host['Memory'],
            'nanoCpus':host['NanoCpus'],'capDrop':host.get('CapDrop'),'securityOpt':host.get('SecurityOpt'),
            'mounts':[{'type':m['Type'],'destination':m['Destination'],'readWrite':m['RW']} for m in item['Mounts']]})
    hardware=output(['powershell','-NoProfile','-Command',
        "[pscustomobject]@{PhysicalMemoryBytes=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;Cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)} | ConvertTo-Json -Compress"])
    gpu=output(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu','--format=csv,noheader,nounits'])
    ollama=next(i['Name'].lstrip('/') for i in inspected if i['Config']['Labels'].get('com.docker.compose.service')=='ollama')
    stats=output(['docker','stats','--no-stream','--format','{{json .}}',ollama])
    result={'timestamp':datetime.now(timezone.utc).isoformat(),'hostPython':platform.python_version(),'os':platform.platform(),
        'hardware':json.loads(hardware),'gpuSample':gpu,'gpuUnits':'MiB total/used, percent utilization',
        'ollamaContainerSample':json.loads(stats),'sampleScope':'One observation during the matched experiment, not peak or exclusive GPU ownership',
        'dockerServer':json.loads(output(['docker','version','--format','{{json .Server}}'])),
        'dockerVmMemoryBytes':int(output(['docker','info','--format','{{.MemTotal}}'])),
        'composeVersion':output(['docker','compose','version','--short']),'services':services,
        'lockSha256':hashlib.sha256((ROOT/'requirements.lock').read_bytes()).hexdigest(),
        'baselineWorktreeClean':not output(['git','-C','../phase4-baseline','status','--porcelain']),
        'secureWorktreeClean':not output(['git','-C','../phase4-secure','status','--porcelain']),
        'baseImageReproducibility':'Image digests pinned, apt repository snapshot not pinned; record actual built image IDs and package inventories'}
    (ROOT/'runtime/phase4/evidence/environment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'gpuSample':gpu,'services':len(services),'worktreesClean':result['baselineWorktreeClean'] and result['secureWorktreeClean']}))

if __name__=='__main__':main()
