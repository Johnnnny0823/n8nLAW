## Executive summary

Phase5增補：文件bytes現在跨越固定Unix Socket進入獨立UID10002 Parser容器，輸出文字仍視為不可信輸入。Worker無網路、無DB／憑證掛載、唯讀root與資源上限已實機檢查；宿主核心、Worker自身與有權存取Socket的Gateway仍是信任根。不能把同主機容器當成完整VM或每份文件的新沙箱。正式Compose沒有消融或停用控制旗標。

PII正規化降低已觀察變形漏判，但未標示自然語言、語意／同形字仍可能失敗；公開敏感文件未核准。法條原文、來源版本、特定時間效力與個案適用分開評估；未核准施行日期維持拒答。模型資源限流是可用性緩解，不是記憶體容量保證。Phase5證據見DELIVERY_REPORT與RELEASE_BLOCKERS，下方Phase4觀察保留歷史意義。

Phase 4重新核對的範圍仍是單機合成資料研究。真實GPU／7B與官方3,320條快照擴充了證據，沒有改變維護者／主機為信任根的假設。隔離研究Compose使用新帳號、新keys、專屬SQLite/Qdrant/n8n volumes與唯讀模型volume，不連接既有資料庫，不向未受授權的服務發送測試。

新觀察：未標籤PII可能越過模式遮蔽，規則漏判不等於模型會遵從，未核准效力日期會令核心法律鏈拒答。研究消融只存在獨立runner，沒有新增正式部署停用控制入口。Native惡意文件仍是重要邊界；traineddata模型控制、CLI呼叫與一般PDF輸入有不同前提，不能以套件存在直接等同遠端攻擊。子程序資源限制不是完整parser沙箱。舊秘密檔的本機ACL／備份／程序存取亦屬殘餘資訊暴露面，未執行政策繞過或刪除。

已實測同UID子程序的權限：worker環境白名單沒有直接傳入service keys，但同UID仍可讀父程序環境與Gateway DB（僅輸出可讀性布林，不輸出值）。這是native compromise後的橫向影響條件，**不是已重現的PDF RCE**。信任邊界中的「文件子程序」目前主要限制資源／生命週期，沒有隔離相同UID可見的資料與憑證。正式不可信文件服務需要補強此邊界。

最重要的邊界是瀏覽器→Gateway 授權、文件→解析器、檢索資料→模型、模型→使用者，以及維護者→法規庫。原版的無驗證 webhook、前端決定 memory key、可省略檢索與先刪庫更新是主要風險；安全版以程式查核及權限隔離降低風險，無法證明模型不受注入。

## Scope and assumptions

範圍為這個 fork 的 frontweb、gateway、n8n、Compose 與測試；上游 `fajfl/law-agent-by-n8n` 不修改。假設單機研究 Demo、單 Gateway worker、少量個別帳號、本機 HTTP、合成資料；維護者與 Docker daemon 可信。使用者已授權自行合理選型，故不額外等待部署確認。若改成公開多租戶服務、真實案件或多程序，須重做容量、TLS、限流與存取治理。

## System model

### Primary components

Gateway (`app.py:create_app`) 是同源 API 與前端；Store (`store.py`) 保存 owner、短期記憶與事件；n8n (`n8n/n8n.json`) 僅做已驗證請求的固定 Ollama HTTP 呼叫；Qdrant 是六法條文庫；維護 CLI (`update.py`) 唯一持有寫入 key。

### Data flows and trust boundaries

- 瀏覽器 → Gateway：HTTP Cookie、JSON／multipart；Guard 大小／同源／CSRF／速率，identity 與 owner 查核。
- Gateway → 文件子程序：固定臨時路徑；多重 file validation、25 秒、CPU／memory limits（Linux）。
- Gateway → Qdrant：內網 HTTP 唯讀 key；exact metadata、來源日期／hash、注入與 PII 篩選。
- Gateway → n8n → Ollama：內網 HTTP header key、已遮蔽資料、無 tools；system 與資料分區。
- LLM → Gateway → 使用者：schema／引用獨立檢查、PII redaction、textContent。
- 維護者 → 官網 → staging／alias：TLS、固定 URL、版本人審、完整性與 count；write key 隔離。
- 管理者 → events：相同 Cookie 加 admin role；無原文安全事件。

#### Diagram

```mermaid
flowchart TD
    B["不可信瀏覽器"] --> G["Gateway 授權邊界"]
    G --> P["文件解析子程序"]
    G --> Q["Qdrant 唯讀"]
    G --> N["n8n 固定流程"]
    N --> O["Ollama 無工具"]
    N --> V["引用與輸出檢查"]
    V --> B
    G --> D["Owner 記憶與事件"]
    M["可信維護者"] --> I["官方來源與版本審查"]
    I --> Q
```

## Assets and security objectives

|資產|重要性|目標|
|---|---|---|
|法律文件／對話|高度敏感個資|C|
|法規版本／引用|錯誤法律分析可造成使用者損失|I|
|帳號／服務 key|代表使用者或資料庫權限|C/I|
|CPU/GPU／OCR|本機共享容量有限|A|
|事件／研究結果|可重現與不可捏造|I|

