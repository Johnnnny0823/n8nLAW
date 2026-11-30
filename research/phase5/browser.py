"""Same 15 browser criteria in a fresh Phase5 lab; Phase4 evidence is immutable."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
run=ROOT/'runtime/phase5/evidence/browser-final';run.mkdir(exist_ok=True)
shutil.copy2(ROOT/'runtime/phase5/evidence/update-fault-tests.json',run/'update-fault-tests.json')
source=(ROOT/'research/phase4/browser.py').read_text(encoding='utf-8')
source=source.replace('runtime/phase4','runtime/phase5').replace('18088','18089').replace('Phase 4 account','Phase 5 account')
source=source.replace("EVIDENCE=ROOT/'runtime/phase5/evidence'","EVIDENCE=ROOT/'runtime/phase5/evidence/browser-final'")
source=source.replace('phase4-other','phase5-other').replace('phase4-admin','phase5-admin')
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
shutil.copy2(run/'browser-e2e.json',ROOT/'runtime/phase5/evidence/browser-e2e.json')
