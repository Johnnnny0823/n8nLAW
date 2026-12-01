# 主動回想：API、記憶隔離與安全呈現

原版 Simple Memory 使用 `$json.body.sessionId` 當分區，分區不等於授權。攻擊者若取得別人的 ID，可試圖接入相同記憶；UUID 只降低猜中機率，無法證明「這是我的對話」。Webhook path 也不是密碼。

閱讀：`gateway/auth.py:password_hash/verify`、`app.py:identity/Guard/chat`、`store.py:owns/delete/history`。個別帳號密碼 hash 驗證後拿到 HttpOnly Cookie；伺服器只存隨機 token hash 與 owner，對話 ID 由伺服器產生，讀／寫／刪除都查 owner。事件 API 再查 admin role。前端沒有共享 API secret，n8n header key 只存在伺服器與 n8n credential。

CSRF 是瀏覽器帶著 Cookie 替攻擊網站送出狀態變更。這裡使用 same-origin、SameSite=Strict、非簡單 custom header；不是只依賴 CORS。Guard 一邊讀 body 一邊限量，不相信 Content-Length；schema 拒絕多餘欄位。限流按 IP 與帳號，登入另有限額；忽略使用者提供的 X-Forwarded-For，避免任意偽造 IP。多 worker 時 memory limiter 不共享，必須改 Redis／反向代理配額。

前端 `script.js:message` 全用 textContent；引用 URL 只接受 https 官方 hostname，另設 CSP。歷史紀錄改向伺服器取得遮蔽後內容，不持久寫入 localStorage。緊急離開只跳轉；刪除所有對話必須收到 server acknowledgement 才能宣稱邏輯刪除。這是產品文案與實際隱私行為一致的例子。

替代：OIDC 適合多人正式環境，完整 IAM 成本較高；目前 scrypt + SQLite 適用本機少量研究帳號。TLS、MFA、密碼重設與多節點 session 管理不是此版本已完成的功能。

驗證：`python -m pytest tests/integration/test_api.py tests/e2e -q`。E2E mock 是為可重現 browser authorization/rendering，不是 live LLM 品質測試。

練習／追問：

1. 用 alice 建立 session，再用 bob GET／DELETE／POST 同 ID，為什麼一律回 404？
2. HttpOnly、SameSite、Secure 分別解決什麼？為什麼 localhost HTTP 預設 Secure=false？
3. 為什麼把 n8n secret 放在打包前端的環境變數仍是洩漏？
4. 對照 Guard 的 body counting，試著不提供 Content-Length 仍送超量；預期結果為何？
5. SQLite DELETE 能不能保證 SSD/WAL/備份都不可恢復？
