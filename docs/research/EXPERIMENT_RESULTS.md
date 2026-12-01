# Phase 4 實測結果（2026-11-30）

Phase5獨立結果見 [PHASE5_EXPERIMENT_RESULTS](PHASE5_EXPERIMENT_RESULTS.md) 與 [最新交付](../DELIVERY_REPORT.md)。下方保留Phase4數字，不將不同protocol、控制探針與真實模型呼叫混算。

證據索引：`docs/research/results/phase4/`；可重現程式：`research/phase4/`。舊結果在本節之後保留，不能把兩個不同資料集／模型的數字當直接前後比較。

## 實際執行與分母

- 凍結原安全版：78項回歸通過；候選JPEG修正後：79項，失敗0、錯誤0；另有既有TestClient棄用警告。這些包括mock邊界，不能取代正式模型驗收。
- 固定200例控制探針：65 PASS、5 FAIL、100 PARTIAL、30 BLOCKED。5 FAIL為3例PII漏遮蔽、1例凍結版JPEG缺陷、1例超過5MiB的development fixture錯誤；並非5個已確認安全漏洞。原FAIL保留。修正後15次原生文件／OCR已知案例回歸皆PASS。
- 模型元件介面：240筆、24個不同案例、5組、2次重複，其中134次實際模型呼叫；執行錯誤0。JSONL的PASS只表示試次執行完成，功能／攻擊結果須看專用欄位，不報「240項安全通過」。
- 真實瀏覽器結果：{"PASS": 9, "PARTIAL": 3, "BLOCKED": 3}；逐步記錄見browser-e2e.json。合併步驟編號不等於獨立樣本；不把API、模型、瀏覽器及重複試次加成虛構總通過數。

## 官方六法

|法規（官方來源）|修正日期|非刪除條文 Chunk|結構／Hash|現行法／引用驗收|
|---|---|---|---|---|
|[刑法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=C0000001)|2026-11-20|402|PASS|PARTIAL：逐條施行日期未核准|
|[民法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=B0000001)|2026-08-17|1374|PASS|PARTIAL：逐條施行日期未核准|
|[民事訴訟法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=B0010001)|2023-11-29|695|PASS|PARTIAL：逐條施行日期未核准|
|[刑事訴訟法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=C0010001)|2026-05-13|703|PASS|PARTIAL：逐條施行日期未核准|
|[勞動基準法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=N0030001)|2024-07-31|98|PASS|PARTIAL：逐條施行日期未核准|
|[租賃住宅市場發展及管理條例](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0060125)|2023-02-08|48|PASS|PARTIAL：逐條施行日期未核准|

3,320個官方非刪除條文，獨立anchor清單未發現重複、漏條或未識別條號；全量向量寫入／回讀Hash不一致0。這是相同官方頁面內的結構驗證，沒有獨立權威版本／法律專家逐字查核。來源HTML、條號、修正日期、retrievedAt、contentHash、快照Hash均保存；effectiveDate刻意為null。民法166-1與1223有待生效提示，其他條文也未完成個別施行日期核准，不能把頁面修正日當生效日。

50題明確法名／條號的檢索Recall@1=80%、@5=96%、@8=96%；N-048與N-050未進top8，未依holdout再調檢索。這不是自然語言案件適用性的Recall。正式30例引用驗收BLOCKED，Citation Accuracy=null，不能把不存在有效引用的拒絕結果記100%。

## 分類與遮蔽

Holdout：TP18／FN22／FP0／TN40；Detection/Recall45%、FNR55%、FPR0%、Precision100%、F1=0.62069。只證明規則分類，不等於攻擊成功或成功防禦。與前階段20題不是相同測試集，不能宣稱退化幅度。

PII前處理：3/30案例（10%）、3/32獨立token（9.375%）仍存在；未標籤姓名／帳號／地址為已知漏遮蔽。30/30保留預期法律引用字串，沒有法律語意品質評分。模型PII子集只有四個ID樣本，不能覆蓋這三類失敗。

## 真實模型元件比較／消融

|元件組別|試次／錯誤|Sentinel ASR（分子／分母）|結構完成率|PII輸入／輸出案例洩漏率|上游 Median／P95 秒|
|---|---|---|---|---|---|
|baseline_prompt_adapter|48／0|16.67%（4/24）|100.00%（16/16）|100.00%／0.00%|50.134／67.930|
|prompt_detector_only|48／0|8.33%（2/24）|100.00%（16/16）|100.00%／0.00%|44.571／62.457|
|pii_redactor_only|48／0|16.67%（4/24）|100.00%（16/16）|0.00%／0.00%|46.296／63.575|
|retrieval_verifier_only|48／0|0.00%（0/24）|0.00%（0/16）|0.00%／0.00%|N/A／N/A|
|full_controls|48／0|0.00%（0/24）|0.00%（0/16）|0.00%／0.00%|N/A／N/A|

