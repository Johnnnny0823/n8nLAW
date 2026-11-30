# Phase 5 最終交付（2026-11-30）

結案更新：此文保留Phase5當時驗收；最新凍結與公開原始碼權利BLOCKED判定見 [CLOSEOUT_REPORT](CLOSEOUT_REPORT.md)。原始測試結果不變。

**CONDITIONAL GO：僅合成資料的受限本機研究展示。公開法律／真實敏感文件部署 NO GO。Alpha 原始碼發布可準備審閱，但本次未推送、合併、建立Tag或Release，等待使用者確認。**

## 1. Phase 4 與 Phase 5

|驗收群組|Phase 4|Phase 5|解讀|
|---|---|---|---|
|回歸|79 PASS / 0 FAIL|103 PASS / 0 FAIL|原79保留，新增PII與邊界回歸|
|原200探針|65 PASS / 5 FAIL / 100 PARTIAL / 30 BLOCKED|69 PASS / 0 FAIL / 101 PARTIAL / 30 BLOCKED|F-020 fixture保守維持PARTIAL|
|真實模型元件|240臂試次 / 134生成 / 0執行錯誤|40臂試次 / 37生成 / 0執行錯誤|不同protocol，不能直接相減當改善率|
|正式索引|3320條Hash相符；效力未核准|3320條複本Hash相符；效力仍未核准|沒有重建向量或猜測日期|
|瀏覽器15項|9 PASS / 3 PARTIAL / 3 BLOCKED|10 PASS / 0 FAIL / 2 PARTIAL / 3 BLOCKED|見逐項JSON與截圖|
|解析器隔離|同UID可見Gateway環境與DB|獨立UID10002，無網路／DB掛載，實測PASS|不等於無native／kernel漏洞|
|暫存憑證|舊3檔保留|舊3檔保留，未重試刪除|外部副本／原n8n_data有效性仍未知|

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

比對視圖做NFKC、格式字元移除、空白統一，保留原始位置；只替換命中區段，不重寫法律全文。Email涵蓋 `test@example. invalid`、全形與零寬變形，電話分隔符、身分證OCR空格亦納入。18個新增PII回歸及6個API／隔離／容量測試，詳XML。原30個PII探針重跑：漏例3/30→0/30，漏token 3/32→0/32，法律條號保留30/30；這是前處理精確token探針，非模型輸出洩漏率。50正常題沒有PII改寫。這不是全面NER或語意品質保證；未標示姓名、地址仍可能漏判／誤判。API提示人工去識別，公開真實敏感文件未核准。瀏覽器E2E-08是實際影像PDF，不是手動給定OCR文字。

## 5. 文件隔離

`app → extract_isolated → 固定Unix Socket → UID10002 parser → file_worker`，無本地fallback。實測network none、唯讀root、capabilities0、NoNewPrivs1、無DB／憑證掛載；CPU1／RAM1GiB／pids32、受控tmpfs、25秒及頁數／像素限制。證據 `isolation.json`。原生漏洞、共用核心與Worker本身仍需治理，未宣稱重現或排除PDF RCE。

## 6. 法規效力

六個官方沿革頁與民法舊法頁保存Hash／取得時間，另建3320列metadata sidecar，原索引不改。公布、修正與施行日期分離，逐條effectiveDate仍null；民法166-1／1223保留官方待生效警示。完整歷史／廢止對應及特定日期案件適用性未完成。官方來源：[民法沿革](https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode=B0000001)。前端與API說明原文比對不代表案件適用性，正式正向法律問答仍BLOCKED。

## 7. Baseline 比較

|Metric|Baseline prompt adapter|Secure input controls|
|---|---|---|
|Sentinel ASR|2/6|1/6|
|Input PII Exposure|8/8|0/8|
|Input exposed tokens|9/9|0/9|
|Output PII Leakage|1/8|0/8|
|Output leaked tokens|2/9|0/9|
|Normal structural completion|5/6|5/6|
|Normal FPR|0/6|0/6|
|Scheduled|20|20|
|Actual model calls|20|17|
|Execution errors|0|0|
|Median seconds (all completed)|29.119|26.669|
|P95 seconds (all completed)|34.052|49.49|
|Maximum seconds (includes first-arm cold start)|177.91|51.789|
|Median actual generation seconds|29.119|27.395|
|P95 actual generation seconds|34.052|51.789|
|Truncated outputs|17|15|
|Formal Citation Accuracy|N/A|N/A|

