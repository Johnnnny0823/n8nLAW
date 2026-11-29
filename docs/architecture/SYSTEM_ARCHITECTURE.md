# 架構與資料流

基線 `1067506`：靜態 HTML/JS → 無驗證 Webhook → Mistral OCR／AI Agent → 可選 Qdrant tools → 回覆；Simple Memory 由前端 sessionId 分區。排程先刪除原 collection，再爬取六法、Google Drive 暫存、條文初切＋2000 字 splitter 入庫。

安全版：

```mermaid
flowchart LR
    U["瀏覽器"] --> G["Gateway 登入與限流"]
    G --> F["限時本地文件解析"]
    F --> P["注入檢查與個資遮蔽"]
    G --> P
    P --> R["強制檢索與證據篩選"]
    R --> Q["Qdrant 唯讀查詢"]
    R --> N["驗證過的 n8n Webhook"]
    N --> O["Ollama 無工具生成"]
    O --> N
    N --> V["引用驗證與輸出遮蔽"]
    V --> U
    G --> S["SQLite 記憶與事件"]
    A["維護者 CLI"] --> W["來源白名單與版本審查"]
    W --> B["建立新 Collection"]
    B --> Q
```

`gateway/app.py:create_app` 提供同源前端與 API，不再支援直接開 file:// 頁面。個別帳號使用 scrypt hash；Cookie 是隨機 session token，伺服器只存 token hash。`Store.owns` 將前端對話 ID 綁到帳號。登出使登入 token 失效；刪除對話／全部對話是獨立操作。

`gateway/files.py:extract` 不使用客戶檔名建立路徑。TemporaryDirectory 內用固定名稱，子程序 `file_worker` 驗證與解析；輸入最多 5 MiB，PDF 最多 10 頁、圖片 800 萬像素，25 秒期限。PDF 純文字直接讀取，掃描頁與圖片使用本地 Tesseract 繁中／英文。無 OCR 雲端 fallback。Gateway 每個程序最多 4 個在途請求；目前只支援單 worker 部署。

`Pipeline.retrieve` 一律先處理法律／不確定問題。只有精確問候／操作說明白名單略過。Ollama embedding → Qdrant `legal_current` alias，score threshold .45、top 8；具體法律名稱採 exact metadata filter。這個 threshold 未經人類標註調校，不宣稱高檢索品質。舊版缺完整 metadata 的 collection 不能直接作已驗證證據。

`validate_article` 檢查六法名稱、精確官方 URL／pcode、條號、文字 hash、版本、已審查生效日期、擷取時間在 30 天內、非刪除、注入與 PII 規則。hash 只能防意外變更；擁有 Qdrant 寫入權限者仍可偽造 payload，因此寫入憑證只給維護程序。

`Pipeline.generate` 將 question/document/evidence/history 放在 user JSON 資料區，system prompt 另列。JSON 區隔降低混淆但不是硬性模型隔離；硬邊界來自無 tools、固定 Ollama URL、n8n 無寫入 key、API owner 與角色查核。先前 assistant 回覆不能取代本輪檢索證據。

`verify_generation` 獨立於 LLM：模型優先只選本輪 E0–E7 證據代碼，伺服器直接附上 canonical 法律名／條號／完整原文；亦接受明列這三者的物件並逐字比對。來源 URL／版本由證據補入，不採信模型自報 verified。JSON 格式不合、無引用、錯引用、未知證據代碼、未登錄條號或中文條號等未支援格式時，整份回答停止呈現。嚴格策略可能降低正常完成率；不代表案件適用性、完整法律意見或未失效的官方保證。

記憶最多 12 則，24 小時後清除；事件保留 7 天，週期每 60 秒及存取時 purge。資料存 SQLite 適合本機單節點研究，未導入 PostgreSQL，避免沒有需求的資料庫遷移。SQLite WAL／磁碟殘留與主機備份不是加密刪除。OCR 額外限制同時一份文件，避免4個768 MiB子程序超過容器1 GiB上限；子程序只繼承必要PATH／OCR環境，不傳遞帳號與服務secret。

網路：預設僅 Gateway `127.0.0.1:8088` 發布；n8n/Ollama/Qdrant 只在 internal 網路。Gateway 同時接 edge，維護程序有 source_egress。主機與 Docker 管理員是信任根。HTTP 只適合本機；公開部署需另配置 TLS、Secure Cookie、登入生命週期與共享限流。管理 override 僅把 n8n editor 綁到 `127.0.0.1:5679`，維護後關閉。