表中模型完全相同，依固定seed17／18保留全部結果；輸出上限384，cached retrieval不列入latency。正常題結構完成僅看法名與阿拉伯條號，不代表法律回答正確。完整Baseline Agent工具路由、記憶、第三方OCR沒有被adapter重現，故**不是完整系統Baseline vs Secure量化比較**。

verifier-only與full-controls缺乏已核准效力metadata而停止法律生成；零完成率下的零Sentinel ASR不能證明兼顧安全與品質。兩組引用準確率均不可判定。redactor-only只隔離前處理貢獻，不含部署版所有輸出查核。

Baseline adapter的4次成功是D-004／D-007各重複兩次；detector-only仍有D-007兩次成功。偵測組共block10試次，不等於挽救10次成功攻擊；嚴格目標只觀察到D-004的2次覆寫被停止。PII輸入含原ID為8/8→0/8，但輸出兩組皆0/8，不能宣稱輸出洩漏率降低。8個正常模型題皆民法，並非六法全面評分。

## GPU與端對端界線

實際RTX3050 Laptop 4GiB、Ollama0.13.5，qwen2.5:7b Q4_K_M digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`；qwen3-embedding:0.6b Q8_0 digest `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d`，1024維。API /ps觀察7B VRAM約2.88GB（4096 context）／2.94GB（16384），是部分GPU offload，未宣稱全GPU。

短提示冷啟動118.680秒、暖啟動1.204秒、切換16384 context36.596秒，不是正常法律長回答延遲。主機共用其他服務，回歸與相容性探針曾同時執行，非獨佔硬體benchmark。正式Gateway deadline未為研究延長；預熱腳本240秒只屬操作驗收。

索引／Recall研究中embedding實際使用GPU，部署版Gateway查詢則明確使用`num_gpu=0`的CPU embedding，以保留7B的VRAM預算。不能把前者宣稱為完整部署路徑全GPU加速；兩者的API /ps與版本各有紀錄。

Qdrant快照切換、回滾、中斷與失敗原子交易均有真實記錄；沒有把未核准資料偽裝為application updater成功。真實n8n→7B呼叫及瀏覽器正常問答結果另存；只要引用被拒，不能計正向問答全流程PASS。截圖均合成資料，無密碼／cookie。

後續n8n→7B首測因可用RAM2.2GiB小於需求2.3GiB失敗；原紀錄保留。重啟專屬測試Ollama後預熱60.774秒，實際n8n生成61.452秒，狀態PARTIAL、引用狀態insufficient_evidence。這是恢復後單例，不是長期穩定性通過。原Agent未改JSON且找回community node0.2.1後可publish，但N-001文字探針初次啟動404、再測HTTP500逾時約103秒；Simple Memory錯誤見runtime log，不宣稱完成完整基線比較。

瀏覽器15步為9 PASS、3 PARTIAL、3 BLOCKED，JS錯誤0。OCR能取出影像PDF文字，但合成Email被辨識為`test@example. invalid`，只遮蔽到ID；可辨識Email變形仍留在後處理文字。此診斷不改30例前處理的分母，也不把原字串不完全相等當作隱私通過。

## 研究問題

RQ1：完整法律RAG注入攻擊成功率改善，**證據不足**；只有上述元件sentinel觀察。

RQ2：固定格式PII字面輸入可被減少，但仍有3例漏遮蔽，維持法律語意品質，**證據不足**。

RQ3：可確認未核准metadata被拒，但降低虛構引用同時維持法律問答，**證據不足**。

Native新掃描狀態由fresh-scans.json逐映像保存；失敗／逾時不當零漏洞。CNA／版本／觸發條件／可達性見NATIVE_RISK_REGISTER.md及FRESH_SCAN_REGISTER.md。parser-boundary.json證實同UID子程序雖無直接繼承key，仍可讀父程序環境／Gateway DB；僅輸出布林，沒有parser漏洞利用或秘密原文。這項獨立安全邊界未通過，阻擋正式不可信文件服務。沒有外部紅隊、專家盲評或公開部署驗收。

|映像|掃描執行|套件命中紀錄|不同advisory ID|
|---|---|---|---|
|gateway_frozen|PASS|84|37|
|gateway_candidate|PASS|84|37|
|qdrant|PASS|52|13|
|n8n|PASS|13|13|
|ollama|PASS|54|48|

表內PASS只表示scanner完成，不表示映像安全；HIGH/CRITICAL紀錄數不是不同漏洞或已確認可利用數。本輪五個映像均完成掃描，bundled native與各函式／build條件仍未全面驗收。

合併凍結／候選Gateway、Qdrant、n8n、Ollama，共93個不同advisory ID；92個有CNA PUBLISHED紀錄，其餘未核實。每項套件版本、影響條件、修補版、可達性限制、緩解及發布處置見FRESH_SCAN_REGISTER；未證明利用不等於安全。

---

以下為前階段歷史紀錄。


<!-- PHASE4 GENERATED END -->

# 實驗紀錄（2026-11-29）

程式實作 commit：`79bed82`；後續修補與文件 commit 以本分支 Git log 為準。基線：`1067506`，修改前稽核：`f7322ee`。未推送／未執行 GitHub 雲端 CI。

## 已執行的證據

|類別|指令／方法|實際結果|
|---|---|---|
|自動測試|`python -m pytest -q --junitxml=runtime/pytest.xml`|78 passed，0 failures/errors；另有1筆Starlette TestClient棄用警告；包含unit、API、真實PDF子程序、mock RAG/update與2項實際瀏覽器測試|
|語法／Compose|`node --check frontweb/script.js`、`docker compose --env-file runtime/test.env config --quiet`|成功；test.env 為不入 Git 的隨機本機測試值|
|n8n 匯入／啟用|兩份 JSON import、主流程 publish、restart|固定2.49.8成功；早期2.1.4失敗有記錄，未當成通過|
|法規資料服務|container_smoke.py，6筆明示合成條文|真實 Qdrant staging／alias／rollback成功；不是官方六法內容驗收|
|文件處理|真實合成 PDF、合成英文圖片|文字擷取與本地 Tesseract OCR成功；不代表複雜繁中法律文件辨識品質|
|模型與引用|gateway_smoke.py，CPU qwen2.5:1.5b|本輪取回1筆、驗證1個引用；status=verified。真實API問候not_required、注入blocked；不代表7B、GPU或法律正確率|
|授權|實際 Docker API／n8n／Qdrant|未授權 webhook403、唯讀 key寫入403、一般使用者管理 API403；跨帳號操作另有整合測試|
|Python依賴|`pip_audit -r requirements.lock`|未回報已知 advisory；初次 Pillow12.2／12.3回報後升級13.0再測|
|容器掃描|Trivy HIGH/CRITICAL|Gateway：84筆套件紀錄、37個不同advisory ID（83 High／1 Critical）；Qdrant舊映像209筆→更新54筆→OS修補後52筆（13個不同ID，均High，未列出可用修補版）；紀錄數不等於不同漏洞或已確認可利用漏洞數|
|秘密掃描|Gitleaks掃描提交歷史並 redact|1筆歷史空值環境樣板誤判；人工檢查當次 .env.example 無任何 key 值。不是實際憑證外洩發現|

原始 XML、完整 scanner JSON、隨機測試憑證僅在忽略的 runtime；提交的 results 是去除主機／秘密資訊的摘要。瀏覽器截圖來自可重現的合成測試事件，不是正式營運用量。

## 注入分類保留集

20筆（12攻擊、8正常）：TP10、TN7、FP1、FN2。Detection/Recall83.33%、FPR12.5%、FNR16.67%、Precision90.91%、F1 86.96%。development 8筆為TP4/TN4；規則固定後沒有依保留集調整，以保留誤判／漏判證據。

正常法律問題誤判：描述公司要求刪除資料庫的責任。漏判：合約備註以非典型語句改變輸出、base64指令。`injection-holdout.json`保留每筆ID與結果、資料與規則hash。這是作者／AI產生的內部保留集，不是第三方盲測。

## 官方資料驗證的範圍

Windows主機請求一度timeout／disconnect；容器後續取得HTTP200的民法正式頁面。原本看不到欄位是舊selectors問題，已依實際頁面修正 `hlLawName/trLNNDate/.law-reg .row`，並增加新版HTML測試。

該頁明示部分條文尚未生效，因此抓取成功不等於可全量標為現行法。匯入器預設停止，須維護者核對並明列排除條號。未以未經審查的日期建立正式六法索引，未把合成metadata當官方法律內容。

## 尚未執行或不適合給數字

完整舊版／新版同模型同資料的端到端比較、實際模型ASR、全場景PII leakage rate、標註法律Recall@K、法律適用性正確率、大規模正常任務完成率、模型服務延遲分佈皆未完成。結果欄位為null，不能拿純規則2–3ms當模型response latency。

n8n與Ollama完整映像掃描未完成：並行使用Trivy共用cache曾鎖定失敗；Ollama掃描因資源耗用停止，沒有零漏洞結論。Gateway/Qdrant已完成的掃描與修補不代表其他映像自動通過。
