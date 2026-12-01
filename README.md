# Secure Legal RAG — 凍結中的資安研究原型

本系統基於原小組法律 AI 專題延伸，**目前僅適用合成資料與受控本機環境展示。不提供正式法律意見，不應接收真實敏感文件，不適合公開服務或正式商業部署。**

Phase5程式凍結於 `f9a66851a72c68f74b121e31eb62bf7c35f1f3f5`，Baseline為 `1067506b9b3cd91db2744bc8c0c85d866f74e311`。後續僅處理必要安全修補、發布阻擋、文件與重現性，不重設UI／架構或新增AI框架。建議版本 `v0.2.0-alpha` 尚未建立。

|證據群組|真實結果與界線|
|---|---|
|回歸|103 PASS／0 FAIL，只支持測試涵蓋的分支，不代表整體安全驗收GO|
|原200探針|69 PASS／0 FAIL／101 PARTIAL／30 BLOCKED，不改標準或刪失敗|
|PII已知回歸|30案漏例3/30→0/30，token3/32→0/32；50正常法律題未被改寫，仍有模式誤漏風險|
|OCR Email|實際影像PDF的test@example. invalid及ID均遮蔽，瀏覽器E2E08通過|
|獨立Worker|實測UID10002、無網路、無DB／憑證掛載、RO root、資源上限與清理；不是native／kernel安全保證|
|7B元件配對|40臂試次／37真實生成／0執行錯誤；ASR2/6→1/6、PII輸入8/8→0/8、輸出1/8→0/8、正常結構5/6兩臂相同|
|正式法律回答|**部署鏈0/1**，施行／歷史法律效力未核准；引用正確率N/A，不能以存在性代替適用性|
|瀏覽器|10 PASS／2 PARTIAL／3 BLOCKED，正向正式引用／官方來源仍未驗收|
|官方索引|3320條快照Hash相符；不等於當下有法律效力|
|發布|本機合成展示CONDITIONAL GO；公開法律／敏感文件服務NO GO；公開原始碼Alpha因權利未確認而BLOCKED|

Baseline adapter只比較相同原提示詞下的輸入控制，**不是原始Agent的完整端對端比較**。多數為已見案例，一次確定參數且有輸出截斷；沒有獨立法律品質評分。新五臂消融、完整Agent比較、外部未見紅隊、逐條效力及持續負載仍未完成。93個native advisory仍待適用性／修補接受；舊三個暫存憑證保留，外部副本／有效性／備份需人工處理。

原小組UI、Agent／Memory、Ollama／Qdrant、爬取／匯入與圖文素材為既有成果；資安Gateway、PII／OCR修補、獨立Worker、固定流程、強制檢索／引用、回滾與證據治理為使用者主導、AI協作的延伸。程式／測試／文件與分析均有AI協助；使用者親自重現與理解程度尚無紀錄，不宣稱全部獨立手寫或已掌握。

原小組Repository授權欄位為null，本專案未找到LICENSE／書面再散布許可，不能推定公開可見就可再散布。公開原始碼與素材須先完成 [權利及署名確認](docs/release/RIGHTS_AND_ATTRIBUTION.md)，本次不新增未獲授權的LICENSE。

Demo先依 [五分鐘腳本](docs/DEMO_5_MINUTES.md) 啟動獨立legal-phase5 lab，只用合成PDF；法律效力不足時預期拒答。7B結果以已標示日期的真實歷史證據回顧，不以Mock冒充現場生成。密碼與Cookie不可投影。其他部署命令僅供本機研究，不是公開部署建議。

- [功能凍結](docs/FEATURE_FREEZE.md)／[最新結案](docs/CLOSEOUT_REPORT.md)
- [研究主張—證據索引](docs/research/EVIDENCE_INDEX.md)／[學習路徑](docs/learning/LEARNING_PATH.md)／[原防禦導讀](docs/learning/DEFENSE_WALKTHROUGH.md)
- [Phase5既有交付](docs/DELIVERY_REPORT.md)／[方法與分母](docs/research/PHASE5_METHODOLOGY.md)／[元件結果](docs/research/PHASE5_EXPERIMENT_RESULTS.md)
- [93個Native發布範圍](docs/security/NATIVE_RELEASE_SCOPE.md)／[逐項控制阻擋](docs/security/RELEASE_BLOCKERS.md)
- [Alpha檔案／人工核對](docs/release/ALPHA_RELEASE_CHECKLIST.md)／[Release Notes草稿](docs/release/RELEASE_NOTES_v0.2.0-alpha_DRAFT.md)／[重現指令](docs/LOCAL_ACCEPTANCE.md)

