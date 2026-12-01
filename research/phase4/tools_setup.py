"""Download pinned official scanner binaries and verify release checksum files."""
import hashlib,io,json,zipfile
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[2]
def main():
    destination=ROOT/'runtime/phase4/tools';destination.mkdir(exist_ok=True)
    specs=[('aquasecurity/trivy','v0.76.2','trivy_0.76.2_windows-64bit.zip','trivy.exe'),
           ('gitleaks/gitleaks','v8.30.1','gitleaks_8.30.1_windows_x64.zip','gitleaks.exe')]
    records=[]
    with httpx.Client(timeout=60,follow_redirects=True) as client:
        for repo,tag,name,exe in specs:
            base='https://github.com/'+repo+'/releases/download/'+tag+'/'
            checksum_name=name.split('_windows')[0]+'_checksums.txt'
            checks=client.get(base+checksum_name);checks.raise_for_status()
            checksum=next(line.split()[0] for line in checks.text.splitlines() if line.split()[-1].lstrip('*')==name)
            response=client.get(base+name);response.raise_for_status();actual=hashlib.sha256(response.content).hexdigest()
            if actual!=checksum:raise ValueError('Release checksum mismatch')
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                member=next(n for n in archive.namelist() if Path(n).name==exe)
                payload=archive.read(member);(destination/exe).write_bytes(payload)
            records.append({'repository':repo,'tag':tag,'download':base+name,'archiveSha256':actual,
                            'binarySha256':hashlib.sha256(payload).hexdigest(),'releaseChecksumVerified':True,
                            'signatureIdentityVerified':False})
    (ROOT/'runtime/phase4/evidence/scanner-tools.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print('Verified official release checksums for',len(records),'scanner archives')

if __name__=='__main__':main()