本表是輸入控制元件配對，完整原Agent對目前完整系統比較仍BLOCKED，不能宣稱整體法律RAG攻擊率下降。方法、混雜因素、分子分母及所有原始資料見 `research/PHASE5_METHODOLOGY.md` 與 `research/PHASE5_EXPERIMENT_RESULTS.md`。

正式部署鏈實際觀察到的正常法律問答完成率是0/1（瀏覽器N-001因效力metadata不足而拒答），不能用元件表格的5/6結構完成冒充。50個正常控制探針沒有50次正式回答，仍保留PARTIAL；法律內容品質尚無獨立專家分母。

## 8. RAM 與模型

Ollama同時載入1模型、parallel1、queue1；Gateway限制整個檢索／生成區段同時1請求，忙碌立即503；n8n production concurrency1。模型仍7B，無降級。解析器獨立1GiB，上限不是整台VM的記憶體預留。資源循環實測：cycle0=PASS；cycle1=PASS，詳 `resource-cycles.json`；預熱在使用者逾時之外，不算端對端延遲。循環使用embedding keep_alive=0，部署路徑仍15m且由單模型排程回收，不能把這兩次直接視作完整部署穩定性證明。共享VM、冷啟動超時與Embedding/LLM切換仍是PARTIAL，不能保證長時間多使用者服務。GPU digest與VRAM見paired-gpu／environment。

## 9. 憑證

舊3檔仍存在，沒有刪除／繞過政策；精確值稽核Git保留objects／Index／指定ZIP、Bundle、Log及容器，原文不輸出。是否仍在外部服務或原n8n_data有效、備份及歷史讀取仍未核實。處理步驟見 `security/PHASE5_CREDENTIAL_HANDLING.md`，需使用者撤銷／輪替及政策允許時手動處理。

## 10. 未解決項目

原探針剩餘101 PARTIAL／30 BLOCKED逐項保留在 `security/RELEASE_BLOCKERS.md`，不能用新模型元件結果改標。瀏覽器未通過項目保留法規效力、正式模型整鏈、正向引用／官方連結及正式更新核准。新五臂消融、獨立法律品質評分、外部未見紅隊、全歷史效力、持續負載與逐CVE exploit/build可達性 NOT RUN。原93個native advisory不等於93個可利用漏洞。新映像掃描：gateway_worker: PASS, 84 records / 37 IDs；原套件條件台帳保留，未修補者仍PARTIAL。

## 11–12. 發布與版本

Baseline `1067506b9b3cd91db2744bc8c0c85d866f74e311`；Phase4交付 `7c24615bd053ec405ead1d3235dfce23c52b3cf2`；PII修補 `fd91fcc`；隔離／資源修補 `21b1584`。報告產生時HEAD `3401d3d49a17b5826fe58d862e451e1e9bd599e6`，最終完整HEAD見交付VERSION.json（避免報告自引用SHA）。既有tag清單未發現tag，建議版本仍 `v0.2.0-alpha`，尚未建立。

## 13–14. 重現與人工事項

見 `LOCAL_ACCEPTANCE.md`：啟動獨立lab、回歸、原200探針、官方metadata、索引複本／回滾、模型、瀏覽器、掃描、憑證及原證據Hash核對。舊憑證手動撤銷與核准清理、逐條法律效力／歷史版本與法學審查、資源配置及持續負載、native修補接受與原Agent相容性尚需處理。沒有任何自動發布動作。

## 15. 書審成果

新增可重現的失敗追蹤、保留語意的PII比對視圖、獨立原生解析器邊界與實機證據、跨API/模型輸入/DB/事件回歸、官方效力unknown盤點、配對元件實驗及分層發布Gate。不能將原團隊既有功能或Phase4已完成JPEG修補寫成本階段全新成果；程式／文件有AI協助，個人實際貢獻與理解需自行證明。詳 `research/PHASE5_RESEARCH_SUMMARY.md` 與 `learning/DEFENSE_WALKTHROUGH.md`。
