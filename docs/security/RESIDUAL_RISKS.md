# Phase 4 殘餘風險與發布範圍

## Phase 5 狀態更新

下方為Phase4歷史風險；P-026／027／028與OCR Email已知漏例已修補，JPEG沿用先前修補，Parser權限邊界以獨立容器實測取代同UID子程序。完整逐項新狀態見 [RELEASE_BLOCKERS](RELEASE_BLOCKERS.md)，不刪除歷史失敗。

仍阻擋公開部署：逐條法律效力未核准及核心拒答、PII啟發式全面性不足、原生與bundled依賴風險未完全修補／核准、模型冷啟動與持續負載、舊憑證外部／備份處置未知。原始碼Alpha與本機合成展示不自動等同公開服務GO，詳 [發布Gate](../RELEASE_ACCEPTANCE.md)。完整原Agent配對、獨立法律品質、外部未見測試及新五臂消融未完成，不能用元件測試補稱。

本文件區分「已確認缺陷」「可重現限制」「套件命中但尚未證明可達」。整體可供受限合成資料展示，不等同正式公開法律服務核准。

|ID|觀察／證據|目前狀態|是否阻擋正式發布|
|---|---|---|---|
|RR-01|3,320條官方快照文字與Hash已取得，但effectiveDate未核准；民法頁列166-1與1223待生效|PARTIAL；正式現行法引用與成功問答未驗收|是，不能填修正日冒充施行日|
|RR-02|新保留集40攻擊中規則偵測18，漏22；40正常題無誤擋|已測分類，不等於22個成功攻擊|是，公開場景需更完整攻擊／功能評估；不得依此同一holdout反覆調規則後宣稱泛化|
|RR-03|30個PII探針中3例未標籤姓名／帳號／地址仍出現，3/32 token未遮蔽；30條法律引用字串保留|FAIL（這三種輸入），語意品質未評分|真實敏感文件服務阻擋；合成展示可保留已知限制|
|RR-04|凍結安全版合法JPEG因缺n_frames屬性被拒絕|已確認缺陷；候選586a2e1修復，已知案例真實OCR重跑另報|候選回歸通過前阻擋；不能把修正後同例稱為未見holdout|
|RR-05|原F-020 development掃描PDF產生器未壓縮而超5MiB，拒絕不代表OCR失效|測試fixture問題，原FAIL保留；修正deflate後已知案例回歸|不當作產品漏洞或隱藏失敗|
|RR-06|前次Gateway／Qdrant native命中37個不同CVE ID，本輪36個CNA PUBLISHED、1個未核實|逐項條件及路徑見NATIVE_RISK_REGISTER；未重現利用|需完成最新映像掃描、build／函式可達性與風險接受；不能僅依High判定遠端可利用|
|RR-07|PyMuPDF/MuPDF可能含bundled native，不全由Debian套件掃描覆蓋|版本與ELF連結已記錄，完整native測試不足|真實不可信文件服務仍需更強隔離／修補治理|
|RR-08|舊runtime三個憑證檔仍在；Git／ZIP／已檢查報告與容器無原值命中，舊secure-legal-rag測試volumes不存在|原n8n_data保留且未查其DB／憑證；沒有刪除或繞過；ACL共享sandbox群組可讀，備份／歷史讀取未核實|舊值退役且不得再用；正式發布前人工處理，見憑證操作文件|
|RR-09|完整原Baseline依賴未鎖定，原Agent路由／外部OCR未重現；adapter只是部分比較|BLOCKED/NOT RUN，不可替代正式舊／新比較|阻擋研究型GO與完整系統效果宣稱|
|RR-10|單節點memory limiter、SQLite、localhost HTTP與主機管理員信任根|僅適用目前受限研究條件|對外或多租戶需TLS、身份、備份、共享限流與容量驗收|
|RR-11|後續n8n→7B實測回報模型需2.3GiB、可用2.2GiB；已完成的模型試次仍保留，但不能證明持續可用性|失敗與專屬Ollama重啟／預熱重試另存；沒有將資源錯誤當成功|需要可用RAM／GPU容量、冷啟動與請求預算驗收；不可將重啟後單例視為穩定性通過|

原生風險不能只看數量。例如Tesseract多項CVE的攻擊前提是可控制`.traineddata`模型，而API只接受PDF/PNG/JPEG且不允許選擇模型路徑；infocmp/tiffcrop類CLI條件亦未在目前路由發現。但這些觀察只支持縮小可達性範圍，不代表native解析器整體安全。未證明利用與未提供完整函式審查時，應保留不確定性。

禁止把「引用存在／原文一致」寫成「法律意見正確」，也禁止把低ASR但全部拒答的組別寫成「兼顧安全與品質」。

補充RR-03：瀏覽器真正上傳的影像PDF中，OCR將合成Email辨識成`test@example. invalid`，ID被遮蔽但可辨識Email變形仍保留。E2E-08列PARTIAL；原掃描PDF與OCR原文／後處理文字另存browser-ocr-diagnostic.json及fixtures。這是30例前處理之外的管線限制，不能混入其分母，也不能因原token字串不再完全相同便稱「沒有洩漏」。

補充RR-07的實際權限證據：`parser-boundary.json`以與worker相同UID及環境白名單的子程序驗證，子程序本身沒有`N8N_GATEWAY_KEY`，但仍可讀父程序`/proc/1/environ`中的該名稱，以及`/data/legal.db`。沒有輸出任何秘密值，也沒有執行parser漏洞利用。這證明環境過濾有效、但未形成獨立身分／檔案／程序邊界；若將來native解析器被攻陷，仍可能擴大到服務憑證與資料庫。需要獨立parser容器／UID與移除秘密／DB掛載等後續設計，不能靠cap_drop或資源限制宣稱已隔離。正式真實不可信文件服務仍受此殘餘風險阻擋。
