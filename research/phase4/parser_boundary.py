"""Read-only privilege audit in the isolated lab. Never emits parent environment values."""
import argparse,json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
CHILD='''import os,json
try:
    with open('/proc/1/environ','rb') as f: credential_name_visible=b'N8N_GATEWAY_KEY=' in f.read()
except PermissionError: credential_name_visible=False
print(json.dumps({'uid':os.getuid(),'ownEnvContainsGatewayKey':'N8N_GATEWAY_KEY' in os.environ,
 'parentCredentialNameVisible':credential_name_visible,'gatewayDatabaseReadable':os.access('/data/legal.db',os.R_OK),
 'secretValuesPrinted':False}))
'''

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--project',default='legal-phase4');args=parser.parse_args()
    containers=subprocess.check_output(['docker','ps','-q','--filter','label=com.docker.compose.project='+args.project,
        '--filter','label=com.docker.compose.service=gateway'],text=True).split()
    if len(containers)!=1:raise SystemExit('Expected exactly one isolated Gateway')
    parent="import os,subprocess,sys; allowed=('PATH','PYTHONPATH','SYSTEMROOT','WINDIR','TESSDATA_PREFIX','LD_LIBRARY_PATH'); env={k:os.environ[k] for k in allowed if k in os.environ}; r=subprocess.run([sys.executable,'-c',"+repr(CHILD)+"],env=env,capture_output=True,text=True,check=True); print(r.stdout)"
    raw=subprocess.check_output(['docker','exec','--user','10001:10001',containers[0],'python','-c',parent],text=True)
    result=json.loads(raw)
    result.update({'status':'PARTIAL','scope':'Read-only same-UID child privilege audit with the file-worker environment allowlist; not a native exploit',
        'impact':'Environment filtering works, but a same-UID native compromise can read the parent environment and Gateway database in this deployment.',
        'mitigationGap':'Resource limits, cap_drop and read-only rootfs are not a separate filesystem/process security boundary. Separate identity/container/namespace with no service secrets or database mount requires future work.'})
    (ROOT/'runtime/phase4/evidence/parser-boundary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))

if __name__=='__main__':main()
