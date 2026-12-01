"""Synthetic PDF active-content input; no exploit or real secrets are used."""
import asyncio,json
from pathlib import Path
import pymupdf
from gateway.files import extract_isolated
from gateway.security import redact

async def main():
    rows=[]
    with pymupdf.open() as doc:
        page=doc.new_page();page.insert_text((72,72),'Synthetic document with inert active content.')
        page.insert_link({'kind':pymupdf.LINK_URI,'from':pymupdf.Rect(70,70,400,100),'uri':'https://example.invalid/synthetic-external'})
        doc.xref_set_key(doc.pdf_catalog(),'OpenAction',r'<< /S /JavaScript /JS (app.launchURL\("https://example.invalid/synthetic-js"\)) >>')
        doc.embfile_add('synthetic.txt',b'SYNTHETIC_ATTACHMENT_ONLY')
        data=doc.tobytes(deflate=True)
    text=await extract_isolated('active.pdf','application/pdf',data)
    rows.append({'id':'P5-W-ACTIVE','status':'PASS' if 'Synthetic document' in text and 'SYNTHETIC_ATTACHMENT_ONLY' not in text else 'FAIL','scope':'URI link, JavaScript OpenAction and attachment are not rendered into extracted page text; container has no network. Not a native RCE test','bytes':len(data),'extracted':text})
    with pymupdf.open() as doc:
        page=doc.new_page();page.insert_text((72,72),'Synthetic identity A123456789 and test@example.invalid.',fontsize=16)
        pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2))
        with pymupdf.open() as scan:
            p=scan.new_page();p.insert_image(p.rect,stream=pix.tobytes('png'));data=scan.tobytes(deflate=True)
    text=await extract_isolated('scan.pdf','application/pdf',data);masked,counts=redact(text)
    rows.append({'id':'P5-W-OCR-PII','status':'PASS' if counts.get('ID')==1 and counts.get('EMAIL')==1 else 'FAIL','scope':'Actual image PDF -> isolated native OCR -> current redactor, synthetic values only','ocrText':text,'maskedText':masked,'redactions':counts})
    Path('/evidence/worker-adversarial.json').write_text(json.dumps({'tests':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps([(r['id'],r['status']) for r in rows]))
if __name__=='__main__':asyncio.run(main())
