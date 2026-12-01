"""Create a new user-facing delivery; no push, tag, deletion or credential packaging."""
import hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT.parent.parent/'outputs/phase5'
def manifest():
    text='\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(OUT).as_posix() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt')+'\n'
    (OUT/'SHA256SUMS.txt').write_text(text,encoding='utf-8')
def main():
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT).strip():raise SystemExit('Commit reviewed source/evidence before packaging')
    OUT.mkdir(parents=True,exist_ok=False)
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    tags=subprocess.check_output(['git','tag','--list'],cwd=ROOT,text=True).splitlines()
    for source in (ROOT/'docs').rglob('*.md'):
        dest=OUT/'docs'/source.relative_to(ROOT/'docs');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
    evidence=ROOT/'docs/research/results/phase5';shutil.copytree(evidence,OUT/'docs/research/results/phase5',dirs_exist_ok=True)
    for source,name in [(ROOT/'docs/DELIVERY_REPORT.md','DELIVERY_REPORT.md'),(ROOT/'docs/LOCAL_ACCEPTANCE.md','LOCAL_ACCEPTANCE.md'),(ROOT/'docs/learning/DEFENSE_WALKTHROUGH.md','DEFENSE_WALKTHROUGH.md'),(ROOT/'docs/research/PHASE5_RESEARCH_SUMMARY.md','RESEARCH_SUMMARY.md'),(ROOT/'docs/security/RELEASE_BLOCKERS.md','RELEASE_BLOCKERS.md'),(ROOT/'docs/security/PHASE5_CREDENTIAL_HANDLING.md','CREDENTIAL_HANDLING.md'),(ROOT/'docs/PR_DRAFT_PHASE5.md','PR_DRAFT.md'),(ROOT/'README.md','README.md'),(ROOT/'CHANGELOG.md','CHANGELOG.md')]:shutil.copy2(source,OUT/name)
    subprocess.run(['git','archive','--format=zip','--output',str(OUT/'source.zip'),head],cwd=ROOT,check=True)
    subprocess.run(['git','bundle','create',str(OUT/'secure-legal-rag-phase5.bundle'),'feature/secure-legal-rag'],cwd=ROOT,check=True)
    patch=subprocess.check_output(['git','diff','--binary','7c24615bd053ec405ead1d3235dfce23c52b3cf2',head],cwd=ROOT);(OUT/'CODE_CHANGES.patch').write_bytes(patch)
    with zipfile.ZipFile(OUT/'phase5-evidence.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for p in evidence.rglob('*'):
            if p.is_file():archive.write(p,p.relative_to(evidence).as_posix())
    with zipfile.ZipFile(OUT/'repro-corpus.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for p in (ROOT/'runtime/phase5/sources').rglob('*'):
            if p.is_file():archive.write(p,p.relative_to(ROOT/'runtime/phase5/sources').as_posix())
    version={'branch':'feature/secure-legal-rag','head':head,'baseline':'1067506b9b3cd91db2744bc8c0c85d866f74e311','phase4Delivery':'7c24615bd053ec405ead1d3235dfce23c52b3cf2','piiFix':'fd91fcc','workerFix':'21b1584','proposedVersion':'v0.2.0-alpha','existingTags':tags,'releaseDecision':'CONDITIONAL GO: restricted synthetic local research only','publicDeployment':'NO GO','pushed':False,'tagCreated':False,'releaseCreated':False,'privateConfigIncluded':False}
    (OUT/'VERSION.json').write_text(json.dumps(version,indent=2)+'\n',encoding='utf-8')
    (OUT/'START_HERE.md').write_text('''# Phase 5 交付入口

判定仍為 CONDITIONAL GO，僅限合成資料的本機研究展示；公開法律與真實敏感文件服務 NO GO。沒有推送、合併、Tag或Release。

- `DELIVERY_REPORT.md`：15項完整交付、Phase4/5比較、五個FAIL、模型指標與未完項目。
- `LOCAL_ACCEPTANCE.md`：實際重現指令；已完成資料夾不要覆寫，另開獨立複本／project。
- `docs/research/results/phase5/`：逐案JSONL、回歸XML、瀏覽器截圖、隔離、模型、法規效力、匿名Log與掃描證據。
- `RELEASE_BLOCKERS.md`：每個原非PASS探針、瀏覽器缺口、native advisory與跨項目阻擋。
- `CREDENTIAL_HANDLING.md`：舊三檔的用途、限制與人工撤銷／清理步驟，不含值。
- `RESEARCH_SUMMARY.md`、`DEFENSE_WALKTHROUGH.md`：書審素材與五機制實作導讀。
- `source.zip`、`secure-legal-rag-phase5.bundle`：目前已提交程式與完整分支歷史。
- `phase5-evidence.zip`：獨立Phase5公開證據；原Phase4交付保留在相鄰phase4資料夾。
- `repro-corpus.zip`：既有官方文字、固定向量／檢索快取及沿革頁，不含私人設定；還原到新的runtime/phase5/sources，勿覆寫歷史資料。
- `VERSION.json`、`FINAL_SECURITY_CHECK.json`、`SHA256SUMS.txt`：最終提交、敏感資訊／歷史檢查及完整性核對。

模型元件配對不能冒充完整原Agent比較，法條原文一致不能冒充法律效力或個案適用。先讀交付報告中的限制，再使用書審素材。後續發布需使用者確認。
''',encoding='utf-8')
    manifest();print(json.dumps({'delivery':str(OUT),'head':head,'privateConfigIncluded':False}))
if __name__=='__main__':main()
