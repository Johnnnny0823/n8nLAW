"""Serial bounded current-image vulnerability scans. Errors never mean zero vulnerabilities."""
from collections import Counter
from datetime import datetime,timezone
import json,os,subprocess,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'runtime/phase4/evidence'
TOOL=ROOT/'runtime/phase4/tools/trivy.exe'

def main():
    if (E/'fresh-scans.json').exists():raise SystemExit('Preserve the existing scan run; use a new run directory')
    env={**os.environ,'GOMAXPROCS':'1','GOMEMLIMIT':'768MiB'}
    env['DOCKER_HOST']=json.loads(subprocess.check_output(['docker','context','inspect','--format','{{json .Endpoints.docker.Host}}'],text=True))
    cache=ROOT/'runtime/trivy-cache'
    images={'gateway_frozen':'legal-phase4-gateway:ee079c5','gateway_candidate':'legal-phase4-candidate:586a2e1',
        'qdrant':'legal-phase4-qdrant:ee079c5','n8n':'9a83f6403907','ollama':'2c9595c555fd'}
    rows=[]
    for name,image in images.items():
        started=time.perf_counter();output=E/('trivy-'+name+'.json')
        identity=json.loads(subprocess.check_output(['docker','image','inspect',image]))[0]
        row={'name':name,'image':image,'imageId':identity['Id'],'repoDigests':identity.get('RepoDigests',[]),
             'startedAt':datetime.now(timezone.utc).isoformat(),'scanner':'Trivy0.76.2','scope':'HIGH/CRITICAL vulnerability scan, not exploitability or complete bundled-native coverage'}
        command=[str(TOOL),'image','--image-src','docker','--scanners','vuln','--severity','HIGH,CRITICAL',
            '--format','json','--output',str(output),'--cache-dir',str(cache),'--parallel','1','--timeout','3m',
            '--skip-java-db-update','--offline-scan','--no-progress',image]
        try:
            p=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',env=env,timeout=200,
                             creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            row['exitCode']=p.returncode;row['logTail']=p.stderr[-2200:]
            if p.returncode==0 and output.exists():
                report=json.loads(output.read_text(encoding='utf-8'));findings=[v for r in report.get('Results',[]) for v in r.get('Vulnerabilities',[])]
                row.update({'status':'PASS','statusMeaning':'Scanner executed, NOT security acceptance passed',
                            'packageFindingRecords':len(findings),'distinctAdvisories':len({v['VulnerabilityID'] for v in findings}),
                            'severities':dict(Counter(v['Severity'] for v in findings)),'metadata':report.get('Metadata',{}),
                            'findings':[{k:v.get(k) for k in ['VulnerabilityID','PkgName','InstalledVersion','FixedVersion','Severity','PrimaryURL','Status']} for v in findings]})
            else:row['status']='BLOCKED'
        except subprocess.TimeoutExpired:row.update({'status':'BLOCKED','reason':'200 second process deadline; not a zero-finding report'})
        except Exception as exc:row.update({'status':'BLOCKED','errorType':type(exc).__name__})
        database=cache/'db/metadata.json'
        if database.exists():row['databaseMetadata']=json.loads(database.read_text(encoding='utf-8'))
        row['seconds']=time.perf_counter()-started;rows.append(row)
        (E/'fresh-scans.json').write_text(json.dumps({'checkedAt':datetime.now(timezone.utc).isoformat(),'scans':rows,
            'parallelism':1,'resources':'Host scanner below-normal priority, GOMAXPROCS=1, GOMEMLIMIT=768MiB soft target'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:row.get(k) for k in ['name','status','packageFindingRecords','distinctAdvisories','seconds']}),flush=True)

if __name__=='__main__':main()
