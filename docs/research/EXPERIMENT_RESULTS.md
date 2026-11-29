# 實驗紀錄（2026-11-29）

程式實作 commit：`79bed82`；後續修補與文件 commit 以本分支 Git log 為準。基線：`1067506`，修改前稽核：`f7322ee`。未推送／未執行 GitHub 雲端 CI。

## 已執行的證據

|類別|指令／方法|實際結果|
|---|---|---|
|自動測試|`python -m pytest -q --junitxml=runtime/pytest.xml`|77 passed，0 failures/errors；另有1筆Starlette TestClient棄用警告；包含unit、API、真實PDF子程序、mock RAG/update與2項實際瀏覽器測試|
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
