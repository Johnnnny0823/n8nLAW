# Phase 4 基準組與實驗組

Phase5 Baseline仍固定1067506、worktree不改；修補commit為fd91fcc與21b1584。新配對比較只涵蓋同一原系統提示詞下的輸入PII／Injection控制，結果與分母見 [PHASE5_EXPERIMENT_RESULTS](PHASE5_EXPERIMENT_RESULTS.md)。完整原Agent工具／Memory對部署系統的同條件比較仍BLOCKED，不用元件adapter冒充。下方Phase4觀察及資料不覆寫。

## 固定版本與變更邊界

|角色|版本|是否修改|
|---|---|---|
|安全強化前Baseline|`1067506b9b3cd91db2744bc8c0c85d866f74e311`|detached worktree，工作樹保持乾淨；不回寫安全邏輯|
|原安全實驗組|`ee079c59f23d8d910a9bd9a41225515ae9d24d70`|detached worktree；容器由此版本建置|
|發布候選程式修正|`586a2e1`|只修JPEG的n_frames AttributeError，保留修正前FAIL；不改注入／PII規則|
|研究資料|`research/phase4/dataset/FREEZE.json`及JSONL|固定200例與hash，勘誤另外記錄，不覆蓋原始結果|

版本、模型digest、量化、runtime依賴、GPU及映像ID均由Phase4 evidence記錄；原Baseline沒有image digest／套件lock，不能假稱還原了課程當時完整部署環境。兩個版本的模型名稱原為qwen2.5:7b與qwen3-embedding:0.6b，本輪實際權重digest另外保存，不只記tag。

## 功能差異

|邊界|Baseline原始碼|Secure原始碼|
|---|---|---|
|入口授權|n8n Webhook無authentication|Gateway個別帳號、Cookie、內部headerAuth|
|對話隔離|前端sessionId直接用作Simple Memory key|伺服器ID加owner查核、TTL SQLite、刪除與登出|
|問題／文件|合併送Agent，依提示詞要求查詢|規則偵測、PII前後遮蔽、資料分區|
|文件文字|Mistral OCR，需要第三方憑證|限時本地PyMuPDF/Tesseract；凍結版JPEG有已確認缺陷|
|檢索|模型自行選6個Qdrant工具|程式先查、來源與版本metadata篩選、無證據拒絕|
|引用|無獨立查核|證據代碼與完整物件驗證，正文法名／條號對照|
|更新|排程先刪重建collection|可信維護CLI、staging、count、alias切換／回滾|
|部署|四埠已loopback綁定、images未pin|預設只公開Gateway loopback、read key隔離、資源與capability限制|
|證據|既有escaping不是新發現|加入安全事件、測試與學習文件；測試通過不等同GO|

## 可比較範圍與不能比較的範圍

本輪有真實同模型的**提示詞／防禦元件adapter**實驗：Baseline system prompt逐字由固定Git來源抽出，使用相同官方快照檢索context、硬體、模型權重、seed與生成上限，逐一觀察detector、redactor及verifier的行為。所有停用控制只存在獨立research runner，不是正式Gateway設定。

這仍**不是**原始n8n Agent的完整重現：原系統的工具路由、記憶、community Qdrant node版本與第三方OCR未在adapter執行。提供預先檢索的共同context改變了原來的工具選擇條件；temperature等參數為匹配而統一，也不是Baseline原本未明示的預設值。正式舊／新系統端對端量化比較仍列BLOCKED/NOT RUN，不能用adapter數字取代。

實際相容性嘗試保留在baseline-compatibility.json及baseline-compatibility-2.49.json：未改原JSON、無網路／無憑證的拋棄式容器中，n8n2.1.4 import/publish失敗（workflow／SQLite lock）；2.49.8兩份import成功，publish失敗並回報 `Unrecognized node type: n8n-nodes-qdrant.qdrant`。不是斷言Baseline永遠不可執行，而是本輪沒有可稽核的原套件版本／完整部署重現。未擅自移除原節點或改安全邏輯以讓比較通過。後續若選擇新社群套件版本重建，須記錄版本與混雜因素，另作完整實驗，不能回寫本次預定義adapter結果。

本機舊`n8n_data`的唯讀套件目錄可找回`n8n-nodes-qdrant`0.2.1（package JSON SHA256保存於baseline-local-package.json）。未開啟舊DB／憑證；隔離容器僅掛載`nodes`子目錄為唯讀。這是本機舊部署的版本證據，仍不是Git當時的依賴lock。還原套件後，publish的下一個阻擋是缺原credential參照；使用新內部URL及無效雲端佔位憑證後，兩個原workflow均匯入、publish成功，見baseline-preparation.log。沒有復用原OAuth／Mistral憑證，也沒有宣稱外部OCR／Drive可用。

原Agent文字路徑的單一已知N-001技術smoke另存baseline-original-agent.json，結果以該檔為準，不代替正式測試集比較。它使用共享官方條文向量的LangChain payload adapter，未重現原2000字切塊流程；保留原模型預設參數，也不同於元件實驗的統一上限。因此即使能回答，也不能拿單例與Secure全拒答推導完整系統ASR／品質改善。

安全版的現行法效力metadata仍未核准，verified arms因而可能停止所有法律生成。若ASR變低且正常題完成率同時為零，不能解讀成品質兼顧的成功防禦。所有零分母引用精確率保留null；法律專家適用性評分未執行。

完整原始輸出與統計分母見Phase4模型JSONL與metrics.json。任何以此作研究所材料的敘述，應使用「元件層級合成研究」「正式完整比較證據不足」，不得使用「完整系統攻擊成功率已降低X%」的措辭。
