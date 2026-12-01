# Phase 5 結案、凍結與Alpha準備報告

本次完成文件收斂與發布前檢查，停止功能開發。程式行為凍結於 `f9a66851a72c68f74b121e31eb62bf7c35f1f3f5`，Baseline `1067506b9b3cd91db2744bc8c0c85d866f74e311`，分支 `feature/secure-legal-rag`。本次結案文件Commit以交付VERSION.json為準；不把文件提交冒充新的實驗版本。

## 發布範圍與決策

|範圍|判定|理由|
|---|---|---|
|合成資料、受控本機研究展示|CONDITIONAL GO|限已驗證控制、實測證據回顧及安全拒答；不接真實敏感文件|
|公開Alpha原始碼／完整ZIP／Bundle|BLOCKED_PENDING_RIGHTS|原小組Repository的license=null；本機未找到LICENSE或書面再散布許可。第三方與原素材權利尚未核准；不能自選LICENSE代替同意|
|公開法律／敏感文件／商業部署|NO GO|正式部署正常法律回答0/1、逐條施行與歷史效力未核准；安全與可用性還有未完成項目|

建議版本維持 `v0.2.0-alpha`，僅草稿。沒有推送GitHub、建立PR、合併main、建立Tag或Release。發布權利阻擋不妨礙本次把必要文件及人工核對清單整理完畢。

## 保留的真實數據

|證據群組|Phase5原結果|本次結案動作|
|---|---|---|
|回歸|103 PASS／0 FAIL|沒有重跑或改寫103項；核心檔案diff為空|
|原200探針|69 PASS／0 FAIL／101 PARTIAL／30 BLOCKED|原始結果與案例Hash保留，不改標準、不刪案例|
|模型配對|40臂試次／37真實7B生成／0執行錯誤|沒有新增模型實驗；adapter仍不是完整原Agent E2E比較|
|瀏覽器|10 PASS／2 PARTIAL／3 BLOCKED|沒有啟動新瀏覽器驗收；既有截圖以歷史證據呈現|
|官方索引|3320條Hash相符，效力未核准|沒有重建、改日期或切換現有collection|
|正式正常法律回答|0/1，Citation Accuracy=N/A|README、Demo與Release Notes明示；不把拒答當成功法律分析|
|Native|93 advisory IDs，適用性／修補接受未完成|新增逐ID、逐服務緩解及三種發布範圍，未重跑漏洞利用或升級套件|

## Git與安全檢查

結案起點工作區乾淨、HEAD符合f9a6685。檢查可追蹤及未追蹤路徑，私人runtime、.env與.venv未被追蹤。新增未追蹤項目僅為本次預定文件，提交後再核對工作區；完整分支與保留objects的已知憑證值比對保留，不只掃最新檔案。

Gitleaks19項有逐筆誤報證據：2項歷史空憑證範本跨行命中、16項官方Python公開簽章fingerprint、1項與公開Phase4原證據byte相符的SHA-256完整性摘要。未採整體allowlist或隱藏規則。最終重新掃描與判讀見交付稽核JSON；若新增未解決命中，停止封裝公開候選。

已對既有ZIP、Bundle heads、Log及報告進行記憶體內精確值比對，已知憑證值未命中。原19項誤報沒有變成私密值。對18張追蹤圖片做contact-sheet檢視、原chat.jpg另看完整尺寸，並記錄圖檔metadata／Hash；沒有在所檢視解析度見到明顯憑證。15張具合成測試／Demo來源，3張繼承原素材仍待權利核准。這不是逐像素OCR、所有未知個資或同意權的完整保證；原圖先排除公開附件，真人資料／署名metadata與第三方素材仍需本人逐件核對。不得寫成「所有圖片絕無真實個資」。

Phase4原始69檔、Phase5原始65檔及兩份舊交付manifest已核對，無Hash差異；舊Baseline與凍結安全版worktree保留。新的稽核輸出放runtime/closeout及獨立outputs/phase5-closeout，既有outputs/phase4與phase5不覆寫。Raw evidence的CRLF按原byte保存，不為diff風格重排；程式／文件diff另外做whitespace檢查。

舊三個暫存憑證仍存在，未輸出、刪除、截斷或改權限，亦未繞過policy。舊值是否在未檢查的原n8n_data、外部站點或備份有效仍unknown；服務停止不等於撤銷。本人操作步驟已區分Gateway header、Qdrant、帳號／Session、匯入credential與n8n encryption key，避免直接改加密金鑰破壞既有DB。見 [人工憑證處理](release/RETIRED_CREDENTIAL_CHECKLIST.md)。

## Git Diff摘要與準備文件

Baseline→f9a6685的工程差異已由原研究／Phase5交付記錄：Gateway與授權、PII／OCR、無工具生成、強制檢索、引用、隔離Worker與回滾。它不等於本次結案新開發。

f9a6685→本次結案僅README、CHANGELOG及文件／重現指引變更：明示使用範圍、0/1與NO GO；新增7項主張索引、7個分級學習單元、5分鐘Demo、權利證據、93項Native發布範圍、PR／Release Notes與人工清單。gateway／frontweb／n8n／tests／Docker／Compose／核心依賴保持原狀；未加框架或功能。

- [PR Alpha Title與Description草稿](release/PR_ALPHA_DRAFT.md)：完整研究Alpha候選。
- [結案文件PR草稿](release/PR_CLOSEOUT_DRAFT.md)：只針對本次文件diff。
- [Release Notes草稿](release/RELEASE_NOTES_v0.2.0-alpha_DRAFT.md)、CHANGELOG、[來源與署名](release/RIGHTS_AND_ATTRIBUTION.md)。
- [公開／排除檔案與人工驗收](release/ALPHA_RELEASE_CHECKLIST.md)、[Native93逐項風險](security/NATIVE_RELEASE_SCOPE.md)。
- [研究主張—證據索引](research/EVIDENCE_INDEX.md)、[學習路徑](learning/LEARNING_PATH.md)、[五分鐘Demo](DEMO_5_MINUTES.md)。

## 個人研究與人工事項

七項研究主張都有案例、數據、檔案／函式、Commit、原始證據與限制：PII、OCR Email、Parser隔離、Injection元件配對、引用Fail-Closed、更新／回滾、API／Session。本人是否親自重現與理解全數未確認，沒有替使用者勾選；AI協助涵蓋程式、案例／測試、執行及文件分析，原共同成果另列。學習單元含指定版本的實際前後程式碼、流程、命令、預期結果、殘餘風險與面試問題。

仍需本人處理：原小組與第三方權利／授權、逐件截圖與資料人工核對、舊憑證撤銷／輪替與備份、7項親自重現與理解紀錄、五分鐘彩排及最後明確發布批准。完整原Agent比較、外部未見紅隊、法學品質、全歷史效力與持續負載不在本次重新啟動，維持未完成。

本次只完成結案與可審閱準備；五分鐘腳本未宣稱已由本人彩排。lab服務仍停止、volumes保留，未動正式資料庫。完成最後稽核與本機文件提交後停止開發，等待使用者處理人工項目及決定發布範圍。