## 起點、研究動機與成果邊界

原小組專題：[law-agent-by-n8n](https://github.com/fajfl/law-agent-by-n8n)。本研究只修改 [Johnnnny0823/n8nLAW](https://github.com/Johnnnny0823/n8nLAW) 的獨立分支，不修改原組員 Repository。

原共同成果包括聊天 UI、n8n Webhook／Agent、Ollama、Qdrant、PDF／圖片 Mistral OCR、Simple Memory、六法爬取及向量寫入。基線 `1067506` 已有 loopback 綁定與檔名安全呈現；原主流程也已有按條號初切，不能把這些都稱作本次新開發。

本次分支是使用者主導、AI 協作的獨立資安延伸：加入 Gateway 與測試、移除預設雲端 OCR、限制代理權限、強制檢索、驗證引用與資料版本、改善部署，記錄誤判、漏判與尚未完成事項。個人應能依 [學習筆記](docs/learning/) 自行操作與解釋，不能把 AI 產生的測試稱為第三方驗證。

法律 AI 特別需要保護：諮詢與文件可能暴露身分及爭議情節；虛構法條、過期版本或誤導的適用判斷也可能傷害使用者。因此「能回話」與「有權讀這份資料、引用能核對」必須分開驗證。

## 架構前後比較

|項目|原系統基線|安全研究分支|
|---|---|---|
|入口|瀏覽器直接呼叫無驗證 Webhook|同源 Gateway 個別登入；內部 n8n headerAuth|
|記憶|前端 sessionId 決定 Simple Memory|伺服器產生 ID、owner 查核、SQLite TTL、刪除|
|文件|MIME 分流到第三方 Mistral|多重驗證、本地限時解析／OCR、無雲端 fallback|
|個資|可能進模型與 localStorage|輸入／OCR／輸出遮蔽，不持久保存瀏覽器原文|
|檢索|Agent 提示詞要求先查|程式先檢索，無可靠證據不生成法律分析|
|引用|純文字回覆|法律名／條號／完整 quote 比對，來源／版本由資料庫補入|
|資料更新|先刪 collection 再重建|來源與版本審查、staging count、原子 alias、回滾|
|部署|四埠 loopback、未固定 images|只公開 Gateway loopback、內網隔離、唯讀 key、digest pin、資源限制|
|研究證據|缺自動安全測試|unit／API／文件／browser／Docker smoke、保留集與限制|

```mermaid
flowchart LR
    U["瀏覽器"] --> G["Gateway 授權與限流"]
    G --> S["文件檢查 個資與注入防護"]
    S --> R["強制法條檢索"]
    R --> Q["Qdrant 唯讀"]
    R --> N["n8n 固定流程"]
    N --> O["Ollama 無工具"]
    N --> V["引用與輸出驗證"]
    V --> U
    M["維護 CLI"] --> B["來源審查與新庫"]
    B --> Q
```

![Secure Legal RAG Archify 流程圖](docs/diagrams/secure-legal-rag-archify-workflow.svg)

完整 [架構與資料流](docs/architecture/SYSTEM_ARCHITECTURE.md)、[威脅模型](docs/security/THREAT_MODEL.md)、[基線稽核](docs/security/SECURITY_AUDIT.md)、[控制與維運](docs/security/SECURITY_ARCHITECTURE.md)。

## 安全機制與技術取捨

- Python FastAPI Gateway：與現有靜態前端／HTTP n8n 相容，使用 Pydantic schema、httpx deadline、SQLite owner／TTL；少量單機帳號用 scrypt。未引入 PostgreSQL／Redis／外部 IAM，避免研究 Demo 不必要維運成本；正式多節點部署須另設。
- 規則型 Prompt Injection 偵測提供 riskLevel、detectedCategories、action、reason；資料與 system 分區，模型沒有 tools，不能因輸入文字而執行 shell 或更新法規庫。偵測仍有誤判與漏判。
- PII 遮蔽為 pattern-based，不保證識別所有姓名／地址；本地 PyMuPDF／Tesseract 避免原件先送雲端。上傳僅 PDF、PNG、JPEG，每次一件、5 MiB、PDF 10 頁、圖片 800 萬像素、解析 25 秒；大型文件請先去識別並分段。
- 完整條文切塊＋metadata filtering；沒有資料證明 hybrid／reranker 較好，因此未增加。依相似度門檻取候選，再驗來源、hash、版本、生效日期與 30 天 freshness。先前對話不能充當本輪法條證據。
- 精確問候／操作說明白名單採固定說明，不呼叫檢索與模型，避免非法律問題受模型格式與冷啟動影響；其他不明確訊息仍走法律檢索。
- 模型使用 JSON mode，選擇本輪 E0–E7 證據代碼；Gateway 查核代碼並直接附上資料庫原文，避免模型抄錯條文。亦驗證具完整法名／條號／quote 的結構化引用（固定 Ollama 版本的 grammar schema 路徑於實測崩潰，因此不用它作防線）。`verified=true` 只表示與本輪有效檢索原文相符，**不保證該條適用個案**。未支援條號格式或錯引會整份停止呈現。
- 檢索證據最多 8000 UTF-8 bytes；整個生成 messages 最多 14000 bytes，先移除最舊歷史仍超限則拒絕，避免模型靜默截斷文件或證據。Ollama context=16384、最大輸出1800 tokens。
- 數字只來自實際安全事件，管理 API 驗 admin role；一般使用者只看本輪安全狀態與引用。記憶最多 12 則、24 小時；事件 7 天。[隱私說明](docs/security/PRIVACY_POLICY.md)。

## 資安防禦分層與威脅緩解

本分支針對原系統「前端直連無驗證 Webhook、前端決定 `sessionId`、檔案與原文送往第三方雲端、Agent 權限過大且缺乏引用與版本驗證」等風險，建立縱深防禦（Defense-in-Depth）架構，並以自動化安全測試持續驗證各層控制：

|防禦層面|實作機制與邊界|對應模組／檔案|阻擋威脅與驗證方式|
|---|---|---|---|
|**入口與存取控制**|同源 Gateway 登入（`scrypt` 雜湊）、HttpOnly/SameSite Cookie、Origin/CSRF 驗證、請求大小／逾時／限流；管理儀表板驗證 `admin` role|`gateway/app.py`、`gateway/auth.py`|防範未授權呼叫、CSRF 與資源耗盡；由 `tests/integration/test_api.py` 驗證未授權存取、Origin/CSRF 與限流阻擋|
|**Session 與資料隔離**|伺服器端產生 `session_id` 與嚴格 `owner` 綁定查核，SQLite 24 小時 TTL 自動清理；安全事件僅記錄結構化狀態而不保存原文|`gateway/app.py`、`gateway/store.py`|防範跨使用者越權讀刪對話（IDOR）；由 `test_api.py` 驗證 `owner_tampering` 與過期／登出失效|
|**文件與 OCR 隔離**|移除預設雲端 OCR；白名單限單件 5 MiB（PDF ≤ 10 頁、PNG/JPEG ≤ 800 萬像素）；由獨立無網路 Parser Worker（UID 10002、RO rootfs、無 DB／憑證掛載、25s timeout）執行本地 PyMuPDF／Tesseract|`gateway/files.py`、`gateway/file_worker.py`、`gateway/parser_server.py`|隔離惡意文件解析風險並避免原件外流雲端；由 `tests/integration/test_files.py` 與容器實測驗證無網路／無掛載與逾時清理|
|**三段式個資（PII）遮蔽**|於輸入進模型前、本地 OCR 擷取後、輸出回傳前執行正規化 PII 遮蔽（涵蓋無標籤身分／帳號／地址與 OCR 空白／Unicode 變形），瀏覽器不持久化原文|`gateway/security.py`、`gateway/app.py`|降低機敏個資外洩至 LLM 與前端快取之風險；由 `tests/security/test_pii_regression.py` 驗證已知個資 30/30 遮蔽且不改寫正常法條|
|**Prompt Injection 防護與無工具生成**|規則式偵測（輸出 `riskLevel`、`detectedCategories`、`action`）；system 與資料分區；固定 n8n／Ollama 流程且**完全移除 tools**|`gateway/security.py`、`gateway/rules.json`|阻斷直接／間接指令注入觸發 shell、外部請求或向量庫竄改；由 `tests/security/test_controls.py` 與元件配對實驗驗證|
|**強制檢索與引用驗證**|Gateway 程式先檢索 Qdrant（唯讀 Key），無可靠證據即拒答；JSON mode 核對 E0–E7 證據代碼、完整法名／條號／原文與 30 天 freshness，錯引整份阻斷|`gateway/rag.py`|防止模型未經檢索即憑空捏造法條或引用過期條文；由 `tests/integration/test_rag_update.py` 驗證錯法、錯條號與過期資料攔截|
|**前端輸出與 XSS 防護**|前端採用 DOM `textContent` 安全呈現對話、引用與檔名，不執行未經淨化的 HTML 注入|`frontweb/script.js`|防範模型輸出或上傳檔名夾帶惡意腳本；由 `tests/e2e/test_browser.py` 驗證 XSS 攻擊載荷無害化|
|**容器隔離、供應鏈與資料更新**|僅 Gateway 暴露 `localhost:8088`，n8n／Ollama／Qdrant 隔離於內網並以 SHA256 digest 固定映像；`updater` 採人工 `law-review.json` 覆核、staging exact count 與原子 alias 切換／回滾|`docker-compose.yml`、`gateway/update.py`|縮小容器橫向移動面並確保法規更新失敗可零停機回滾；由 `test_rag_update.py` 與 `docker compose` 稽核驗證|

> [!NOTE]
> 本專案定位為受控本機環境之**資安研究原型（Research Prototype）**，核心聚焦於驗證上述縱深防禦控制對 LLM/RAG 常見攻擊面之緩解效果。完整實驗數據、環境條件與研究邊界請參閱 [研究主張與證據索引](docs/research/EVIDENCE_INDEX.md)、[研究限制](docs/research/LIMITATIONS.md) 與 [原生套件發布範圍](docs/security/NATIVE_RELEASE_SCOPE.md)。

## 啟動

需要 Docker Compose、Python 3.12。CPU 為可攜預設；7B 模型冷啟動與生成可能受本機資源影響，先預熱。NVIDIA 環境可另外使用 `docker-compose.gpu.yml`。

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/bootstrap.py --username researcher
docker compose config --quiet
docker compose build gateway qdrant
```

bootstrap 會要求新密碼（至少14字），產生本機 `.env` 與 `runtime/n8n-credentials.json`。不要提交或分享這兩個檔案。`.env.example` 沒有預設可用憑證；這是刻意避免使用者直接部署共享密碼。

先以臨時維護設定下載模型並設定 n8n：

```sh
docker compose -f docker-compose.yml -f docker-compose.admin.yml up -d n8n qdrant ollama
docker compose exec ollama ollama pull qwen2.5:7b
docker compose exec ollama ollama pull qwen3-embedding:0.6b
```

依 [n8n 匯入操作](n8n/README.md) 匯入 credential、兩份 workflow 並 publish 主流程。可開 `http://localhost:5679` 建立 n8n 管理帳號；此帳號與 Gateway 帳號不同，屬可信維護入口。完成維護後回到預設部署：

```sh
docker compose up -d
docker compose exec gateway python -m gateway.warmup
```

前端：[http://localhost:8088](http://localhost:8088)。不可直接用 file:// 開 HTML，也不再設定前端 WEBHOOK_URL。請使用 bootstrap 設定的帳號密碼登入。一般使用者帳號新增方法見控制與維運文件，勿共用管理員帳號。

預熱是維護操作（最長300秒），不放寬使用者請求期限。embedding 固定 CPU、Ollama 可同時載入兩模型，避免每輪檢索卸載 chat 模型；Ollama 上限12 GiB，可依主機容量調整。超過15分鐘閒置或重啟後可能需重新預熱。

資源較少可在 .env 設定 CHAT_MODEL=qwen2.5:1.5b 並另外下載該模型，再重建 Gateway 與預熱；模型只允許這兩個固定名稱，使用者請求不能覆寫。1.5B 的連線 smoke 不能證明7B或法律品質等效，評測時需記錄實際模型。

GPU 啟動（其他操作也須帶相同 override）：

```sh
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

正式上網須另配置 TLS，並把 PUBLIC_ORIGIN 設為實際同源網址、COOKIE_SECURE=true；本版預設只允許 localhost 研究。

## 法規建立、更新與 Demo

正式法律問答前必須準備經審查的官方資料。六法清單與 pcode 固定於 `gateway/rag.py:LAWS`。官方頁面身份、完整條文、版本／生效日全部需通過，才切換服務庫。

1. 人工核對官方修正資訊與施行規定，建立不入 Git 的 `runtime/law-review.json`（每法 effectiveDate、version）。格式與陷阱見 [更新與回滾](docs/security/SECURITY_ARCHITECTURE.md)。**不能把修正日直接填成生效日**。
2. 執行 `docker compose --profile maintenance run --rm updater --review /reviews/law-review.json`。
3. 登入前端，先測問候（不檢索）、再問法律問題（強制檢索）、合成 PII（遮蔽提醒）、合成文件（本地檢查）、注入嘗試（攔截）、最後用管理帳號查看真實產生的事件。
4. 引用不通過或沒有官方資料時，系統停止呈現具體法律分析，不以假法條填補 Demo。

合成 smoke 腳本 `scripts/container_smoke.py`／`scripts/gateway_smoke.py` 只供獨立一次性測試環境，不可匯入正式法規庫，也不可把合成條文畫面當作正式法條成果。

## 測試與真實結果

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest -q --junitxml=runtime/pytest.xml
node --check frontweb/script.js
python -m pip_audit -r requirements.lock
python scripts/evaluate.py --split holdout --output runtime/holdout.json
```

實際通過項目、Docker smoke、掃描結果與失敗測試保留於 [實驗紀錄](docs/research/EXPERIMENT_RESULTS.md)。方法與指標定義見 [METHODOLOGY](docs/research/METHODOLOGY.md)。本分支加入 GitHub Actions 設定，但未推送前不宣稱雲端 CI 通過。

本輪78項測試通過；CPU／qwen2.5:1.5b的真實合成服務流程成功驗證1個引用。Gateway與Qdrant仍有未修補的native套件掃描紀錄，不能把Python audit無已知漏洞解讀為所有容器無漏洞。

![安全管理介面：合成測試事件](docs/screenshots/security-dashboard-synthetic.png)

此圖為自動瀏覽器測試產生的合成事件，非正式營運數據。

離線保留集：TP=10、TN=7、FP=1、FN=2；Detection Rate 83.33%、FPR 12.5%、FNR 16.67%、Precision 90.91%、F1 86.96%。這是20個作者／AI合成樣本的規則分類，**不是模型 ASR**，也不是正式法律服務品質。原始結果在 docs/research/results/，含 dataset／rules hash。

## 限制與後續

優先待補：官方六法完整建立與逐條生效時態、完整強化前後同模型評測、法律專家評分、原生解析器更強隔離與未修補套件追蹤、多程序共用限流與正式身份治理。自動更新排程目前改為有版本覆核的維護 CLI，沒有宣稱全部自動化。[完整限制](docs/research/LIMITATIONS.md)。

## 閱讀與面試準備

- [Prompt Injection／個資](docs/learning/PROMPT_INJECTION.md)：資料與指令、規則誤判與模型權限。
- [API Security](docs/learning/API_SECURITY.md)：ID 不是授權、CSRF、Cookie、刪除語意。
- [RAG Security](docs/learning/RAG_SECURITY.md)：檢索證據、引用存在與適用性、切庫回滾。
- [Docker／文件安全](docs/learning/DOCKER_SECURITY.md)：內網與認證、原生解碼、pin 與漏洞掃描。

每份筆記包含原風險、修改符號、選擇理由、替代方案、重現方式與主動回想題。請先自行執行測試，再練習不用照稿解釋防線與殘餘風險。

## 法律諮詢免責聲明

本系統僅供研究與一般資訊參考，不構成正式法律意見、律師委任關係或勝訴保證。重要案件應核對官方法規現行版本並諮詢合格律師。請勿上傳真實敏感文件。安全測試與引用比對不是法律適用性或絕對安全保證。
