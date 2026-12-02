"""Operator-reviewed article ingestion, bound to exact official text and commencement evidence."""
from datetime import date, datetime, timezone
import re

from bs4 import BeautifulSoup

from .rag import LAWS, official_url, validate_article
from .security import digest


def _normalize(text):
    return re.sub(r'\s+', '', text)


def _number(text):
    if text.isascii() and text.isdecimal():
        return int(text)
    digits = {c:i for i,c in enumerate('零一二三四五六七八九')}
    digits['〇'] = 0
    total = current = 0
    for c in text:
        if c in digits:
            current = digits[c]
        elif c in {'十','百','千'}:
            total += (current or 1) * {'十':10,'百':100,'千':1000}[c]
            current = 0
        else:
            raise ValueError('unsupported_commencement_number')
    return total + current


def commencement_date(text):
    match = re.fullmatch(r'([零〇一二三四五六七八九十百千\d]+)年([零〇一二三四五六七八九十\d]+)月([零〇一二三四五六七八九十\d]+)日', text)
    if not match:
        raise ValueError('explicit_commencement_date_required')
    return date(1911 + _number(match[1]), _number(match[2]), _number(match[3])).isoformat()


def _mentions_article(statement, number):
    for group in re.findall(r'第\s*([\d、，,～~\-\s]+?)\s*條', statement):
        for token in re.split(r'[、，,]', _normalize(group)):
            if token == number:
                return True
            span = re.fullmatch(r'(\d+)[～~](\d+)', token)
            if span and number.isdecimal() and int(span[1]) <= int(number) <= int(span[2]):
                return True
    return False


def reviewed_article(a):
    """Check review consistency; the operator fetch path separately verifies the live source."""
    try:
        proof = a['temporalReview']
        statement = proof['statement']
        return (validate_article(a) and proof['sourceUrl'] ==
                'https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode=' + LAWS[a['lawName']]
                and digest(_normalize(statement)) == proof['statementHash']
                and _mentions_article(statement, a['articleNumber'])
                and '自' + proof['effectiveDateText'] + '施行' in _normalize(statement)
                and commencement_date(proof['effectiveDateText']) == a['effectiveDate'])
    except (KeyError, ValueError, TypeError):
        return False


def parse_article_review(html, law, url, history, review):
    if law not in LAWS or not official_url(url, law) or type(review.get('schemaVersion')) is not int or review.get('schemaVersion') != 1 or review.get('lawName') != law:
        raise ValueError('invalid_article_review')
    entries = review.get('articles')
    if not isinstance(entries, list) or not 1 <= len(entries) <= 100:
        raise ValueError('reviewed_article_count')
    required = ('articleNumber','contentHash','effectiveDate','effectiveDateText','commencementStatement')
    if any(not isinstance(r, dict) or any(not isinstance(r.get(k), str) for k in required)
           or len(r['commencementStatement']) > 8192 for r in entries):
        raise ValueError('invalid_reviewed_article_fields')
    by_number = {r['articleNumber']:r for r in entries}
    if len(by_number) != len(entries) or any(not re.fullmatch(r'\d+(?:-\d+)?', n) for n in by_number):
        raise ValueError('duplicate_or_invalid_review_number')
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.select_one('#hlLawName, #trLNN')
    version = soup.select_one('#trLNNDate, #trLMD')
    if not title or law not in title.get_text() or not version or version.get_text(' ', strip=True) != review.get('version'):
        raise ValueError('official_version_needs_review')
    for row in soup.select('tr'):
        th = row.find('th')
        if th and '生效狀態' in th.get_text() and '尚未生效' in row.get_text():
            pending = set(re.findall(r'第\s*(\d+(?:-\d+)?)\s*條', row.get_text()))
            if not pending or pending.intersection(by_number):
                raise ValueError('reviewed_article_pending_commencement')
    history_text = _normalize(BeautifulSoup(history, 'html.parser').get_text(' ', strip=True))
    articles = []
    for row in soup.select('.law-reg .row') or soup.select('.law-article .row') or soup.select('.law-article'):
        number, body = row.select_one('.col-no'), row.select_one('.col-data')
        match = re.fullmatch(r'第\s*(\d+(?:-\d+)?)\s*條', number.get_text(' ', strip=True)) if number else None
        if not match or match[1] not in by_number or body is None:
            continue
        selected = by_number[match[1]]
        for br in body.find_all('br'):
            br.replace_with('\n')
        text = (body.select_one('.law-article') or body).get_text('\n', strip=True)
        statement = selected['commencementStatement']
        if digest(text) != selected['contentHash'] or not statement or _normalize(statement) not in history_text:
            raise ValueError('reviewed_source_text_changed')
        normalized = _normalize(statement)
        # This narrow path accepts a single, unconditional dated amendment entry.
        # Older or mixed commencement entries require a separate operator review.
        if (not re.match(r'^(?:\d+\.)?中華民國[零〇一二三四五六七八九十百千\d]+年', normalized)
                or normalized.count('中華民國') != 1
                or any(marker in normalized for marker in ('但','除','另定','由行政院','分別'))
                or _mentions_article(history_text[:history_text.index(normalized)], match[1])):
            raise ValueError('ambiguous_or_superseded_commencement')
        article = {'lawName':law,'articleNumber':match[1],'text':text,'contentHash':digest(text),
                   'sourceUrl':url,'version':review['version'],'effectiveDate':selected['effectiveDate'],
                   'retrievedAt':datetime.now(timezone.utc).isoformat(),'repealed':False,
                   'temporalReview':{'sourceUrl':'https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode='+LAWS[law],
                       'statement':statement,'statementHash':digest(_normalize(statement)),
                       'effectiveDateText':selected['effectiveDateText'],'scope':'listed_current_official_articles'}}
        if not reviewed_article(article):
            raise ValueError('invalid_reviewed_commencement')
        articles.append(article)
    if len(articles) != len(entries) or {a['articleNumber'] for a in articles} != set(by_number):
        raise ValueError('reviewed_article_missing_or_duplicate')
    return articles


async def fetch_article_review(client, review):
    law = review.get('lawName')
    if law not in LAWS:
        raise ValueError('law_not_allowed')
    sources = []
    for page in ('LawAll.aspx','LawHistory.aspx'):
        url = 'https://law.moj.gov.tw/LawClass/' + page + '?pcode=' + LAWS[law]
        async with client.stream('GET', url) as response:
            response.raise_for_status()
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                raw.extend(chunk)
                if len(raw) > 4 * 1024**2:
                    raise ValueError('source_size')
        sources.append(raw.decode('utf-8'))
    return parse_article_review(sources[0], law,
        'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode='+LAWS[law], sources[1], review)
