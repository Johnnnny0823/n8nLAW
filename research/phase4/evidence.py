"""Stage public evidence with explicit path/author anonymization and a SHA-256 manifest."""
import hashlib,json,os,shutil
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'runtime/phase4/evidence'
PUBLIC=ROOT/'docs/research/results/phase4'
def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    assert json.loads((E/'metrics.json').read_text())['modelCoverage']['complete']
    values=[]
    for env in [ROOT/'runtime/test.env',ROOT/'runtime/phase4/config/phase4.env']:
        if not env.exists():continue
        for line in env.read_text(encoding='utf-8-sig').splitlines():
            if line.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY=')):
                values.append(line.split('=',1)[1].strip("'\""))
            if line.startswith('ACCOUNTS_JSON='):
                accounts=json.loads(line.split('=',1)[1].strip("'\""))
                values.extend(a['passwordHash'] for a in accounts.values())
    for path in [ROOT/'runtime/test-login.json',ROOT/'runtime/phase4/config/login.json']:
        if path.exists():values.append(json.loads(path.read_text(encoding='utf-8-sig'))['password'])
    needles=[v.encode() for v in set(values) if len(v)>=12]
    PUBLIC.mkdir(parents=True,exist_ok=True);transforms=[]
    def clean_string(value):
        for source,replacement in [(str(ROOT),'$REPO'),(ROOT.as_posix(),'$REPO'),(str(Path.home()),'$HOME'),(Path.home().as_posix(),'$HOME')]:
            value=value.replace(source,replacement)
        return value
    def clean(value,scanner=False):
        if isinstance(value,dict):return {k:('[ANONYMIZED]' if scanner and k in ['Author','Email'] else clean(v,scanner)) for k,v in value.items()}
        if isinstance(value,list):return [clean(v,scanner) for v in value]
        return clean_string(value) if isinstance(value,str) else value
    for source in sorted(p for p in E.rglob('*') if p.is_file() and p.suffix in ['.json','.jsonl','.xml','.log','.png','.pdf']):
        raw=source.read_bytes()
        if any(n in raw for n in needles):raise SystemExit('Refusing public evidence containing a test secret: '+source.name)
        relative=source.relative_to(E);payload=raw
        if source.suffix=='.json':
            original=json.loads(raw);sanitized=clean(original,source.name.startswith('gitleaks'))
            if sanitized!=original:payload=(json.dumps(sanitized,ensure_ascii=False,indent=2)+'\n').encode()
        elif source.suffix in ['.xml','.log']:
            text=clean_string(raw.decode('utf-8-sig'))
            if source.suffix=='.xml':
                doc=ET.fromstring(text)
                for node in doc.iter():
                    if 'hostname' in node.attrib:node.attrib['hostname']='ANONYMIZED-HOST'
                payload=ET.tostring(doc,encoding='utf-8',xml_declaration=True)
            else:payload=text.encode()
        dest=PUBLIC/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload)
        transforms.append({'path':relative.as_posix(),'originalSha256':sha(raw),'publicSha256':sha(payload),
                           'transform':'host path / scanner Git author anonymization only' if raw!=payload else 'none'})
    article=ROOT/'runtime/phase4/sources/official-articles.jsonl'
    shutil.copyfile(article,PUBLIC/article.name)
    transforms.append({'path':article.name,'originalSha256':sha(article.read_bytes()),'publicSha256':sha(article.read_bytes()),'transform':'none; public official law snapshots'})
    (PUBLIC/'ARTIFACT_TRANSFORMS.json').write_text(json.dumps(transforms,indent=2)+'\n',encoding='utf-8',newline='\n')
    manifest='\n'.join(sha(p.read_bytes())+'  '+p.relative_to(PUBLIC).as_posix() for p in sorted(PUBLIC.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt')+'\n'
    (PUBLIC/'SHA256SUMS.txt').write_text(manifest,encoding='utf-8',newline='\n')
    print(json.dumps({'publicArtifacts':len(transforms),'secretValuesPublished':False,'rawModelAndDatasetTokensPreserved':True}))

if __name__=='__main__':main()
