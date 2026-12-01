"""Scan the changed Gateway/Worker image; unchanged image risks retain Phase4 provenance."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/scans.py').read_text(encoding='utf-8')
source=source.replace("E=ROOT/'runtime/phase4/evidence'","E=ROOT/'runtime/phase5/evidence'")
start=source.index('    images=');end=source.index('    rows=[]',start)
source=source[:start]+"    images={'gateway_worker':'legal-phase5-gateway:local'}\n"+source[end:]
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
