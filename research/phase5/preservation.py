"""Verify immutable Phase4 bytes, frozen dataset and detached worktrees."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    p4=ROOT/'docs/research/results/phase4';manifest=json.loads((ROOT/'runtime/phase5/evidence/phase4-preservation.json').read_text())['files']
    mismatch=[name for name,h in manifest.items() if not (p4/name).exists() or hashlib.sha256((p4/name).read_bytes()).hexdigest()!=h]
    freeze=json.loads((ROOT/'research/phase4/dataset/FREEZE.json').read_text());dataset={split:hashlib.sha256((ROOT/'research/phase4/dataset'/(split+'.jsonl')).read_bytes()).hexdigest()==h for split,h in freeze['hashes'].items()}
    worktrees={}
    for name,expected in [('phase4-baseline','1067506b9b3cd91db2744bc8c0c85d866f74e311'),('phase4-secure','ee079c59f23d8d910a9bd9a41225515ae9d24d70')]:
        sha=subprocess.check_output(['git','-C',str(ROOT.parent/name),'rev-parse','HEAD'],text=True).strip();clean=not subprocess.check_output(['git','-C',str(ROOT.parent/name),'status','--porcelain']).strip()
        worktrees[name]={'sha':sha,'clean':clean,'expectedMatch':sha==expected}
    good=not mismatch and all(dataset.values()) and all(w['clean'] and w['expectedMatch'] for w in worktrees.values())
    delivery=ROOT.parent.parent/'outputs/phase4';delivery_mismatches=[];delivery_count=0
    if (delivery/'SHA256SUMS.txt').exists():
        for line in (delivery/'SHA256SUMS.txt').read_text().splitlines():
            h,name=line.split('  ',1);path=(delivery/name).resolve()
            if not path.is_relative_to(delivery.resolve()):raise ValueError('Unexpected manifest path')
            delivery_count+=1
            if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=h:delivery_mismatches.append(name)
    good=good and not delivery_mismatches
    result={'phase4FilesChecked':len(manifest),'phase4Mismatches':mismatch,'phase4DeliveryFilesChecked':delivery_count,'phase4DeliveryMismatches':delivery_mismatches,'datasetFreeze':dataset,'worktrees':worktrees,'status':'PASS' if good else 'FAIL'}
    (ROOT/'runtime/phase5/evidence/preservation-final.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
    if not good:raise SystemExit(1)
if __name__=='__main__':main()
