"""Operator prewarm; the longer startup deadline never applies to user requests."""
import os
import time
import httpx


def main():
    url = os.getenv('OLLAMA_URL', 'http://ollama:11434')
    start = time.monotonic()
    with httpx.Client(timeout=300, trust_env=False) as client:
        r = client.post(url + '/api/embed', json={'model':'qwen3-embedding:0.6b','input':'預熱測試',
                        'keep_alive':'15m','options':{'num_gpu':0},'truncate':False})
        r.raise_for_status()
        r = client.post(url + '/api/generate', json={'model':os.getenv('CHAT_MODEL','qwen2.5:7b'),'prompt':'','keep_alive':'15m',
                        'options':{'num_ctx':16384,'num_batch':64}})
        r.raise_for_status()
    print('Models prewarmed in', round(time.monotonic()-start,2), 'seconds; not an inference benchmark.')


if __name__ == '__main__': main()
