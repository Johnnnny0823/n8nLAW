import asyncio
import io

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
