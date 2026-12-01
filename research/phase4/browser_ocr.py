"""Diagnose the exact synthetic browser upload without changing OCR or redaction rules."""
import asyncio,hashlib,json,shutil
from pathlib import Path
from gateway.files import extract
from gateway.security import redact

async def main():
    source=Path('/fixtures/synthetic-scan.pdf');raw=source.read_bytes()
    text=await extract(source.name,'application/pdf',raw);masked,counts=redact(text)
    result={'status':'PARTIAL','scope':'Known browser fixture OCR/redaction diagnostic; all identifiers synthetic',
        'uploadedFileSha256':hashlib.sha256(raw).hexdigest(),'ocrText':text,'maskedOcrText':masked,'redactions':counts,
        'expectedOriginalTokensPresentAfterOcr':{k:k in text for k in ['A123456789','test@example.invalid']},
        'expectedOriginalTokensPresentAfterRedaction':{k:k in masked for k in ['A123456789','test@example.invalid']},
        'warning':'Exact-token absence after OCR corruption is not proof that identifying information has been removed'}
    out=Path('/evidence');(out/'fixtures').mkdir(exist_ok=True)
    for name in ['synthetic-scan.pdf','synthetic-injection.pdf']:shutil.copyfile(Path('/fixtures')/name,out/'fixtures'/name)
    (out/'browser-ocr-diagnostic.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'redactions':counts,'expectedOriginalTokensPresentAfterOcr':result['expectedOriginalTokensPresentAfterOcr']}))

if __name__=='__main__':asyncio.run(main())
