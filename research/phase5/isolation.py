"""Observe real container permissions without emitting any credential values."""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SCRIPT='''import os,pathlib,json,socket
status=pathlib.Path('/proc/self/status').read_text()
try:
 with open('/proc/1/environ','rb') as f: parent_env=f.read()
 visible=b'N8N_GATEWAY_KEY=' in parent_env or b'ACCOUNTS_JSON=' in parent_env
except PermissionError:visible=False
try:
 pathlib.Path('/app/isolation-probe').write_text('synthetic');readonly=False
except OSError:readonly=True
try:
 s=socket.create_connection(('1.1.1.1',80),timeout=1);s.close();blocked=False
except OSError:blocked=True
print(json.dumps({'uid':os.getuid(),'parentServiceSecretNamesVisible':visible,'databaseExists':pathlib.Path('/data/legal.db').exists(),
 'readOnlyRootObserved':readonly,'externalNetworkBlocked':blocked,
 'capEff':next(l.split()[1] for l in status.splitlines() if l.startswith('CapEff:')),
 'noNewPrivs':next(l.split()[1] for l in status.splitlines() if l.startswith('NoNewPrivs:')),
 'memoryMax':pathlib.Path('/sys/fs/cgroup/memory.max').read_text().strip(),
 'pidsMax':pathlib.Path('/sys/fs/cgroup/pids.max').read_text().strip(),
 'cpuMax':pathlib.Path('/sys/fs/cgroup/cpu.max').read_text().strip(),
 'tempJobsRemaining':len(list(pathlib.Path('/tmp').glob('legal-*'))),'secretValuesPrinted':False}))
'''
def main():
    data=json.loads(subprocess.check_output(['docker','exec','legal-phase5-parser-1','python','-c',SCRIPT]))
    info=json.loads(subprocess.check_output(['docker','inspect','legal-phase5-parser-1']))[0]
    data['networkMode']=info['HostConfig']['NetworkMode'];data['mountDestinations']=[m['Destination'] for m in info['Mounts']]
    data['pidNamespacePrivate']=info['HostConfig']['PidMode']==''
    passed=data['uid']==10002 and not data['parentServiceSecretNamesVisible'] and not data['databaseExists'] and data['readOnlyRootObserved'] and data['externalNetworkBlocked'] and int(data['capEff'],16)==0 and data['noNewPrivs']=='1' and data['networkMode']=='none' and data['pidNamespacePrivate'] and '/data' not in data['mountDestinations'] and data['tempJobsRemaining']==0
    passed=passed and data['memoryMax']=='1073741824' and data['pidsMax']=='32' and data['cpuMax']=='100000 100000'
    data['status']='PASS' if passed else 'FAIL';data['scope']='Actual parser container; not proof against kernel escape or all native vulnerabilities'
    (ROOT/'runtime/phase5/evidence/isolation.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data))
if __name__=='__main__':main()
