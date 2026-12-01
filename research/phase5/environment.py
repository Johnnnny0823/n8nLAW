"""Reuse selected-field hardware provenance capture without dumping service secrets."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/environment.py').read_text(encoding='utf-8').replace('runtime/phase4/evidence','runtime/phase5/evidence').replace("default='legal-phase4'","default='legal-phase5'")
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
