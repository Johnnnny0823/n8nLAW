# 單人本機展示與送出問題修補 — 2026-12-02

使用者確認用途為單人本機展示，本次提供無需輸入帳密的一鍵入口；正式帳號模式預設保持開啟。舊Phase4/5與前一輪法律問答測試不改寫。

## 重現及原因

- 未登入時，快捷與手動送出均沒有/api/chat請求，僅顯示「請先登入」。修補為保留輸入並聚焦實際入口。
- 登入後load()清空chatWindow，連同原快捷按鈕移除；新增真實瀏覽器案例先以Timeout失敗，修補後將同一組快捷按鈕保留在新對話中。
- 已進入的畫面早於Session準備完成，快速送出仍得到「請先進入本機展示」。本次完整回歸曾156 PASS／1 FAIL，據此將入口完成時間移到Session載入之後。
- 入口有效期限到期後重新引導，手動問題原文保留在輸入框，不自動重送。

## 本機入口與邊界

`LOCAL_DEMO=true`才開啟POST /api/demo-login。配置PUBLIC_ORIGIN必須為精確的HTTP loopback網址；非本機、含路徑、userinfo、query或fragment的配置拒絕啟動。POST要求Origin、Host精確符合及既有自訂CSRF標頭。Compose對外埠保持127.0.0.1；不可接到公開代理或分享隧道，程式中的Origin／Host檢查不能代替網路隔離。

伺服器產生隨機owner及HttpOnly、SameSite=Strict的Cookie。訪客僅為user，不能取得管理功能、既有帳號或其他瀏覽器的對話。重新進入會撤銷目前Cookie的舊授權；登出撤銷目前Session。管理員仍可按「管理員登入」使用既有帳密。預設LOCAL_DEMO=false，普通部署的帳號驗證不變。

本機模式表示任何能到達這個本機入口的人都能開啟自己的展示Session；它不是身分驗證，也不適合多人或公開服務。語言模型仍使用既有7B、Embedding、檢索及引用驗證流程。

## 操作

目前測試入口：http://127.0.0.1:18090 。重新整理後按「進入本機展示」，選快捷題或自行輸入。快捷題對應已覆核勞基法30、36、38條；其餘法條仍依原資料覆核狀態處理。

一般Compose部署啟用方式（只設定目前終端機）：

```powershell
$env:LOCAL_DEMO = 'true'
docker compose up -d gateway
```

本次因C槽低於8GB，不下載新依賴、不重建Docker映像；隔離展示Gateway以唯讀方式掛載目前gateway及frontweb程式。未搬移Docker／WSL資料，未修改永久環境變數。

## 測試與證據

新案例包括：登入前的快捷與手動輸入、登入到期、登入後按鈕／Enter／快捷送出、一鍵入口、owner隔離、管理403、登出401、舊Cookie撤銷、Origin／Host／CSRF拒絕及預設模式拒絕訪客入口。

原始輸出保存在D:/AI-Workspace/test-output/legal-qa-send-20261202。before.xml為3個引導／保留輸入失敗；shortcut-before.xml為登入後快捷消失；regression.xml為156通過／1失敗。另有因調整延遲回應測試的開始登入步驟而中止的regression-final.xml；沒有將中止當成成功。後續regression-accepted.xml為155 PASS／2 FAIL，兩項是延遲回應測試在route callback執行前就檢查pending，並非新登入拒絕。修正測試等待實際攔截回呼後，兩項在history-final.xml重跑皆PASS（40.11s）；判定標準保持不變。真實模型結果以demo-live.jsonl為準。

測試中保留延遲回應、跨帳號及登出安全判準；測試開始登入步驟不再等待被測試本身扣住的歷史回應，避免與新增的「Session準備好才完成進入」流程互相等待。


## 真實模型結果

免輸入帳密，使用既有qwen2.5:7b、qwen3-embedding:0.6b、Qdrant與n8n：

|操作|結果|引用|延遲|
|---|---|---|---:|
|點擊工時快捷題|HTTP200、verified，回答每日8小時／每週40小時|勞基法30|56.796s|
|手動輸入特休問題並按送出|HTTP200、verified，回答滿一年未滿兩年特休7日|勞基法38|36.355s|

這兩次各執行一次，無重試、無Mock；取得2/2正常問答。管理功能403、登出後401，瀏覽器pageerror為0。這是兩個功能案例，不是完整法律問答品質評估。原始答案、引用與截圖見[本輪證據](../research/results/local-demo-20261202/)。單次回應仍需數十秒，既有冷啟動逾時限制保留於前輪報告。

重現（本機已啟動、已載入覆核資料）：

```powershell
$env:QA_ORIGIN = 'http://127.0.0.1:18090'
$env:QA_EVIDENCE_DIR = 'D:/AI-Workspace/test-output/local-demo-manual'
./.venv/Scripts/python.exe docs/research/results/local-demo-20261202/reproduce.py
```

公開XML副本僅匿名化主機名稱及工作區絕對路徑，來源與公開SHA256分列MANIFEST.json。所有原始失敗與中止狀態保留在D槽。
