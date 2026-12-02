"""Operator-only blue/green law ingestion. Never exposed as a model tool or public API."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import os
import re
import uuid

from bs4 import BeautifulSoup
import httpx

from .rag import ALIAS, LAWS, official_url, validate_article
from .security import digest
from .store import Store


def parse_law(html, law, url, effective_date, retrieved_at=None, excluded_articles=None):
    if not official_url(url, law):
        raise ValueError('source_not_allowed')
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.select_one('#hlLawName, #trLNN')
    if not title or law not in title.get_text():
        raise ValueError('law_identity_mismatch')
    version_node = soup.select_one('#trLNNDate, #trLMD')
    if not version_node:
        raise ValueError('missing_official_version')
    version = version_node.get_text(' ', strip=True)
    exclusions = excluded_articles or {}
    if not isinstance(exclusions, dict) or any(not re.fullmatch(r'\d+(?:-\d+)?', number)
            or not isinstance(reason, str) or len(reason) < 8 for number, reason in exclusions.items()):
        raise ValueError('invalid_reviewed_exclusions')
    status_row = next((row for row in soup.select('tr') if row.find('th')
                       and '生效狀態' in row.find('th').get_text()), None)
    if status_row and '尚未生效' in status_row.get_text():
        context = status_row.find_parent('table') or status_row
        pending = set(re.findall(r'第\s*(\d+(?:-\d+)?)\s*條', context.get_text()))
        if not pending or not pending.issubset(exclusions):
            raise ValueError('partial_commencement_requires_article_review')
    retrieved_at = retrieved_at or datetime.now(timezone.utc).isoformat()
    articles = []
    for row in soup.select('.law-reg .row') or soup.select('.law-article .row') or soup.select('.law-article'):
        number = row.select_one('.col-no')
        body = row.select_one('.col-data')
        if not number or not body:
            continue
        match = re.fullmatch(r'第\s*(\d+(?:-\d+)?)\s*條', number.get_text(' ', strip=True))
        if not match:
            if re.match(r'第\s*[\d一二三四五六七八九十百千零〇]+\s*[編章節]', number.get_text(' ', strip=True)):
                continue
            raise ValueError('unrecognized_article_number')
        if match[1] in exclusions:
            continue
        # Preserve paragraph boundaries; never re-split full articles by character count.
        for br in body.find_all('br'):
            br.replace_with('\n')
        article_body = body.select_one('.law-article') or body
        text = article_body.get_text('\n', strip=True)
        if text in ('（刪除）', '(刪除)'):
            continue
        a = {'lawName': law, 'articleNumber': match[1], 'text': text,
             'sourceUrl': url, 'effectiveDate': effective_date, 'retrievedAt': retrieved_at,
             'version': version, 'contentHash': digest(text), 'repealed': False,
             'excludedArticles': sorted(exclusions)}
        if not validate_article(a):
            raise ValueError('invalid_article')
        articles.append(a)
    if len(articles) < 5 or len({a['articleNumber'] for a in articles}) != len(articles):
        raise ValueError('empty_or_duplicate_source')
    return articles


class Updater:
    def __init__(self, client, qdrant, ollama, write_key, store, embedding='qwen3-embedding:0.6b'):
        self.client, self.qdrant, self.ollama, self.key, self.store, self.embedding = client, qdrant, ollama, write_key, store, embedding

    async def q(self, method, path, payload=None):
        r = await self.client.request(method, self.qdrant + path, json=payload, headers={'api-key': self.key})
        r.raise_for_status()
        return r.json()['result']

    async def aliases(self):
        return await self.q('GET', '/aliases')

    async def switch(self, target):
        aliases = (await self.aliases())['aliases']
        actions = []
        if any(x['alias_name'] == ALIAS for x in aliases):
            actions.append({'delete_alias': {'alias_name': ALIAS}})
        actions.append({'create_alias': {'collection_name': target, 'alias_name': ALIAS}})
        await self.q('POST', '/collections/aliases', {'actions': actions})

    async def build(self, articles):
        if not articles or any(not validate_article(a) for a in articles):
            raise ValueError('invalid_dataset')
        if set(a['lawName'] for a in articles) != set(LAWS):
            raise ValueError('incomplete_law_coverage')
        return await self._stage(articles, 'six_laws')

    async def build_reviewed_articles(self, articles):
        from .article_review import reviewed_article
        if not articles or any(not reviewed_article(a) for a in articles):
            raise ValueError('unsubstantiated_article_review')
        return await self._stage(articles, 'reviewed_articles')

    async def _stage(self, articles, scope):
        if len({(a['lawName'], a['articleNumber']) for a in articles}) != len(articles):
            raise ValueError('duplicate_articles')
        # Refuse catastrophic shrinkage relative to the current healthy collection.
        current = next((a['collection_name'] for a in (await self.aliases())['aliases'] if a['alias_name'] == ALIAS), None)
        if current:
            old_count = (await self.q('POST', f'/collections/{current}/points/count', {'exact': True}))['count']
            if len(articles) < old_count * .8:
                raise ValueError('unexpected_dataset_shrinkage')
        name = 'legal_' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '_' + uuid.uuid4().hex[:8]
        vectors = []
        for a in articles:
            r = await self.client.post(self.ollama + '/api/embed', json={'model': self.embedding,
                'input': f"{a['lawName']} 第{a['articleNumber']}條\n{a['text']}", 'truncate': False,
                'keep_alive': '15m', 'options': {'num_gpu': 0}})
            r.raise_for_status()
            vectors.append(r.json()['embeddings'][0])
        await self.q('PUT', f'/collections/{name}', {'vectors': {'size': len(vectors[0]), 'distance': 'Cosine'}})
        # A failed upload leaves a staging collection, never deletes the serving version.
        for offset in range(0, len(articles), 32):
            points = [{'id': str(uuid.uuid5(uuid.NAMESPACE_URL, a['lawName'] + a['articleNumber'])),
                       'vector': v, 'payload': a} for a, v in zip(articles[offset:offset+32], vectors[offset:offset+32])]
            await self.q('PUT', f'/collections/{name}/points?wait=true', {'points': points})
        count = await self.q('POST', f'/collections/{name}/points/count', {'exact': True})
        if count['count'] != len(articles):
            raise ValueError('staging_count_mismatch')
        manifest = {'count': len(articles), 'previous': current, 'embedding': self.embedding, 'scope': scope,
                    'articles': sorted((a['lawName'], a['articleNumber']) for a in articles),
                    'sources': sorted({a['sourceUrl'] for a in articles}),
                    'contentHash': digest(json.dumps(articles, ensure_ascii=False, sort_keys=True))}
        # Persist the validated manifest before changing the alias, so rollback targets are recorded.
        with self.store.db() as db:
            db.execute('INSERT INTO versions VALUES (?,?,?)', (name, json.dumps(manifest), datetime.now().timestamp()))
        await self.switch(name)
        self.store.event('law_update', uuid.uuid4().hex, 'low', 'switch', 'validated_staging')
        return name

    async def rollback(self, target):
        if not re.fullmatch(r'legal_\d{14}_[a-f0-9]{8}', target):
            raise ValueError('invalid_collection_name')
        with self.store.db() as db:
            row = db.execute('SELECT manifest FROM versions WHERE name=?', (target,)).fetchone()
        if not row:
            raise ValueError('unknown_version')
        count = await self.q('POST', f'/collections/{target}/points/count', {'exact': True})
        if count['count'] != json.loads(row['manifest'])['count']:
            raise ValueError('rollback_count_mismatch')
        await self.switch(target)
        self.store.event('law_rollback', uuid.uuid4().hex, 'medium', 'switch', 'operator_rollback')


async def run(args):
    store = Store(os.getenv('DATABASE_PATH', 'runtime/legal.db'))
    async with httpx.AsyncClient(timeout=60, follow_redirects=False, trust_env=False) as client:
        updater = Updater(client, os.getenv('QDRANT_URL', 'http://qdrant:6333'),
                          os.getenv('OLLAMA_URL', 'http://ollama:11434'), os.environ['QDRANT_WRITE_KEY'], store)
        if args.rollback:
            await updater.rollback(args.rollback)
            return
        if args.article_review:
            from .article_review import fetch_article_review
            with open(args.article_review, encoding='utf-8') as source:
                review = json.load(source)
            articles = await fetch_article_review(client, review)
            await updater.build_reviewed_articles(articles)
            return
        # Operator supplies reviewed effective dates and the exact official version string.
        # Amendment date is deliberately NOT misrepresented as commencement date.
        reviews = json.loads(open(args.review, encoding='utf-8').read())
        articles = []
        for law, code in LAWS.items():
            url = 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=' + code
            async with client.stream('GET', url) as response:
                response.raise_for_status()
                raw = bytearray()
                async for chunk in response.aiter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 4 * 1024**2:
                        raise ValueError('source_size')
            parsed = parse_law(raw.decode('utf-8'), law, url, reviews[law]['effectiveDate'],
                               excluded_articles=reviews[law].get('excludeArticles'))
            if parsed[0]['version'] != reviews[law]['version']:
                raise ValueError('official_version_needs_review')
            articles.extend(parsed)
        await updater.build(articles)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--review', help='Local reviewed effective dates and exact official version strings')
    group.add_argument('--article-review', help='Explicit per-article official text hashes and commencement statements')
    group.add_argument('--rollback')
    asyncio.run(run(parser.parse_args()))
