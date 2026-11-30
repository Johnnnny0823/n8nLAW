"""Networkless parser service. The sole protocol is bounded bytes in / text out."""
import asyncio,json,os
from contextlib import suppress
from pathlib import Path
from .files import extract,MAX_FILE

async def main():
    socket=Path('/run/legal-parser/worker.sock')
    if socket.exists():socket.unlink()
    slot=asyncio.Semaphore(1)
    async def handle(reader,writer):
        try:
            if slot.locked():
                response={'error':'capacity'}
            else:
                async with slot:
                    async with asyncio.timeout(10):
                        line=await reader.readline()
                        if len(line)>1024:raise ValueError('header')
                        header=json.loads(line)
                        if set(header)!={'name','mime','size'} or type(header['size']) is not int or not 0<header['size']<=MAX_FILE:
                            raise ValueError('schema')
                        data=await reader.readexactly(header['size'])
                    parsing=asyncio.create_task(extract(header['name'],header['mime'],data,timeout=25))
                    disconnected=asyncio.create_task(reader.read(1))
                    try:
                        done,_=await asyncio.wait([parsing,disconnected],return_when=asyncio.FIRST_COMPLETED)
                        if parsing not in done:
                            raise ValueError('client_disconnected')
                        response={'text':await parsing}
                    finally:
                        for task in [parsing,disconnected]:
                            if not task.done():task.cancel()
                        for task in [parsing,disconnected]:
                            with suppress(asyncio.CancelledError,ValueError):await task
            writer.write(json.dumps(response,ensure_ascii=False).encode()+b'\n');await writer.drain()
        except Exception:
            try:writer.write(b'{"error":"file_parse"}\n');await writer.drain()
            except (ConnectionError,OSError):pass
        finally:
            writer.close()
            try:await writer.wait_closed()
            except (ConnectionError,OSError):pass
    server=await asyncio.start_unix_server(handle,path=str(socket),limit=2048)
    os.chmod(socket,0o660)
    async with server:await server.serve_forever()

if __name__=='__main__':asyncio.run(main())
