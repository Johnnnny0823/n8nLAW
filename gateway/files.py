"""Parse untrusted files in a disposable, timed process. No cloud OCR."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile

MAX_FILE = 5 * 1024 * 1024
TYPES = {'.pdf': ('application/pdf', b'%PDF-'), '.png': ('image/png', b'\x89PNG\r\n\x1a\n'),
         '.jpg': ('image/jpeg', b'\xff\xd8\xff'), '.jpeg': ('image/jpeg', b'\xff\xd8\xff')}


def validate_file(name, mime, data):
    # Names never become paths. Reject traversal rather than attempting platform-dependent repair.
    if not name or len(name) > 120 or any(c in name for c in '/\\\x00:') or name in ('.', '..'):
        raise ValueError('filename')
    ext = Path(name).suffix.lower()
    if ext not in TYPES or mime != TYPES[ext][0] or not data.startswith(TYPES[ext][1]):
        raise ValueError('file_type')
    if not 0 < len(data) <= MAX_FILE:
        raise ValueError('file_size')
    return ext


async def extract(name, mime, data, timeout=25):
    ext = validate_file(name, mime, data)
    with tempfile.TemporaryDirectory(prefix='legal-') as directory:
        path = Path(directory) / ('document' + ext)
        path.write_bytes(data)
        output = Path(directory) / 'result.json'
        worker_env = {key: os.environ[key] for key in ('PATH', 'PYTHONPATH', 'SYSTEMROOT', 'WINDIR', 'TESSDATA_PREFIX', 'LD_LIBRARY_PATH') if key in os.environ}
        worker_env.update({'OMP_THREAD_LIMIT': '1', 'HOME': directory, 'TMPDIR': directory,
                           'TEMP': directory, 'TMP': directory, 'PYTHONDONTWRITEBYTECODE': '1'})
        proc = await asyncio.create_subprocess_exec(sys.executable, '-m', 'gateway.file_worker', str(path), str(output),
                                                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                                                    env=worker_env)
        try:
            await asyncio.wait_for(proc.wait(), timeout)
            if proc.returncode or not output.exists():
                raise ValueError('file_parse')
            text = json.loads(output.read_text(encoding='utf-8'))['text']
            if not text.strip() or len(text) > 20000:
                raise ValueError('document_text_limit')
            return text
        except (asyncio.TimeoutError, asyncio.CancelledError):
            proc.kill()
            await proc.wait()
            raise