## Attacker model

### Capabilities

可提交惡意問題、文件、偽造 MIME、竄改 sessionId、誘使模型輸出 HTML／虛構法條；已登入一般使用者可濫用配額。若日後對外部署，遠端攻擊者也可嘗試密碼猜測與大量流量。

### Non-capabilities

不預設能讀取主機檔案、Docker socket、n8n 管理帳號或寫入 key。惡意維護者重算 hash 可污染資料，屬信任根失陷而非本次完整性檢查能保證防禦。

## Entry points and attack surfaces

|入口|邊界／證據|限制|
|---|---|---|
|/api/login、/api/chat|app.py Login/Chat/Guard|schema、rate、owner|
|multipart file|files.py、file_worker.py|5 MiB、signature、多頁／像素限制|
|/api/sessions|Store.owns|相同帳號可存取、跨帳號404|
|/api/admin/security|app.py dashboard|admin only|
|n8n webhook／editor|n8n.json、Compose|內網 headerAuth；editor 只 maintenance loopback|
|官網 HTML／Qdrant payload|update.py parse_law、rag.py validate_article|固定來源與版本審查|
|LLM JSON／前端 DOM|verify_generation、script.js message|schema與textContent|
|測試／build|tests、requirements、Dockerfile|合成資料；與 runtime 分開|

## Top abuse paths

1. 取得他人對話 ID → 改 sessionId → 讀取或污染其記憶；以 owner 查核阻斷。
2. 文件內藏指令 → OCR → 誘導模型忽略證據；規則可漏判，但無工具權限、引用失敗停止輸出。
3. 大型／異常 PDF → native 解碼高耗用 → 記憶體／CPU 耗盡；多重限量與子程序降低影響。
4. 抓取錯誤頁 → 覆寫法規庫 → 所有使用者錯引；staging 驗證不通過不切換。
5. 模型生成 HTML／敏感值 → 前端執行或洩漏；文字 sink、CSP 與 PII 遮蔽降低影響。
6. 一般使用者開管理 API → 查看事件；admin role 驗證阻斷。

## Threat model table

|ID|來源／前提／動作|資產與影響|現有控制（證據）|缺口／建議／監測|可能性|影響|優先|
|---|---|---|---|---|---|---|---|
|TM-001|一般帳號改 session ID|對話 C/I|Store.owns、API owner tests|Cookie 被竊仍能冒充；加 TLS／登入治理；access_denied|低（本機）|高|high|
|TM-002|不可信文本直接／間接注入|模型回答 I|rules.json、無 tools、引用驗證|語意／編碼繞過；人工紅隊；prompt_injection|中|高|high|
|TM-003|惡意文件觸發解析器缺陷|主機 C/A|子程序、limit、native library 更新|沒有完整沙箱／AV；獨立隔離 worker；file_block|中|高|high|
|TM-004|大量未授權／已登入請求|服務 A|Guard、Limits、bounded queue|僅單程序限流；分散式需共享 limiter；rate_limit|中|中|medium|
|TM-005|官網異常或惡意寫入者污染|法條 I/A|來源／版本審查、staging count/hash|可信 write key 失陷仍可偽造；審查與 key rotation；law_update|低|高|high|
|TM-006|模型幻覺／錯誤引用|使用者決策 I|verify_generation|存在不等於適用、未驗證推理；人類法律評測；citation_failure|中|高|high|
|TM-007|原始個資留存／外傳|文件 C|local OCR、redact、TTL、禁execution保存|未標籤PII／磁碟殘留；先去識別、主機加密；pii_redaction|中|高|high|
|TM-008|惡意輸出／檔名 XSS|瀏覽器 C/I|textContent、CSP|未來 rich text 變更需重測；E2E XSS|低|中|medium|

## Criticality calibration

critical：未授權遠端主機程式執行或大規模真實文件外洩；本次未確認。high：跨帳號敏感對話、法規污染或文件解析器失陷。medium：本機限流繞過、短暫 DoS、無敏感內容的事件干擾。low：不含個資的錯誤提示或需管理員且影響小的設定資訊。若服務暴露網際網路，TM-001/004 可能性需升級；若只用合成資料，保密影響較低但不得據此宣稱可處理真實案件。

## Focus paths for security review

|路徑|原因|威脅|
|---|---|---|
|gateway/app.py|授權、CSRF、大小與錯誤處理|001/004/007|
|gateway/file_worker.py|不可信 native 解碼|003|
|gateway/rag.py|來源與引用信任判斷|002/005/006|
|gateway/update.py|寫入權限與alias切換|005|
|frontweb/script.js|安全呈現與browser storage|007/008|
|docker-compose.yml|公開埠、key與網路|001/003/004|

## Notes on use

已涵蓋發現的 runtime 入口與各信任邊界；build／測試只使用合成輸入，不當成 production 證據。部署假設與未實測的模型／官方來源限制見研究文件。這份威脅模型不是滲透測試認證。
