"""Only sanitized logs from the isolated Phase5 services."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/logs.py').read_text(encoding='utf-8').replace('runtime/phase4','runtime/phase5').replace('legal-phase4-','legal-phase5-')
source=source.replace("'baseline-n8n','baseline-qdrant'","'parser'")
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
