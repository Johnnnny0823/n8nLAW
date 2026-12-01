import asyncio
import io
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pymupdf
import pytest

from gateway.files import extract


def pdf_bytes(text='Synthetic legal contract for file parser testing only.', pages=1):
    with pymupdf.open() as doc:
        for _ in range(pages):
            page = doc.new_page()
            page.insert_text((72,72), text)
        return doc.tobytes()


@pytest.mark.asyncio
async def test_real_pdf_extraction(tmp_path, monkeypatch):
    monkeypatch.setattr('tempfile.tempdir', str(tmp_path))
    text = await extract('synthetic.pdf', 'application/pdf', pdf_bytes())
    assert 'Synthetic legal contract' in text
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
@pytest.mark.parametrize('content', [b'%PDF-malformed', pdf_bytes(pages=11)])
async def test_malformed_or_page_limit(tmp_path, monkeypatch, content):
    monkeypatch.setattr('tempfile.tempdir', str(tmp_path))
    with pytest.raises(ValueError):
        await extract('synthetic.pdf', 'application/pdf', content)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_image_resolution_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr('tempfile.tempdir', str(tmp_path))
    buf = io.BytesIO()
    Image.new('RGB', (3000,3000), 'white').save(buf, format='PNG')
    with pytest.raises(ValueError):
        await extract('synthetic.png', 'image/png', buf.getvalue())
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_worker_timeout_cleanup(tmp_path, monkeypatch):
    monkeypatch.setattr('tempfile.tempdir', str(tmp_path))
    with pytest.raises((TimeoutError, ValueError)):
        await extract('synthetic.pdf', 'application/pdf', pdf_bytes(), timeout=.001)
    assert list(tmp_path.iterdir()) == []


def test_jpeg_decoding_reaches_ocr_boundary(tmp_path):
    source=tmp_path/'synthetic.jpg';target=tmp_path/'result.json'
    Image.new('RGB',(200,100),'white').save(source,format='JPEG')
    # Real JPEG validation/decoding, with only the OCR dependency substituted in the child.
    # A separate Docker acceptance probe exercises the real Tesseract boundary.
    code='''import pymupdf,runpy,sys
with pymupdf.open() as doc:
    p=doc.new_page();p.insert_text((72,72),'Synthetic OCR boundary')
    result=doc.tobytes()
pymupdf.Pixmap.pdfocr_tobytes=lambda *args,**kwargs: result
sys.argv=['gateway.file_worker',sys.argv[1],sys.argv[2]]
runpy.run_module('gateway.file_worker',run_name='__main__')
'''
    result=subprocess.run([sys.executable,'-c',code,str(source),str(target)],capture_output=True,timeout=20)
    assert result.returncode==0, result.stderr.decode(errors='replace')
    assert 'Synthetic OCR boundary' in json.loads(target.read_text(encoding='utf-8'))['text']
