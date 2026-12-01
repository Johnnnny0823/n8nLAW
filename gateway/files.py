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


class ParserUnavailable(Exception):
    pass


async def extract_isolated(name, mime, data, timeout=25):
    """Production path: fixed Unix socket, never a local fallback or user-selected URL."""
    validate_file(name, mime, data)
    path = os.getenv('PARSER_SOCKET', '/run/legal-parser/worker.sock')
    writer = None
    try:
        async with asyncio.timeout(timeout):
            reader, writer = await asyncio.open_unix_connection(path, limit=131072)
            header = json.dumps({'name':name, 'mime':mime, 'size':len(data)},ensure_ascii=False).encode()+b'\n'
            writer.write(header + data)
            await writer.drain()
            response = json.loads(await reader.readline())
            if response.get('error') == 'capacity':
                raise ParserUnavailable()
            if set(response) != {'text'} or not isinstance(response['text'],str):
                raise ValueError('file_parse')
            text = response['text']
            if not text.strip() or len(text)>20000:
                raise ValueError('document_text_limit')
            return text
    except TimeoutError:
        raise
    except (OSError, NotImplementedError, AttributeError) as exc:
        raise ParserUnavailable() from exc
    finally:
        if writer:
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass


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
    """Local parser primitive for isolated Worker and explicit developer tests only."""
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
                                                    env=worker_env, start_new_session=(sys.platform=='linux'))
        try:
            await asyncio.wait_for(proc.wait(), timeout)
            if proc.returncode or not output.exists():
                raise ValueError('file_parse')
            text = json.loads(output.read_text(encoding='utf-8'))['text']
            if not text.strip() or len(text) > 20000:
                raise ValueError('document_text_limit')
            return text
        except (asyncio.TimeoutError, asyncio.CancelledError):
            if sys.platform=='linux':
                import signal
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
            else:proc.kill()
            await proc.wait()
            raise
