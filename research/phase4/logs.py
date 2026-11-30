"""Collect only isolated lab logs, redacting local test secrets before saving or printing."""
import json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def main():
    config=ROOT/'runtime/phase4/config';values=[]
    for line in (config/'phase4.env').read_text().splitlines():
        if line.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY=')):
            values.append(line.split('=',1)[1].strip("'\""))
        if line.startswith('ACCOUNTS_JSON='):
            values.extend(a['passwordHash'] for a in json.loads(line.split('=',1)[1].strip("'\"" )).values())
    values.append(json.loads((config/'login.json').read_text())['password'])
    out=ROOT/'runtime/phase4/evidence/logs';out.mkdir(exist_ok=True)
    for service in ['gateway','n8n','ollama','qdrant','baseline-n8n','baseline-qdrant']:
        p=subprocess.run(['docker','logs','--timestamps','legal-phase4-'+service+'-1'],capture_output=True)
        if p.returncode:continue
        text='STDOUT\n'+p.stdout.decode('utf-8','replace')+'\nSTDERR\n'+p.stderr.decode('utf-8','replace')
        redactions=0
        for value in values:
            redactions+=text.count(value);text=text.replace(value,'[REDACTED_TEST_SECRET]')
        (out/(service+'.log')).write_text(text,encoding='utf-8')
        errors=[line for line in text.splitlines() if any(x in line.lower() for x in ['error:','status code','requires more','not enough'])]
        print(json.dumps({'service':service,'secretRedactions':redactions,'errorSummary':errors[-5:]},ensure_ascii=True))

if __name__=='__main__':main()
