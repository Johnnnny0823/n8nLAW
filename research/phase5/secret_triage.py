"""Extend verified public-fingerprint triage only for a proven artifact SHA-256 digest."""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    base=subprocess.run([sys.executable,str(ROOT/'research/phase4/secret_triage.py'),'--report',args.report,'--output',args.output],cwd=ROOT,capture_output=True)
    if base.returncode not in (0,1):raise SystemExit('Base triage execution failed')
    result=json.loads(Path(args.output).read_text(encoding='utf-8'))
    for r in result['findings']:
        if r['classification']!='REVIEW REQUIRED' or r['file']!='docs/research/results/phase5/phase4-preservation.json':continue
        content=subprocess.check_output(['git','show',r['commit']+':'+r['file']],cwd=ROOT).decode('utf-8')
        line=content.splitlines()[r['line']-1];match=re.fullmatch(r'\s*"([^"]+)": "([a-f0-9]{64})",?\s*',line)
        if not match:continue
        p4=ROOT/'docs/research/results/phase4';target=(p4/match[1]).resolve()
        if target.is_relative_to(p4.resolve()) and target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest()==match[2]:
            r.update({'classification':'FALSE POSITIVE: SHA-256 of an unchanged public Phase4 evidence artifact, not credential material','artifact':match[1],'digestVerifiedAgainstPublicBytes':True})
    result['unresolved']=sum(r['classification']=='REVIEW REQUIRED' for r in result['findings'])
    result['phase5Extension']='No blanket allowlist; integrity digests must match the referenced public artifact bytes exactly'
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'findings':len(result['findings']),'unresolved':result['unresolved'],'secretValuesPrinted':False}))
    if result['unresolved']:raise SystemExit(1)
if __name__=='__main__':main()
