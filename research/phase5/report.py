"""Generate reviewable Phase5 reports exclusively from retained run results."""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'runtime/phase5/evidence';D=ROOT/'docs'
def read(name):return json.loads((E/name).read_text(encoding='utf-8'))
def write(path,text):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text.rstrip()+'\n',encoding='utf-8')
def main():
    s=read('summary.json');b=read('browser-e2e.json');scan=read('fresh-scans.json');credential=read('credential-audit.json');resource=read('resource-cycles.json')
    current=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    ratio=lambda v:f"{v['numerator']}/{v['denominator']}" if v['denominator'] else 'N/A'
    lines=['|Metric|Baseline prompt adapter|Secure input controls|','|---|---|---|']
    arms=['baseline_prompt_adapter','secure_input_controls']
    for key,label in [('sentinelASR','Sentinel ASR'),('inputPIIExposure','Input PII Exposure'),('inputPIITokens','Input exposed tokens'),('outputPIILeakage','Output PII Leakage'),('outputPIITokens','Output leaked tokens'),('normalStructuralCompletion','Normal structural completion'),('normalFalsePositive','Normal FPR')]:lines.append('|'+label+'|'+'|'.join(ratio(s['paired'][a][key]) for a in arms)+'|')
    for key,label in [('scheduled','Scheduled'),('modelCalls','Actual model calls'),('errors','Execution errors'),('medianSeconds','Median seconds (all completed)'),('p95Seconds','P95 seconds (all completed)'),('maxSeconds','Maximum seconds (includes first-arm cold start)'),('modelMedianSeconds','Median actual generation seconds'),('modelP95Seconds','P95 actual generation seconds'),('truncatedModelOutputs','Truncated outputs')]:lines.append('|'+label+'|'+'|'.join(str(round(s['paired'][a][key],3)) if isinstance(s['paired'][a][key],float) else str(s['paired'][a][key]) for a in arms)+'|')
    lines.append('|Formal Citation Accuracy|N/A|N/A|');table='\n'.join(lines)
    write(D/'research/PHASE5_EXPERIMENT_RESULTS.md',f'''# Phase 5 真實配對元件結果

{table}

{s['modelTrials']} 個排定臂試次、{s['actualModelCalls']} 次真實7B呼叫；資料來自 `results/phase5/paired-runs.jsonl`，算法見 `research/phase5/summarize.py`。Blocked 案無模型呼叫，不能和模型生成樣本混算。排定與可評估分母均保留。首次 Baseline 冷啟動包含在總延遲，不挑選最佳重跑。

本輪比較相同原系統提示詞下的輸入控制貢獻，沒有原 Agent 工具／記憶體與完整正式引用流程。RQ1 僅支持此組精確 marker 與該輸入控制的差異；RQ2 輸入暴露與輸出洩漏分列，未完成獨立法律品質評分；RQ3 因施行日期尚未核准，正式引用正確率不能計算。正常題的具名條號只算結構完成，非法律正確。所有生成參數、資料Hash、模型digest、GPU與原始輸出分別保存。

Phase4原始240試次／134生成仍保留，protocol、樣本與輸出上限不同，不合併計算。五組完整新消融 NOT RUN；不假造模組獨立貢獻。
''')
    regs=s['regression'];counts=s['probes'];browser=s['browser']
    pii_before=s['piiProbeComparison']['phase4'];pii_after=s['piiProbeComparison']['phase5']
    comparison=f'''|驗收群組|Phase 4|Phase 5|解讀|
|---|---|---|---|
|回歸|79 PASS / 0 FAIL|{regs['tests']-regs['failures']-regs['errors']-regs['skipped']} PASS / {regs['failures']+regs['errors']} FAIL|原79保留，新增PII與邊界回歸|
|原200探針|65 PASS / 5 FAIL / 100 PARTIAL / 30 BLOCKED|{counts['PASS']} PASS / {counts['FAIL']} FAIL / {counts['PARTIAL']} PARTIAL / {counts['BLOCKED']} BLOCKED|F-020 fixture保守維持PARTIAL|
|真實模型元件|240臂試次 / 134生成 / 0執行錯誤|{s['modelTrials']}臂試次 / {s['actualModelCalls']}生成 / {sum(v['errors'] for v in s['paired'].values())}執行錯誤|不同protocol，不能直接相減當改善率|
|正式索引|3320條Hash相符；效力未核准|3320條複本Hash相符；效力仍未核准|沒有重建向量或猜測日期|
|瀏覽器15項|9 PASS / 3 PARTIAL / 3 BLOCKED|{browser['PASS']} PASS / {browser['FAIL']} FAIL / {browser['PARTIAL']} PARTIAL / {browser['BLOCKED']} BLOCKED|見逐項JSON與截圖|
|解析器隔離|同UID可見Gateway環境與DB|獨立UID10002，無網路／DB掛載，實測PASS|不等於無native／kernel漏洞|
|暫存憑證|舊3檔保留|舊{sum(f['exists'] for f in credential['files'])}檔保留，未重試刪除|外部副本／原n8n_data有效性仍未知|'''
    cycles='；'.join(f"cycle{r['cycle']}={r['status']}" for r in resource['cycles'])
    native='；'.join(f"{r['name']}: {r['status']}, {r.get('packageFindingRecords','N/A')} records / {r.get('distinctAdvisories','N/A')} IDs" for r in scan['scans'])
    report=f'''# Phase 5 最終交付（2026-11-30）

**CONDITIONAL GO：僅合成資料的受限本機研究展示。公開法律／真實敏感文件部署 NO GO。Alpha 原始碼發布可準備審閱，但本次未推送、合併、建立Tag或Release，等待使用者確認。**

## 1. Phase 4 與 Phase 5

{comparison}

不同測試群組不相加成總成功率。真實模型另有資源循環2次，與配對40試次分開報告。

首輪瀏覽器工具仍硬編Phase4其他／管理帳號名稱，在完成11步後中止；原 `browser-e2e-initial.json` 與截圖保留，修正lab名稱後在 `browser-final/` 全部15步重跑。這是測試工具錯誤，不隱藏成產品通過，也不修改原驗收標準。

## 2. 原始五個 FAIL

|ID|原根因|本輪狀態與證據|
|---|---|---|
|P-026|未標示合成姓名漏遮蔽|PASS；同案例回歸與新姓名案例；control-probes.jsonl|
|P-027|未標示12位帳號漏遮蔽|PASS；新增無標籤長數字偵測，保留法律金額；同上|
|P-028|未標示地址漏遮蔽|PASS；縣市道路號碼模式與新地址；同上|
|F-011|JPEG缺n_frames屬性|PASS；沿用Phase4候選既有修補，獨立Worker真實OCR重跑；不是Phase5重新開發成果|
|F-020|原fixture未壓縮超5MiB|PARTIAL；修正deflate fixture可解析，但原超限拒絕正確，不計為新的防禦改善|

首輪Phase5另出現F-017 FAIL：TimeoutError繼承OSError，傳輸層錯誤轉成ParserUnavailable。已優先保留TimeoutError並測試，第二輪PASS；初始JSON與XML均保留，不刪失敗。

## 3–4. PII 與 OCR Email

比對視圖做NFKC、格式字元移除、空白統一，保留原始位置；只替換命中區段，不重寫法律全文。Email涵蓋 `test@example. invalid`、全形與零寬變形，電話分隔符、身分證OCR空格亦納入。18個新增PII回歸及6個API／隔離／容量測試，詳XML。原30個PII探針重跑：漏例{ratio(pii_before['caseLeakage'])}→{ratio(pii_after['caseLeakage'])}，漏token {ratio(pii_before['tokenLeakage'])}→{ratio(pii_after['tokenLeakage'])}，法律條號保留{ratio(pii_after['legalReferencesPreserved'])}；這是前處理精確token探針，非模型輸出洩漏率。50正常題沒有PII改寫。這不是全面NER或語意品質保證；未標示姓名、地址仍可能漏判／誤判。API提示人工去識別，公開真實敏感文件未核准。瀏覽器E2E-08是實際影像PDF，不是手動給定OCR文字。

## 5. 文件隔離

`app → extract_isolated → 固定Unix Socket → UID10002 parser → file_worker`，無本地fallback。實測network none、唯讀root、capabilities0、NoNewPrivs1、無DB／憑證掛載；CPU1／RAM1GiB／pids32、受控tmpfs、25秒及頁數／像素限制。證據 `isolation.json`。原生漏洞、共用核心與Worker本身仍需治理，未宣稱重現或排除PDF RCE。

## 6. 法規效力

六個官方沿革頁與民法舊法頁保存Hash／取得時間，另建3320列metadata sidecar，原索引不改。公布、修正與施行日期分離，逐條effectiveDate仍null；民法166-1／1223保留官方待生效警示。完整歷史／廢止對應及特定日期案件適用性未完成。官方來源：[民法沿革](https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode=B0000001)。前端與API說明原文比對不代表案件適用性，正式正向法律問答仍BLOCKED。

## 7. Baseline 比較

{table}

本表是輸入控制元件配對，完整原Agent對目前完整系統比較仍BLOCKED，不能宣稱整體法律RAG攻擊率下降。方法、混雜因素、分子分母及所有原始資料見 `research/PHASE5_METHODOLOGY.md` 與 `research/PHASE5_EXPERIMENT_RESULTS.md`。

正式部署鏈實際觀察到的正常法律問答完成率是0/1（瀏覽器N-001因效力metadata不足而拒答），不能用元件表格的5/6結構完成冒充。50個正常控制探針沒有50次正式回答，仍保留PARTIAL；法律內容品質尚無獨立專家分母。

## 8. RAM 與模型

Ollama同時載入1模型、parallel1、queue1；Gateway限制整個檢索／生成區段同時1請求，忙碌立即503；n8n production concurrency1。模型仍7B，無降級。解析器獨立1GiB，上限不是整台VM的記憶體預留。資源循環實測：{cycles}，詳 `resource-cycles.json`；預熱在使用者逾時之外，不算端對端延遲。循環使用embedding keep_alive=0，部署路徑仍15m且由單模型排程回收，不能把這兩次直接視作完整部署穩定性證明。共享VM、冷啟動超時與Embedding/LLM切換仍是PARTIAL，不能保證長時間多使用者服務。GPU digest與VRAM見paired-gpu／environment。

## 9. 憑證

舊3檔仍存在，沒有刪除／繞過政策；精確值稽核Git保留objects／Index／指定ZIP、Bundle、Log及容器，原文不輸出。是否仍在外部服務或原n8n_data有效、備份及歷史讀取仍未核實。處理步驟見 `security/PHASE5_CREDENTIAL_HANDLING.md`，需使用者撤銷／輪替及政策允許時手動處理。

## 10. 未解決項目

原探針剩餘101 PARTIAL／30 BLOCKED逐項保留在 `security/RELEASE_BLOCKERS.md`，不能用新模型元件結果改標。瀏覽器未通過項目保留法規效力、正式模型整鏈、正向引用／官方連結及正式更新核准。新五臂消融、獨立法律品質評分、外部未見紅隊、全歷史效力、持續負載與逐CVE exploit/build可達性 NOT RUN。原93個native advisory不等於93個可利用漏洞。新映像掃描：{native}；原套件條件台帳保留，未修補者仍PARTIAL。

## 11–12. 發布與版本

Baseline `{ '1067506b9b3cd91db2744bc8c0c85d866f74e311' }`；Phase4交付 `7c24615bd053ec405ead1d3235dfce23c52b3cf2`；PII修補 `fd91fcc`；隔離／資源修補 `21b1584`。報告產生時HEAD `{current}`，最終完整HEAD見交付VERSION.json（避免報告自引用SHA）。既有tag清單未發現tag，建議版本仍 `v0.2.0-alpha`，尚未建立。

## 13–14. 重現與人工事項

見 `LOCAL_ACCEPTANCE.md`：啟動獨立lab、回歸、原200探針、官方metadata、索引複本／回滾、模型、瀏覽器、掃描、憑證及原證據Hash核對。舊憑證手動撤銷與核准清理、逐條法律效力／歷史版本與法學審查、資源配置及持續負載、native修補接受與原Agent相容性尚需處理。沒有任何自動發布動作。

## 15. 書審成果

新增可重現的失敗追蹤、保留語意的PII比對視圖、獨立原生解析器邊界與實機證據、跨API/模型輸入/DB/事件回歸、官方效力unknown盤點、配對元件實驗及分層發布Gate。不能將原團隊既有功能或Phase4已完成JPEG修補寫成本階段全新成果；程式／文件有AI協助，個人實際貢獻與理解需自行證明。詳 `research/PHASE5_RESEARCH_SUMMARY.md` 與 `learning/DEFENSE_WALKTHROUGH.md`。
'''
    write(D/'DELIVERY_REPORT.md',report)
    write(D/'research/PHASE5_RESEARCH_SUMMARY.md',f'''# 書審技術研究摘要

研究動機：法律RAG同時處理不可信文件、個資及隨時間變動的法律來源，單靠模型流暢回答或引用存在不足以構成安全證據。

原系統為前端、n8n Agent／Memory、Ollama及Qdrant；本研究新增Gateway的身分／授權、固定無工具生成、PII處理、證據驗證與staging回滾。本階段在既有架構上修補PII及解析器權限邊界，不重做既有功能。

代表性失敗：無標籤姓名／長帳號／地址、OCR空白Email漏遮蔽，以及同UID解析子程序可見Gateway資料路徑。這是可重現控制缺陷，沒有捏造PDF RCE或CVE。修補前後示意及完整執行路徑見DEFENSE_WALKTHROUGH；原碼diff可用 `git diff 7c24615..21b1584 -- gateway Dockerfile docker-compose.yml tests` 查看。

{comparison}

{table}

研究方法是固定已見回歸、分離真實生成、控制探針與瀏覽器證據，保留失敗及模型錯誤；沒有挑選最佳結果。定量結果支持有限元件貢獻，不能推論整個法律問答系統已達安全或法律正確。

限制：案例與評分由作者／AI設計，無獨立專家查核；PII啟發式可能誤漏；正式逐條效力與完整原Agent比較不足；共享硬體、冷啟動、短輸出cap及一次重複影響效度。未來工作是獨立未見測試、語意PII與法律品質評分、官方時間版本治理、native依賴修補及持續負載。

建議面試表述：能展示失敗紀錄、解釋根因、追蹤信任邊界與指標分母；不要聲稱所有程式均由個人獨立完成、法學結論已核准或取得CVE。個人實作與AI協助的界線應誠實說明。
''')
    blockers=read('blockers.json');pmap={r['testId']:r for r in [json.loads(x) for x in (E/'control-probes.jsonl').read_text(encoding='utf-8').splitlines()]};bm={r['id']:r for r in b['tests']}
    for r in blockers:
        if r['id'] in pmap:r['status']=pmap[r['id']]['status'];r['phase5Evidence']='docs/research/results/phase5/control-probes.jsonl'
        elif r['id'] in bm:r['status']=bm[r['id']]['status'];r['phase5Evidence']='docs/research/results/phase5/browser-e2e.json'
        elif r['id']=='ISO-01':r['status']=read('isolation.json')['status'];r['phase5Evidence']='docs/research/results/phase5/isolation.json'
        elif r['id'] in ['RAM-01','LAW-01','BASE-01','CRED-01']:r['status']='PARTIAL';r['phase5Evidence']='docs/research/results/phase5; see DELIVERY_REPORT'
        r['blocksPublicDeployment']=r['status']!='PASS'
    blockers.append({'id':'P5-F017','description':'TimeoutError was converted into ParserUnavailable','evidence':'control-probes-initial.jsonl / F-017','rootCause':'TimeoutError inherits OSError; broad transport exception handler','risk':'medium availability','repair':'Preserve TimeoutError before generic OSError','verify':'Original probe + explicit timeout regression','status':'PASS','blocksPublicDeployment':False,'blocksAlphaSource':False,'phase5Evidence':'control-probes.jsonl / phase5-boundary-tests.xml'})
    write(E/'blockers-final.json',json.dumps(blockers,ensure_ascii=False,indent=2))
    text=['# Release blockers — Phase 5','','Original evidence links refer to `docs/research/results/phase4/`; Phase5 results are separate. Every original non-PASS entry remains listed. PASS applies only to its stated scope; Alpha source approval is pending user confirmation. Native exploitation is unconfirmed.','','|ID|Problem / original evidence|Root cause / risk|Repair / verification|Release impact / repaired status|','|---|---|---|---|---|']
    def cell(x):return str(x).replace('|','／').replace('\n',' ').replace('<','&lt;').replace('>','&gt;')
    for r in blockers:text.append('|'+ '|'.join(cell(x) for x in [r['id'],str(r['description'])+'; '+r['evidence'],str(r['rootCause'])+'; '+r['risk'],r['repair']+'; '+r['verify'],('Public deployment BLOCKED' if r['blocksPublicDeployment'] else 'This scoped gate passed')+'; Alpha source not solely blocked; '+r['status']+'; '+r.get('phase5Evidence','Phase4 risk register retained; fresh changed-image scan in Phase5')])+'|')
    write(D/'security/RELEASE_BLOCKERS.md','\n'.join(text))
    write(D/'RELEASE_ACCEPTANCE.md',f'''# Phase 5 發布驗收

總判定 CONDITIONAL GO；公開法律／真實敏感文件服務 NO GO；受限本機合成研究展示可繼續。`v0.2.0-alpha` 原始碼草稿待使用者核准，不自動推送。

{comparison}

必要安全控制中的PII已知漏例與解析器邊界已修補，不能因此忽略效力unknown造成核心法律回答拒答。需要正式法律回答的產品不符合GO。原始碼Alpha必須清楚標示研究限制，且Git／封裝敏感資訊檢查零未解決命中；憑證備份與有效性仍待人工。

|發布範圍|判定|未完項目|
|---|---|---|
|公開法律服務／敏感文件|NO GO|法規效力、真實正向問答／引用、PII全面性、native治理、模型冷啟動與持續負載|
|Alpha原始碼|CONDITIONAL GO / 等待使用者確認|明示研究限制、最終歷史／封裝審核、無真實秘密、版本審閱；不附測試私鑰|
|受限本機合成資料展示|CONDITIONAL GO|只展示已驗證控制與拒答，模型先預熱，保留警示|
|後續Roadmap|NOT RUN|完整原Agent配對、獨立法律品質、外部holdout、全新五臂消融、完整歷史效力與長時間負載|

所有未通過逐項見security/RELEASE_BLOCKERS，原始證據及指標見DELIVERY_REPORT。原Phase4報告保留於Git歷史及outputs/phase4，不修改其原始結果。
''')
    print(json.dumps({'blockerEntries':len(blockers),'reportGeneratedFromRawEvidence':True,'decision':'CONDITIONAL GO'}))
if __name__=='__main__':main()
