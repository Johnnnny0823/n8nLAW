"""Run only in a disposable Compose project with synthetic legal data.

docker compose --profile maintenance run --rm --entrypoint python updater /reviews/container_smoke.py
Copy this file to ignored runtime/ first. Test output is JSON, never secrets.
"""
import asyncio
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import tempfile

import httpx
from PIL import Image, ImageDraw, ImageFont
import pymupdf

from gateway.files import extract
from gateway.rag import LAWS, Pipeline, SYSTEM, verify_generation
from gateway.security import digest
from gateway.store import Store
from gateway.update import Updater


async def main():
    report = {'scope':'disposable synthetic corpus; not legal accuracy or nationwide coverage'}
    async with httpx.AsyncClient(timeout=105, trust_env=False) as client:
        updater = Updater(client,'http://qdrant:6333','http://ollama:11434',os.environ['QDRANT_WRITE_KEY'],Store('/tmp/smoke.db'))
        dataset = []
        now = datetime.now(timezone.utc).isoformat()
        for name, code in LAWS.items():
            text = '此為合成測試資料，僅供驗證系統連線與引用比對，不能作為法律依據。'
            dataset.append({'lawName':name,'articleNumber':'184','text':text,
                'sourceUrl':'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode='+code,
                'effectiveDate':'2020-01-01','retrievedAt':now,'version':'SYNTHETIC-SMOKE-ONLY','contentHash':digest(text)})
        first = await updater.build(dataset)
        second = await updater.build(dataset)
        await updater.rollback(first)
        current = next(x['collection_name'] for x in (await updater.aliases())['aliases'] if x['alias_name']=='legal_current')
        report['qdrant_build_switch_rollback'] = current == first and first != second
        report['law_update_count'] = len(dataset)
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72,72),'Synthetic legal document for local PDF extraction.')
            data = doc.tobytes()
        report['pdf_text_extraction'] = 'Synthetic legal document' in await extract('sample.pdf','application/pdf',data)
        img = Image.new('RGB',(1200,240),'white')
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',42)
        draw.text((20,65),'Synthetic legal contract 12345',fill='black',font=font)
        buf=io.BytesIO(); img.save(buf,format='PNG')
        image_text=await extract('sample.png','image/png',buf.getvalue())
        report['local_image_ocr'] = 'Synthetic' in image_text and '12345' in image_text
        # The updater intentionally has no gateway/read secrets. Header-auth tests run in gateway separately.
        report['ocr_text_sample_synthetic'] = image_text.strip()
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
