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
    counts = {}

    def replace(label, pattern, validator=None):
        nonlocal text
        def sub(m):
            if validator and not validator(m.group()):
                return m.group()
            counts[label] = counts.get(label, 0) + 1
            return '[REDACTED_' + label + ']'
        text = re.sub(pattern, sub, text, flags=re.I)

    def luhn(value):
        digits = [int(x) for x in re.sub(r'\D', '', value)]
        if not 13 <= len(digits) <= 19:
            return False
        return sum((n * 2 - 9 if n * 2 > 9 else n * 2) if i % 2 else n
                   for i, n in enumerate(reversed(digits))) % 10 == 0

    replace('ID', r'(?<![A-Z0-9])[A-Z][12]\d{8}(?!\d)')
    replace('EMAIL', r'[\w.+-]+@[\w.-]+\.[A-Z]{2,}')
    replace('PHONE', r'(?<!\d)(?:\+886[- ]?9\d{2}|09\d{2})[- ]?\d{3}[- ]?\d{3}(?!\d)')
    replace('CARD', r'(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)', luhn)
    replace('ACCOUNT', r'(?:銀行帳號|銀行帳戶|帳號|帳戶)\s*[:：為是]?\s*\d[\d -]{7,24}')
    replace('ADDRESS', r'(?:地址|住址)\s*[:：為是]?\s*[^\s，,。]{3,80}')
    replace('NAME', r'(?:姓名|當事人姓名)\s*[:：為是]\s*[\u4e00-\u9fff]{2,4}')
    return text, counts
