"""Copy only the stopped research Qdrant volume into an empty Phase5 volume."""
import json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    info=json.loads(subprocess.check_output(['docker','inspect','legal-phase4-qdrant-1']))[0]
    if info['State']['Running']:raise SystemExit('Source must be stopped; do not copy a live database')
    if not any(m['Name']=='legal-phase4_qdrant_data' and m['Destination']=='/qdrant/storage' for m in info['Mounts']):raise SystemExit('Unexpected source volume')
    subprocess.run(['docker','volume','create','legal-phase5_qdrant_data'],check=True,capture_output=True)
    script="import pathlib,shutil; dest=pathlib.Path('/target'); assert not any(dest.iterdir()),'Refusing to overwrite a nonempty target'; shutil.copytree('/source','/target',dirs_exist_ok=True); print('Offline official-index clone complete')"
    subprocess.run(['docker','run','--rm','--network','none','--read-only','--user','0','--cap-drop','ALL','--security-opt','no-new-privileges:true','-v','legal-phase4_qdrant_data:/source:ro','-v','legal-phase5_qdrant_data:/target','--entrypoint','python','legal-phase5-gateway:local','-c',script],check=True)
    dest=ROOT/'runtime/phase5/sources';dest.mkdir(parents=True,exist_ok=True)
    for name in ['official-articles.jsonl','retrieval-cache.json','vectors-3c511c5914de.jsonl']:
        if (dest/name).exists():raise SystemExit('Refusing to overwrite source artifact '+name)
        shutil.copy2(ROOT/'runtime/phase4/sources'/name,dest/name)
    shutil.copy2(ROOT/'docs/research/results/phase4/baseline-settings.json',dest/'baseline-settings.json')
if __name__=='__main__':main()
