# 修改前資安稽核

## Phase 5 修補增補（2026-11-30）

已知P-026／027／028漏遮蔽以正規化比對視圖與原始位置替換修補，涵蓋OCR Email空白；新增API→模型輸入→儲存／事件的控制回歸。這是模式偵測，並非全面PII辨識保證。原始Phase4失敗不改寫。

Gateway已改用固定Unix Socket呼叫UID10002、network none、唯讀root的Parser容器；無Gateway DB／憑證掛載，實測權限、cgroup、無外網及暫存清理。這修補先前同UID子程序可見敏感父環境的邊界，不宣稱已證明或排除native RCE。Ollama／n8n／Gateway限制並行，但冷啟動與共用主機RAM仍需保留PARTIAL。

原五FAIL逐項與所有未完成結果見 [阻擋清單](RELEASE_BLOCKERS.md)；新實驗不取代 [Phase4原始證據](../research/results/phase4/)。所有最新實測、原生映像掃描與發布範圍以 [Phase5交付](../DELIVERY_REPORT.md) 為準。

## Phase 4 驗收增補（2026-11-30）

本次凍結實驗組為ee079c5，不改下方Baseline觀察。發現合法JPEG在`gateway/file_worker.py`直接讀取不存在的`JpegImageFile.n_frames`而被拒，屬可用性／相容性缺陷，不是任意程式執行。候選586a2e1改為`getattr(img, 'n_frames', 1)`；保留解碼、像素、動畫、deadline及資源限制。完整79項回歸與15次真實native文件／OCR已知案例驗證另存，沒有以holdout重跑宣稱新泛化。

固定30個PII案例中未標籤姓名、帳號、地址3例仍存在，這是已確認的遮蔽覆蓋不足；未傳送真實個資、未宣稱第三方資料外洩事件。新holdout分類TP18/FN22/FP0/TN40，只支持分類結論，不能等同模型防禦成敗。錯誤F-020 fixture超過既有5MiB限制而被拒，並非OCR產品失效，勘誤與原FAIL均保留。

已建立官方文字研究索引但未核准逐條效力日期，正式法律答案被停止；不能列為正向核心功能PASS。37個既有CVE ID逐項查核CNA（36 PUBLISHED、1未核實），未確認利用；當前版本／函式條件、掃描限制與發布處置見NATIVE_RISK_REGISTER、runtime-inventory及fresh-scans。Tesseract模型檔、infocmp及tiffcrop條件與HTTP上傳路徑分開判斷。

舊3個暫存憑證檔仍在，未輸出值、未重試政策阻擋的刪除。唯讀Git／封存／容器值比對沒有命中不代表備份或過去程序未讀取；處理見TEMP_CREDENTIAL_HANDLING。完整狀態以RELEASE_ACCEPTANCE為準，未取得正式公開發布GO。

另以相同UID／worker環境白名單的子程序做唯讀權限檢查：直接環境無gateway key，但可讀父程序環境中的該名稱及Gateway DB。只記錄布林，不輸出任何秘密值；沒有執行PDF/native exploit。此證據確認目前程序資源限制沒有隔離服務秘密／DB，已列正式不可信文件服務阻擋與後續設計需求，詳見parser-boundary.json及RESIDUAL_RISKS。

---

基線：`1067506`，2026-11-29。只檢查本 fork 的原始碼與本機合成測試；沒有對上游或公開服務進行攻擊。下列「確認」表示設定／程式路徑可確認，不表示已在他人部署成功利用。

|ID／分類／等級|證據（基線）|成因、前提、影響|修補與驗證|狀態|
|---|---|---|---|---|
|S01 Webhook 授權缺失；CWE-306、API2；高|n8n/n8n.json `Webhook.parameters`；frontweb/script.js `WEBHOOK_URL`|入口未配置 authentication；可連線該埠者可消耗 OCR／LLM。既有 loopback 降低遠端可達性|Gateway 個別帳號、n8n headerAuth、移除預設 n8n 發布埠；未登入及直接 webhook 測試|確認設定缺失；待修補|
|S02 對話隔離；CWE-639、API1；高|`Simple Memory1.sessionKey = $json.body.sessionId`|持有或猜中別人的 sessionId 者可能共用記憶；前端 UUID 不是授權|伺服器產生 ID、SQLite owner 查核、跨帳號測試|確認未查 owner；實際洩漏待原服務重現|
|S03 注入與強制檢索缺失；LLM01/06/09；高|`AI Agent1.text/systemMessage`、工具連線|不可信 PDF／檢索片段與問題同送 agent；檢索可被模型跳過，引用無獨立比對|規則偵測、資料區隔、無工具生成、程式先檢索、引用驗證；合成攻擊測試|確認設計風險；模型 ASR 未量測|
|S04 文件外傳與個資；CWE-359、LLM02；高|`pdf/image` Mistral 節點、script.js localStorage|原始文件先離機，無同意／遮蔽；瀏覽器持久保存原文|本地 OCR、輸入／輸出遮蔽、伺服器記憶期限、取消持久前端記憶；PII 測試|確認資料流；無真實文件測試|
|S05 上傳驗證不足；CWE-434、API4；中|`Switch` 僅依 `$binary.data.mimeType`|偽造 MIME、大檔、多頁或解析炸彈耗資源|副檔名／MIME／signature／解碼交叉驗證、限量、子程序 timeout；合成文件測試|確認控制缺失|
|S06 更新破壞可用性；CWE-400、LLM04；高|`Schedule Trigger2 → Delete Collection → Create Collection`|排程先刪正常資料；抓取失敗造成空庫|完整來源驗證後建立新版、count 驗證、原子 alias 切換、回滾；mock 失敗測試|確認流程風險|
|S07 缺少來源版本；LLM04/09；中|`Code in JavaScript`、sub.json `Recursive Character Text Splitter`|已有條文 regex 切塊，但後續 2000 字切割，metadata 缺網址／日期／hash|完整條文 payload、官方白名單、version、hash；不把 hash 當來源證明|確認資料品質缺口|
|S08 容器與濫用；API4/8；中|docker-compose.yml images／ports／environment|image 未 pin，服務未設 API key、資源／權限限制；四埠已有 loopback 修補|版本 pin、內部網路、讀取專用 key、cap_drop、limits、healthcheck、rate limit|確認設定缺口；套件 CVE 尚待掃描|
|S09 輸出處理；CWE-79、LLM05；低|script.js `formatText/escapeHtml`、檔名處理|原版已 escape 文字與檔名，未發現此處可確認 XSS|沿用文字 DOM sink、加入 CSP 與惡意回覆測試|反證：不可將已 escape 的位置列作新 XSS|
|S10 憑證與日誌；LLM02；中|workflow credentials 為參照 ID；pinData 有法條樣本|未看到匯出的實際 API key；execution 保存可能含原文（取決部署設定）|移除舊 export 個人 instance／credential references；停用 execution 內容保存、allowlist 安全事件|未確認秘密洩漏；日誌屬條件性風險|

STRIDE：S01/S02 對應 Spoofing/Elevation；S03/S06/S07 Tampering；S04 Information disclosure；S05/S08 DoS；原版缺結構化安全事件造成 Repudiation。工作站管理者、Docker daemon 與 n8n 管理員屬信任根，不假設本次能防禦主機失陷。

修補狀態與實際測試記錄見 `docs/research/EXPERIMENT_RESULTS.md`；這份基線稽核保留修改前觀察。OWASP 對應是分類，並非認證或 CVE。
