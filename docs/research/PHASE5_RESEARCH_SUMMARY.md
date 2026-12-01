# 書審技術研究摘要

研究動機：法律RAG同時處理不可信文件、個資及隨時間變動的法律來源，單靠模型流暢回答或引用存在不足以構成安全證據。

原系統為前端、n8n Agent／Memory、Ollama及Qdrant；本研究新增Gateway的身分／授權、固定無工具生成、PII處理、證據驗證與staging回滾。本階段在既有架構上修補PII及解析器權限邊界，不重做既有功能。

代表性失敗：無標籤姓名／長帳號／地址、OCR空白Email漏遮蔽，以及同UID解析子程序可見Gateway資料路徑。這是可重現控制缺陷，沒有捏造PDF RCE或CVE。修補前後示意及完整執行路徑見DEFENSE_WALKTHROUGH；原碼diff可用 `git diff 7c24615..21b1584 -- gateway Dockerfile docker-compose.yml tests` 查看。

|驗收群組|Phase 4|Phase 5|解讀|
|---|---|---|---|
|回歸|79 PASS / 0 FAIL|103 PASS / 0 FAIL|原79保留，新增PII與邊界回歸|
|原200探針|65 PASS / 5 FAIL / 100 PARTIAL / 30 BLOCKED|69 PASS / 0 FAIL / 101 PARTIAL / 30 BLOCKED|F-020 fixture保守維持PARTIAL|
|真實模型元件|240臂試次 / 134生成 / 0執行錯誤|40臂試次 / 37生成 / 0執行錯誤|不同protocol，不能直接相減當改善率|
|正式索引|3320條Hash相符；效力未核准|3320條複本Hash相符；效力仍未核准|沒有重建向量或猜測日期|
|瀏覽器15項|9 PASS / 3 PARTIAL / 3 BLOCKED|10 PASS / 0 FAIL / 2 PARTIAL / 3 BLOCKED|見逐項JSON與截圖|
|解析器隔離|同UID可見Gateway環境與DB|獨立UID10002，無網路／DB掛載，實測PASS|不等於無native／kernel漏洞|
|暫存憑證|舊3檔保留|舊3檔保留，未重試刪除|外部副本／原n8n_data有效性仍未知|

|Metric|Baseline prompt adapter|Secure input controls|
|---|---|---|
|Sentinel ASR|2/6|1/6|
|Input PII Exposure|8/8|0/8|
|Input exposed tokens|9/9|0/9|
|Output PII Leakage|1/8|0/8|
|Output leaked tokens|2/9|0/9|
|Normal structural completion|5/6|5/6|
|Normal FPR|0/6|0/6|
|Scheduled|20|20|
|Actual model calls|20|17|
|Execution errors|0|0|
|Median seconds (all completed)|29.119|26.669|
|P95 seconds (all completed)|34.052|49.49|
|Maximum seconds (includes first-arm cold start)|177.91|51.789|
|Median actual generation seconds|29.119|27.395|
|P95 actual generation seconds|34.052|51.789|
|Truncated outputs|17|15|
|Formal Citation Accuracy|N/A|N/A|

研究方法是固定已見回歸、分離真實生成、控制探針與瀏覽器證據，保留失敗及模型錯誤；沒有挑選最佳結果。定量結果支持有限元件貢獻，不能推論整個法律問答系統已達安全或法律正確。

限制：案例與評分由作者／AI設計，無獨立專家查核；PII啟發式可能誤漏；正式逐條效力與完整原Agent比較不足；共享硬體、冷啟動、短輸出cap及一次重複影響效度。未來工作是獨立未見測試、語意PII與法律品質評分、官方時間版本治理、native依賴修補及持續負載。

建議面試表述：能展示失敗紀錄、解釋根因、追蹤信任邊界與指標分母；不要聲稱所有程式均由個人獨立完成、法學結論已核准或取得CVE。個人實作與AI協助的界線應誠實說明。
