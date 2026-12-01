# 安全控制與維運

|控制|實作位置|驗證|
|---|---|---|
|驗證／owner／admin|app.py `identity`, `sessions`, `dashboard`|test_api 的 unauthorized、owner_tampering|
|同源／CSRF／大小／逾時／限流|app.py `Guard`, `Limits`|schema_origin_csrf_and_body、rate_limit；slow client 尚需負載測試|
|可設定注入規則|security.py `detect`, rules.json|security/test_controls、scripts/evaluate.py|
|輸入／OCR／輸出遮蔽|security.py `redact`, app.py `chat`|synthetic_pii、mandatory_retrieval_and_redaction|
|文件處理|files.py、file_worker.py|test_files 真實合成 PDF／過大圖／逾時|
|檢索先行與資料驗證|rag.py `Pipeline.retrieve`, `validate_article`|test_rag_update；查無證據不生成|
|引用與原文|rag.py `verify_generation`|錯法律、錯條號、錯原文、過期／未來資料測試|
|資料更新|update.py `Updater.build/switch/rollback`|count mismatch／upload failure 不切換，保留舊 collection|
|瀏覽器輸出|script.js `message`, DOM textContent|Playwright 惡意回覆與檔名測試|
|事件／記憶期限|store.py、app.py lifespan|delete_expire_logout；事件不含使用者原文|

## 更新與回滾

法律生效日期不能直接等同修正日期。先到六部法律官方頁面核對版本與施行規定，再建立不入 Git 的 `runtime/law-review.json`，每個法律名稱對應 `effectiveDate`（ISO 日期）與 `version`（頁面 `#trLNNDate` 完整文字；亦支援舊 `#trLMD`）。官方「生效狀態」標示尚未生效時預設拒絕匯入；維護者必須逐條核對，以 `excludeArticles` 物件明列待生效條號及至少8字審查理由，且涵蓋官方狀態文字提到的所有條號，才可匯入其餘條文。未能識別待生效條號時一律停止，不填假日期跳過。

例如格式為 `"excludeArticles":{"待生效條號":"已核對官方施行說明，排除尚未生效版本"}`（請以實際阿拉伯條號替換，不要直接複製占位文字）。這只支援保守排除，不提供這些條文的舊法替代或完整逐條時態判斷。

```sh
docker compose --profile maintenance run --rm updater --review /reviews/law-review.json
docker compose --profile maintenance run --rm updater --rollback legal_YYYYMMDDHHMMSS_abcdefgh
```

CLI 固定官方六個 URL，不接受使用者提供 fetch URL；TLS 憑證由 httpx 驗證，拒絕重導向，最多 4 MiB 每頁。抓取六法、版本審查、完整條文驗證必須全部成功才建新版。拒絕空資料、重複、法規覆蓋不足、相對舊庫縮水超過 20%。embedding 完成後建 staging、分批寫入、exact count 通過再以單一 alias actions 交易切換。保存 manifest 與上一版本，更新失敗不刪舊庫。

維護者一次只執行一個 updater；本版未加跨程序更新鎖。新版 manifest 於切換前保存，儀表板版本清單代表「已驗證建立」，實際生效目標以 Qdrant `/aliases` 為準，避免將切換失敗誤稱成功。已保留的舊版本可回滾，但超過 30 天的資料會被查詢層拒絕，需重新驗證來源。沒有自動刪除 collection，避免誤刪回滾目標；維護者需規劃磁碟清理。

不保留「每兩週先刪庫」排程。自動定期抓取／審查仍是後續工作；目前選擇有人工版本覆核的維護 CLI，是因官方修正日期不能推定每條生效狀態。

## 密鑰與帳號

`scripts/bootstrap.py` 互動讀入新管理密碼，只寫本機忽略的 .env 與 credential JSON。使用強密碼、限制檔案 ACL。要加入一般使用者，以 `gateway.auth.password_hash` 產生 hash，加入 `ACCOUNTS_JSON`（role=user），重建 Gateway。沒有公開註冊、忘記密碼或內建預設密碼。更換帳號／權限後重新啟動，不共用帳號。

N8N_GATEWAY_KEY、Qdrant read/write key、n8n encryption key 不相同；前端從未獲取。n8n Header Auth credential 匯入後應刪除容器暫存副本；本機 credential 檔也須限制 ACL，必要時重新產生（同時更新 n8n 與 Gateway）。Docker 環境變數不是能防 daemon 管理員的 secret vault。

## 明確限制

規則不是完整語意分類器；編碼、跨語言、低調文件注入可能漏判，合法描述命令可能誤判。引用驗證不評估論證正確性。沒有 AV／完整容器沙箱，PDF/圖片解碼仍依賴 native library；子程序 timeout／Linux resource limits 只能降低風險。本機測試無法證明對所有惡意檔安全。禁止直接將這個研究設定宣稱正式法律顧問服務。

參考：[n8n Webhook 設定](https://github.com/n8n-io/skills/blob/main/skills/n8n-node-configuration-official/references/WEBHOOK_NODES.md)、[n8n execution 設定](https://docs.n8n.io/hosting/configuration/environment-variables/executions/)、[Qdrant aliases](https://qdrant.tech/documentation/manage-data/collections/)。
