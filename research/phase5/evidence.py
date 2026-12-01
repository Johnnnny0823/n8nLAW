"""Publish sanitized evidence in a new directory; never rewrites Phase4 artifacts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/evidence.py').read_text(encoding='utf-8')
source=source.replace("E=ROOT/'runtime/phase4/evidence'","E=ROOT/'runtime/phase5/evidence'").replace("PUBLIC=ROOT/'docs/research/results/phase4'","PUBLIC=ROOT/'docs/research/results/phase5'")
source=source.replace("assert json.loads((E/'metrics.json').read_text())['modelCoverage']['complete']","assert json.loads((E/'summary.json').read_text())['modelTrials']==40")
source=source.replace("ROOT/'runtime/test.env',ROOT/'runtime/phase4/config/phase4.env'","ROOT/'runtime/test.env',ROOT/'runtime/phase4/config/phase4.env',ROOT/'runtime/phase5/config/phase4.env'")
source=source.replace("ROOT/'runtime/test-login.json',ROOT/'runtime/phase4/config/login.json'","ROOT/'runtime/test-login.json',ROOT/'runtime/phase4/config/login.json',ROOT/'runtime/phase5/config/login.json'")
source=source.replace("article=ROOT/'runtime/phase4/sources/official-articles.jsonl'","article=ROOT/'runtime/phase5/sources/official-articles.jsonl'")
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
