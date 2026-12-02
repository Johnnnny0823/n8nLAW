import json
from pathlib import Path
from scripts.check_secret_scan import check_report


def test_historical_findings_require_individual_proof():
    baseline=json.loads((Path(__file__).resolve().parents[2]/'docs/security/SECRET_SCAN_BASELINE.json').read_text(encoding='utf-8'))
    result=check_report(baseline['findings'])
    assert result['verifiedHistoricalFalsePositives']==19 and not result['unresolved']


def test_new_findings_are_not_covered_by_historical_baseline():
    finding={'File':'synthetic-new-file.txt','StartLine':1,'RuleID':'generic-api-key','Commit':'0'*40}
    result=check_report([finding])
    assert len(result['unresolved'])==1 and result['verifiedHistoricalFalsePositives']==0


def test_same_file_and_rule_at_a_new_commit_still_require_review():
    baseline=json.loads((Path(__file__).resolve().parents[2]/'docs/security/SECRET_SCAN_BASELINE.json').read_text(encoding='utf-8'))
    changed=baseline['findings'][0] | {'commit':'0'*40}
    assert len(check_report([changed])['unresolved'])==1
