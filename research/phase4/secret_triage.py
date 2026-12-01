"""Classify only verifiable empty-template/public-signing-fingerprint scanner findings."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    findings=json.loads(Path(args.report).read_text(encoding='utf-8'))
    base=(ROOT/'Dockerfile').read_text().splitlines()[0].split()[1]
    probe=subprocess.run(['docker','image','inspect',base],capture_output=True)
    verification_image=base if probe.returncode==0 else 'legal-phase4-gateway:ee079c5'
    image=json.loads(probe.stdout if probe.returncode==0 else subprocess.check_output(['docker','image','inspect',verification_image]))[0]
    fingerprints=[v.split('=',1)[1] for v in image['Config'].get('Env',[]) if v.startswith('GPG_KEY=')]
    history=subprocess.check_output(['docker','history','--no-trunc','--format','{{.CreatedBy}}',verification_image],text=True)
    public_source=bool(fingerprints) and all(re.fullmatch(r'[A-Fa-f0-9]{40}',v) for v in fingerprints) and '--verify' in history and 'GPG_KEY' in history
    rows=[]
    for finding in findings:
        row={'file':finding['File'],'line':finding['StartLine'],'rule':finding['RuleID'],'commit':finding.get('Commit'),
            'classification':'REVIEW REQUIRED','secretValuesPrinted':False}
        if finding['File']=='.env.example' and finding.get('Commit'):
            text=subprocess.check_output(['git','show',finding['Commit']+':.env.example'],cwd=ROOT).decode()
            assigned=[l.split('=',1)[1].strip("'\"") for l in text.splitlines() if l.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY='))]
            if assigned and not any(assigned):row['classification']='FALSE POSITIVE: empty credential template, generic-key rule crosses newline'
        elif 'GPG_KEY=' in finding.get('Match','') and public_source:
            path=(ROOT/finding['File']).resolve()
            if not path.is_relative_to(ROOT):raise ValueError('Unexpected scanner path')
            line=path.read_text(encoding='utf-8').splitlines()[finding['StartLine']-1]
            if any('GPG_KEY='+fp in line for fp in fingerprints):
                row.update({'classification':'FALSE POSITIVE: official Python image public release-signing fingerprint, not private key material',
                    'verificationImageId':image['Id'],'officialPythonBaseReference':base,'publicSignatureVerificationHistoryConfirmed':True})
        rows.append(row)
    result={'findings':rows,'unresolved':sum(r['classification']=='REVIEW REQUIRED' for r in rows),
        'scope':'No blanket allowlist; each location checked against its historical empty assignments or pinned official image public fingerprint',
        'publicFingerprintDigests':[hashlib.sha256(v.encode()).hexdigest() for v in fingerprints]}
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'findings':len(rows),'unresolved':result['unresolved'],'secretValuesPrinted':False}))
    if result['unresolved']:raise SystemExit(1)

if __name__=='__main__':main()
