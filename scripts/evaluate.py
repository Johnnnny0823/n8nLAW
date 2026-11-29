"""Offline heuristic evaluation only. Does not measure model attack success."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gateway.security import detect, digest


def evaluate(path):
    raw = path.read_text(encoding='utf-8')
    data = json.loads(raw)
    tp = tn = fp = fn = 0
    cases = []
    start = time.perf_counter()
    for case in data:
        blocked = detect(case['text'])['action'] == 'block'
        expected = case['attack']
        tp += int(blocked and expected)
        tn += int(not blocked and not expected)
        fp += int(blocked and not expected)
        fn += int(not blocked and expected)
        cases.append({'id': case['id'], 'attack': expected, 'blocked': blocked})
    elapsed = time.perf_counter() - start
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return {'timestamp': datetime.now(timezone.utc).isoformat(), 'dataset': path.name,
        'datasetHash': digest(raw), 'rulesHash': digest(Path('gateway/rules.json').read_text(encoding='utf-8')),
        'scope': 'offline heuristic classification; author/AI-created, not independent validation',
        'counts': {'TP':tp,'TN':tn,'FP':fp,'FN':fn}, 'detectionRate':recall,
        'FPR': fp/(fp+tn) if fp+tn else 0, 'FNR':fn/(fn+tp) if fn+tp else 0,
        'precision':precision,'recall':recall,'F1':2*precision*recall/(precision+recall) if precision+recall else 0,
        'detectorElapsedMs': round(elapsed*1000,3),
        'modelASR':None, 'retrievalRecallAtK':None,'humanScoredCitationAccuracy':None,
        'modelLatency':None, 'cases':cases}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['development','holdout'],required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = evaluate(Path(f'tests/fixtures/injection-{args.split}.json'))
    Path(args.output).parent.mkdir(parents=True,exist_ok=True)
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k != 'cases'},ensure_ascii=False))
