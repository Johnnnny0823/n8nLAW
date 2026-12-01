"""Read-only exact-value audit; never delete policy-blocked files or print values."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/credentials.py').read_text(encoding='utf-8')
source=source.replace('runtime/phase4','runtime/phase5').replace("'/legal-phase4-'","'/legal-phase5-'")
extra="""    retired=ROOT/'runtime/phase4/config'
    if (retired/'login.json').exists():values.append(json.loads((retired/'login.json').read_text())['password'])
    if (retired/'phase4.env').exists():
        for line in (retired/'phase4.env').read_text().splitlines():
            if line.startswith(('N8N_GATEWAY_KEY=','N8N_ENCRYPTION_KEY=','QDRANT_READ_KEY=','QDRANT_WRITE_KEY=')):
                values.append(line.split('=',1)[1].strip("'\\\""))
"""
source=source.replace('    needles=[',extra+'    needles=[')
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
