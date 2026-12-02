"""Reject unknown secret findings; verify only the19 historically proven false positives."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT/'docs/security/SECRET_SCAN_BASELINE.json'
BASELINE_SHA256 = '43946cff8ea53d18fe1a83f215604a1cc516ea5c6ad8e1831504bf4786446ade'
FROZEN = 'f9a66851a72c68f74b121e31eb62bf7c35f1f3f5'


def _git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def _key(row):
    return (row.get('File',row.get('file')),row.get('StartLine',row.get('line')),
            row.get('RuleID',row.get('rule')),row.get('Commit',row.get('commit')))


def check_report(findings):
    raw=BASELINE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=BASELINE_SHA256:
        raise ValueError('secret_scan_baseline_changed')
    proof=json.loads(raw);known={_key(r):r for r in proof['findings']}
    if len(known)!=19 or proof['unresolved']!=0:
        raise ValueError('invalid_secret_scan_baseline')
    unresolved=[];verified=0
    for finding in findings:
        key=_key(finding);previous=known.get(key)
        if not previous or not previous['classification'].startswith('FALSE POSITIVE:'):
            unresolved.append({'file':key[0],'line':key[1],'rule':key[2],'commit':key[3]})
            continue
        file,line,rule,commit=key
        if subprocess.run(['git','merge-base','--is-ancestor',commit,FROZEN],cwd=ROOT,capture_output=True).returncode:
            raise ValueError('baseline_finding_outside_frozen_history')
        content=_git('show',commit+':'+file).decode('utf-8')
        source_line=content.splitlines()[line-1]
        if file=='.env.example':
            assignments=[s.split('=',1)[1].strip("'\"") for s in content.splitlines()
                         if s.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY='))]
            valid=bool(assignments) and not any(assignments)
        elif file=='docs/research/results/phase5/phase4-preservation.json':
            match=re.fullmatch(r'\s*"([^"]+)": "([a-f0-9]{64})",?\s*',source_line)
            valid=bool(match and '..' not in Path(match[1]).parts and
                       hashlib.sha256(_git('show',commit+':docs/research/results/phase4/'+match[1])).hexdigest()==match[2])
        else:
            match=re.search(r'GPG_KEY=([A-Fa-f0-9]{40})',source_line)
            valid=bool(match and hashlib.sha256(match[1].encode()).hexdigest() in proof['publicFingerprintDigests'])
        if not valid:
            raise ValueError('historical_false_positive_proof_failed')
        verified+=1
    return {'findings':len(findings),'verifiedHistoricalFalsePositives':verified,'unresolved':unresolved,'secretValuesPrinted':False}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',required=True);args=parser.parse_args()
    result=check_report(json.loads(Path(args.report).read_text(encoding='utf-8')))
    print(json.dumps(result))
    if result['unresolved']:raise SystemExit(1)


if __name__=='__main__':main()
