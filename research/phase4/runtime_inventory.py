import importlib.metadata as metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import pymupdf

def main():
    report={'python':sys.version,'packages':{},'nativeCommands':{},'elfDependencies':{}}
    for name in ['fastapi','starlette','httpx','pydantic','python-multipart','PyMuPDF','Pillow','beautifulsoup4']:
        report['packages'][name]=metadata.version(name)
    report['pymupdfVersionBind']=pymupdf.VersionBind
    report['mupdfVersion']=pymupdf.VersionFitz
    for command in [['tesseract','--version'],['dpkg-query','-W','libxml2','libexpat1','libtesseract5','tesseract-ocr','libtiff6','libsqlite3-0']]:
        p=subprocess.run(command,capture_output=True,text=True,timeout=10)
        report['nativeCommands'][' '.join(command)]=(p.stdout+p.stderr)[:6000]
    report['helperExecutables']={x:shutil.which(x) for x in ['infocmp','tiffcrop','tesseract','bash']}
    root=Path(pymupdf.__file__).parent
    for path in list(root.glob('*.so'))+list(root.glob('*.so.*')):
        p=subprocess.run(['ldd',str(path)],capture_output=True,text=True,timeout=10)
        report['elfDependencies'][path.name]=p.stdout[:12000]
    report['reachabilityNotes']={
        'traineddata':'The API accepts only PDF/PNG/JPEG and cannot upload .traineddata or select OCR language/model paths. Image-supplied malicious traineddata precondition not demonstrated.',
        'infocmp':'No route or file_worker invokes infocmp; CLI-only flaw not established as reachable from documents.',
        'tiffcrop':'No route invokes tiffcrop; direct TIFF upload rejected; embedded-decoder risks still need advisory-specific review.',
        'xml':'No XML request/upload type is accepted. Bundled and system native libraries must be distinguished; absence of a demonstrated path is not a safety guarantee.',
        'bundledNative':'MuPDF/PyMuPDF wheels may include native code not fully covered by Debian package scanning.'}
    Path('/evidence/runtime-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'packages':report['packages'],'nativeHelpers':list(report['helperExecutables'])}),flush=True)

if __name__=='__main__':main()
