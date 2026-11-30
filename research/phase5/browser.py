"""Same 15 browser criteria in a fresh Phase5 lab; Phase4 evidence is immutable."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/browser.py').read_text(encoding='utf-8')
source=source.replace('runtime/phase4','runtime/phase5').replace('18088','18089').replace('Phase 4 account','Phase 5 account')
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
