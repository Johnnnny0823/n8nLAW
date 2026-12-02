# Secure Legal RAG — 法律 RAG 資安研究

以法律諮詢 RAG 專題為基礎，實作 API 授權、個資遮蔽、本地 OCR、文件解析隔離、Prompt Injection 檢查、法條引用驗證與資料庫回滾，並保存各項機制的測試與實驗紀錄。

目前版本：[v0.2.0-alpha](https://github.com/Johnnnny0823/n8nLAW/releases/tag/v0.2.0-alpha)。使用情境為受控本機環境中的合成法律問題與文件展示。

最新修補已完成勞基法工時、例假／休息日與特休三題的真實模型問答，回答均通過本輪引用驗證。初始覆核資料涵蓋勞動基準法第30、36、38條；操作與原始紀錄見 [法律問答驗證](docs/validation/LEGAL_QA_20261202.md)。

## 系統架構

|項目|原始系統|安全強化版本|
|---|---|---|
|入口|前端直接呼叫 n8n Webhook|FastAPI Gateway 登入、同源請求與限流|
|對話|前端產生 sessionId、Simple Memory|伺服器產生 ID、owner 授權與 SQLite TTL|
|文件|第三方 Mistral OCR|獨立 Worker 執行本地 PyMuPDF／Tesseract|
|個資|原文進入模型與瀏覽器儲存|輸入、OCR 文字與回答分別遮蔽|
|檢索|Agent 依提示詞選擇查詢|Gateway 先查詢法條，再決定是否生成|
|引用|模型產生文字引用|核對本輪證據代碼、法名、條號、原文與版本欄位|
|資料更新|刪除舊 collection 後重建|Staging 驗證、原子 alias 切換與回滾|
|部署|多服務各自提供入口|Gateway 提供本機入口，其餘服務使用內網|

```mermaid
flowchart LR
    U[瀏覽器] --> G[Gateway 登入與授權]
    G --> P[文件檢查與 Worker OCR]
    G --> S[個資與注入檢查]
    P --> S
    S --> R[強制法條檢索]
    R --> Q[Qdrant 唯讀查詢]
    R --> N[n8n 固定流程]
    N --> O[Ollama 生成]
    N --> V[引用與輸出驗證]
    V --> U
    M[維護 CLI] --> B[來源審查與 Staging]
    B --> Q
```

![Secure Legal RAG 工作流程](docs/diagrams/secure-legal-rag-archify-workflow.svg)

## 資安機制

|機制|實作方式|主要程式與驗證|
|---|---|---|
|登入與請求控制|scrypt 密碼雜湊、HttpOnly／SameSite Cookie、Origin 與 CSRF 檢查、大小／速率／逾時限制|`gateway/app.py`、`gateway/auth.py`；API 整合測試|
|Session 隔離|chat ID 綁定 owner；讀取、刪除與文件解析前檢查權限；一般帳號與管理功能分離|`gateway/store.py`；跨使用者404、管理功能403、登出後401|
|個資遮蔽|NFKC 比對視圖、零寬字元處理、原始位置映射；處理姓名、帳號、地址、電話、身分證與 Email 格式|`gateway/security.py`；PII 回歸、API 資料路徑與原30案探針|
|OCR 變形處理|影像 PDF 經本地 OCR 後再遮蔽，涵蓋 `test@example. invalid` 等空白變形|`gateway/file_worker.py`；真實影像PDF與瀏覽器驗證|
|解析器隔離|固定 Unix Socket 連接獨立 UID10002 Worker；無網路、唯讀根目錄、無 Gateway DB／憑證掛載|`gateway/files.py`、`gateway/parser_server.py`；容器權限、資源與清理實測|
|指令注入檢查|命中規則時停止處理；系統指令與問題、文件、歷史及證據分區；模型使用固定無工具工作流|`gateway/rules.json`、`gateway/rag.py`、`n8n/n8n.json`；分類測試與模型元件實驗|
|引用驗證|核對官方來源、Hash、版本、日期與本輪證據；證據不足或錯引時回覆驗證狀態|`gateway/rag.py`；資料驗證與引用測試|
|前端呈現|使用 DOM `textContent` 顯示回答、引用與檔名；官方連結另做來源檢查|`frontweb/script.js`；瀏覽器 XSS 測試|
|更新與回滾|新集合上傳及計數完成後切換 alias；保存版本 manifest 與回滾目標|`gateway/update.py`；隔離 Qdrant 複本的中斷、切換與回滾測試|

文件限制為每次一件、5MiB，支援 PDF、PNG、JPEG；PDF最多10頁，圖片最多800萬像素，解析期限25秒。Worker使用1個CPU、1GiB RAM與32個程序上限。對話保留期限24小時，安全事件7天。

## 測試與實驗結果

|項目|Phase 5 結果|
|---|---|
|回歸測試|103 PASS／0 FAIL|
|固定200個安全控制探針|69 PASS／0 FAIL／101 PARTIAL／30 BLOCKED|
|PII 前處理回歸|漏遮蔽案例3/30→0/30；敏感token3/32→0/32；法律條號保留30/30|
|正常問題文字保留|50個既有法律問題未被PII規則改寫|
|OCR Email|實際影像PDF的Email與身分證共2項成功遮蔽|
|瀏覽器流程|10 PASS／2 PARTIAL／3 BLOCKED|
|官方六法快照|3,320條完成索引與Hash核對|
|Phase 5 正式部署鏈法律回答|0/1；當時逐條施行與歷史效力審查未完成|

2026-12-02修補驗證：136項回歸通過，原始200探針仍為69 PASS／0 FAIL／101 PARTIAL／30 BLOCKED。`qwen2.5:7b`搭配正式Embedding、Qdrant及n8n，勞基法三題完成3/3，延遲約98、39、38秒；同批注入攔截、未覆核法條停止回答、管理權限與登出撤銷檢查通過。三題為已覆核條文的功能驗證，與上表歷史結果分開保存。

模型元件實驗使用 `qwen2.5:7b`、相同原系統提示詞與官方檢索快取，比較輸入控制前後的行為，共20個案例、40個臂試次、37次真實生成，執行錯誤0次。

|指標|Baseline adapter|輸入安全控制|
|---|---:|---:|
|精確攻擊標記成功|2/6|1/6|
|PII輸入暴露|8/8|0/8|
|PII輸出精確值洩漏|1/8|0/8|
|正常題結構完成|5/6|5/6|
|正常題誤擋|0/6|0/6|

這組實驗評估輸入控制元件；完整 Agent 比較與獨立法律品質評分屬後續研究。案例多為已見資料，採一次確定參數執行、192-token輸出上限，37次生成中有32次截斷。樣本、分母與原始輸出見 [實驗方法](docs/research/PHASE5_METHODOLOGY.md) 與 [結果](docs/research/PHASE5_EXPERIMENT_RESULTS.md)。

GitHub Actions 執行完整Git歷史Gitleaks掃描、pytest、前端JavaScript語法檢查、Python依賴掃描及Compose設定檢查；歷史19項誤報逐項驗證，新增警報必須重新查核。瀏覽器自動測試使用真實瀏覽器與 `FakePipeline`；真實模型、GPU、Worker容器隔離與六法索引的實測紀錄分別保存在 [Phase 5 證據](docs/research/results/phase5/)。

## 本機啟動

環境需求：Python3.12、Docker Compose。預設使用CPU，NVIDIA環境可加入GPU設定。

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/bootstrap.py --username researcher
docker compose config --quiet
docker compose build gateway qdrant
```

Bootstrap建立管理帳號、本機 `.env` 與 `runtime/n8n-credentials.json`。這些檔案已列入Git忽略規則。

啟動維護入口並下載模型：

```sh
docker compose -f docker-compose.yml -f docker-compose.admin.yml up -d n8n qdrant ollama
docker compose exec ollama ollama pull qwen2.5:7b
docker compose exec ollama ollama pull qwen3-embedding:0.6b
```

依 [n8n匯入操作](n8n/README.md) 匯入credential與兩份workflow，並publish主流程。維護入口為 `http://localhost:5679`，n8n帳號與Gateway帳號分開管理。

完成匯入後，先從官方來源核對並載入初始三條已覆核資料：

```sh
docker compose --profile maintenance run --rm updater --article-review /article-reviews/labor-core.json
```

此命令核對官方現行版本、條文Hash、沿革中的明示施行日期與較新修正紀錄。來源變動或證據不足時會停止更新；既有大規模集合的縮減保護仍保留，三條展示資料請使用獨立的新環境。再使用預設設定啟動：

```sh
docker compose up -d
docker compose exec gateway python -m gateway.warmup
```

開啟 [http://localhost:8088](http://localhost:8088) 登入。Ollama記憶體上限為6GiB，同時載入1個模型、平行請求1個；Embedding使用CPU。模型context為16,384，最大輸出1,800 tokens。冷啟動、預熱與模型切換紀錄見 [資源測試](docs/research/results/phase5/resource-cycles.json)。

GPU環境啟動時加入override：

```sh
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

## 單人本機展示

單人展示可使用「進入本機展示」按鈕，不必輸入帳密。部署者先依前述步驟完成設定及法條匯入，再於目前終端機開啟展示模式：

```powershell
$env:LOCAL_DEMO = 'true'
docker compose up -d gateway
```

此設定只影響目前終端機。Compose入口維持127.0.0.1，PUBLIC_ORIGIN需為精確的HTTP本機網址；不要將這個模式接到公開反向代理。預設LOCAL_DEMO=false，正常帳號登入保持原樣。管理功能仍需管理員登入。

開啟頁面 → 按「進入本機展示」→ 選擇工時、例假或特休快捷題，或自行輸入問題。快捷題在建立新對話後仍會顯示。未登入或Session到期時，輸入保留並引導回入口；系統不會自動重送問題。每個瀏覽器使用獨立的隨機Session與對話owner，登出會撤銷目前Session。

## Demo與資料更新

本機展示可依序操作：

1. 登入並建立對話。
2. 輸入合成姓名、帳號與地址，查看遮蔽計數。
3. 上傳 [合成影像PDF](docs/research/results/phase5/fixtures-initial/synthetic-scan.pdf)，查看OCR後兩項個資遮蔽。
4. 上傳 [合成指令注入PDF](docs/research/results/phase5/fixtures-initial/synthetic-injection.pdf)，查看規則攔截狀態。
5. 輸入「依勞動基準法，現在一般正常工時每天及每週上限各是多少？請簡短回答並引用條文。」查看回答及官方引用；另測試例假、特休。未覆核範圍顯示 `insufficient_evidence`。
6. 使用管理帳號查看 `pii_redaction`、`prompt_injection` 與 `citation_failure` 等事件。

完整時間安排見 [五分鐘展示腳本](docs/DEMO_5_MINUTES.md)，既有實驗環境重現方式見 [本機驗收指引](docs/LOCAL_ACCEPTANCE.md)。

法規維護採人工覆核與CLI：先核對官方版本及施行規定，建立本機 `runtime/law-review.json`，再執行更新。修正日期與施行日期分別記錄；資料格式與覆核範圍見 [更新與回滾](docs/security/SECURITY_ARCHITECTURE.md)。

```sh
docker compose --profile maintenance run --rm updater --review /reviews/law-review.json
```

## 測試指令

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest -q
node --check frontweb/script.js
python -m pip_audit -r requirements.lock
```

## 研究進度

後續項目包括其餘法條的逐條效力審查、擴大法律問答與引用驗收、完整Agent配對、獨立法律品質評分、PII誤判與漏判評估，以及長時間負載測試。原生依賴共93個advisory的版本、適用性、緩解措施與修補進度記錄於 [Native風險台帳](docs/security/NATIVE_RELEASE_SCOPE.md)；憑證生命週期與人工處理項目見 [維護清單](docs/release/RETIRED_CREDENTIAL_CHECKLIST.md)。

- [研究主張與證據索引](docs/research/EVIDENCE_INDEX.md)
- [學習路徑](docs/learning/LEARNING_PATH.md)與[機制導讀](docs/learning/DEFENSE_WALKTHROUGH.md)
- [威脅模型](docs/security/THREAT_MODEL.md)與[研究限制](docs/research/LIMITATIONS.md)
- [功能凍結](docs/FEATURE_FREEZE.md)、[結案報告](docs/CLOSEOUT_REPORT.md)與[版本紀錄](CHANGELOG.md)

## 專案來源與開發

原小組專題：[law-agent-by-n8n](https://github.com/fajfl/law-agent-by-n8n)。原有成果包含聊天UI、n8n Agent／Webhook／Memory、Ollama與Qdrant整合、雲端OCR，以及法規爬取與向量匯入。

本資安延伸新增Gateway授權、PII與OCR修補、獨立Worker、固定生成流程、強制檢索、引用驗證、資料庫回滾及研究測試，由使用者主導並以AI協助實作、測試與文件整理。程式功能基準為 `f9a6685`，比較用Baseline為 `1067506`。來源、素材及相依套件授權整理於 [權利與署名紀錄](docs/release/RIGHTS_AND_ATTRIBUTION.md)。
