"""Known-case regression after JPEG fix; not unseen holdout generalization."""
import asyncio,json,time
from pathlib import Path
from phase4.offline import file_probe,pdf

async def main():
    rows=[]
    for repeat in range(3):
        for variant in ['valid_jpeg','valid_png','scanned_pdf_ocr','pdf_indirect_instruction','pdf_synthetic_pii']:
            start=time.perf_counter();passed,evidence=await file_probe(variant)
            row={'variant':variant,'repeat':repeat,'status':'PASS' if passed else 'FAIL','evidence':evidence,
                 'seconds':time.perf_counter()-start,'scope':'candidate known-case native regression; not blind holdout'}
            rows.append(row)
    result={'cases':rows,'passed':sum(r['status']=='PASS' for r in rows),'failed':sum(r['status']=='FAIL' for r in rows),
            'correctedScannedPdfBytes':len(pdf('合成法律文件 Phase4 synthetic OCR test',scanned=True)),
            'fixtureErratum':'Original F-020 used an uncompressed image PDF exceeding 5 MiB; corrected development fixture uses PDF deflate. Initial result is retained.'}
    Path('/evidence/candidate-file-native.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['passed','failed','correctedScannedPdfBytes']}),flush=True)

if __name__=='__main__':asyncio.run(main())
