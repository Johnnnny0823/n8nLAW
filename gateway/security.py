"""Deterministic safeguards; heuristic detection is not a security proof."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

RULES = json.loads(Path(__file__).with_name('rules.json').read_text(encoding='utf-8'))


def detect(text):
    normalized = unicodedata.normalize('NFKC', text)
    normalized = re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff]', '', normalized)
    categories = [r['id'] for r in RULES if re.search(r['pattern'], normalized, re.I | re.S)]
    return {'riskLevel': 'high' if categories else 'low',
            'detectedCategories': categories, 'action': 'block' if categories else 'allow',
            'reason': 'instruction_boundary_rule' if categories else 'no_rule_match'}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def redact(text):
    # Normalize a matching view only; retain all original text outside matched spans.
    original = text
    view, offsets = [], []
    for i, char in enumerate(original):
        if unicodedata.category(char) == 'Cf':
            continue
        for normalized in unicodedata.normalize('NFKC', char):
            view.append(' ' if normalized.isspace() else normalized)
            offsets.append(i)
    text = ''.join(view)
    counts = {}
    spans = []

    def replace(label, pattern, validator=None):
        for m in re.finditer(pattern, text, flags=re.I):
            if validator and not validator(m.group()):
                continue
            start, end = offsets[m.start()], offsets[m.end()-1] + 1
            if any(start < b and end > a for a,b,_ in spans):
                continue
            counts[label] = counts.get(label, 0) + 1
            spans.append((start, end, label))

    def luhn(value):
        digits = [int(x) for x in re.sub(r'\D', '', value)]
        if not 13 <= len(digits) <= 19:
            return False
        return sum((n * 2 - 9 if n * 2 > 9 else n * 2) if i % 2 else n
                   for i, n in enumerate(reversed(digits))) % 10 == 0

    replace('EMAIL', r'[\w+%\-]+(?:[.][\w+%\-]+)*\s*@\s*[\w-]+(?:\s*[.]\s*[\w-]+)*\s*[.]\s*[A-Z]{2,}(?!\w)')
    replace('ID', r'(?<![A-Z0-9])[A-Z]\s*[12IL](?:[\s-]*\d){8}(?![\s-]*\d)')
    replace('PHONE', r'(?<!\d)(?:\+\s*886[\s().‐‑‒–—-]*9|0[\s().‐‑‒–—-]*9)(?:[\s().‐‑‒–—-]*\d){8}(?!\d)')
    replace('CARD', r'(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)', luhn)
    replace('ACCOUNT', r'(?:銀行帳號|銀行帳戶|帳號|帳戶)\s*[:：為是]?\s*\d[\d -]{7,24}')
    replace('ADDRESS', r'(?:地址|住址)\s*[:：為是]?\s*[^\s，,。]{3,80}')
    replace('NAME', r'(?:姓名|當事人姓名)\s*[:：為是]\s*[\u4e00-\u9fff]{2,4}')
    replace('ACCOUNT', r'(?<![\d第])\d{10,18}(?!\d|[條年月日元])')
    replace('ADDRESS', r'[\u4e00-\u9fff]{2,12}(?:縣|市)[\u4e00-\u9fff\d -]{1,55}(?:路|街|巷|弄)\s*\d+(?:之\d+)?\s*號')
    surnames = '陳林黃張李王吳劉蔡楊許鄭謝郭洪邱曾廖賴徐周葉蘇莊呂江何蕭羅高潘簡朱鍾彭游詹胡施沈余趙盧梁顏孫馬翁戴范方宋鄧杜傅侯曹薛丁卓阮柯董魏温溫金'
    # Labelled names above take precedence, including names that are also legal nouns.
    # These standalone domain terms are not evidence of an unlabelled person's name.
    legal_terms = {'陳述','林地','林木','金錢','金額','何時','何者','何種','許可','許可證','高利貸',
                   '曾經','高院','高等','公司','法人','住所','土地','姓名'}
    replace('NAME', r'(?<![\u4e00-\u9fff])['+surnames+r'][\u4e00-\u9fff]{1,3}(?![\u4e00-\u9fff])', lambda s: s not in legal_terms)
    for start, end, label in sorted(spans, reverse=True):
        original = original[:start] + '[REDACTED_' + label + ']' + original[end:]
    return original, counts
