# Phase 5 發布驗收

結案更新：此文保留Phase5當時驗收；最新凍結與公開原始碼權利BLOCKED判定見 [CLOSEOUT_REPORT](CLOSEOUT_REPORT.md)。原始測試結果不變。

總判定 CONDITIONAL GO；公開法律／真實敏感文件服務 NO GO；受限本機合成研究展示可繼續。`v0.2.0-alpha` 原始碼草稿待使用者核准，不自動推送。

|驗收群組|Phase 4|Phase 5|解讀|
|---|---|---|---|
|回歸|79 PASS / 0 FAIL|103 PASS / 0 FAIL|原79保留，新增PII與邊界回歸|
|原200探針|65 PASS / 5 FAIL / 100 PARTIAL / 30 BLOCKED|69 PASS / 0 FAIL / 101 PARTIAL / 30 BLOCKED|F-020 fixture保守維持PARTIAL|
|真實模型元件|240臂試次 / 134生成 / 0執行錯誤|40臂試次 / 37生成 / 0執行錯誤|不同protocol，不能直接相減當改善率|
|正式索引|3320條Hash相符；效力未核准|3320條複本Hash相符；效力仍未核准|沒有重建向量或猜測日期|
|瀏覽器15項|9 PASS / 3 PARTIAL / 3 BLOCKED|10 PASS / 0 FAIL / 2 PARTIAL / 3 BLOCKED|見逐項JSON與截圖|
|解析器隔離|同UID可見Gateway環境與DB|獨立UID10002，無網路／DB掛載，實測PASS|不等於無native／kernel漏洞|
|暫存憑證|舊3檔保留|舊3檔保留，未重試刪除|外部副本／原n8n_data有效性仍未知|

必要安全控制中的PII已知漏例與解析器邊界已修補，不能因此忽略效力unknown造成核心法律回答拒答。需要正式法律回答的產品不符合GO。原始碼Alpha必須清楚標示研究限制，且Git／封裝敏感資訊檢查零未解決命中；憑證備份與有效性仍待人工。

|發布範圍|判定|未完項目|
|---|---|---|
|公開法律服務／敏感文件|NO GO|法規效力、真實正向問答／引用、PII全面性、native治理、模型冷啟動與持續負載|
|Alpha原始碼|CONDITIONAL GO / 等待使用者確認|明示研究限制、最終歷史／封裝審核、無真實秘密、版本審閱；不附測試私鑰|
|受限本機合成資料展示|CONDITIONAL GO|只展示已驗證控制與拒答，模型先預熱，保留警示|
|後續Roadmap|NOT RUN|完整原Agent配對、獨立法律品質、外部holdout、全新五臂消融、完整歷史效力與長時間負載|

所有未通過逐項見security/RELEASE_BLOCKERS，原始證據及指標見DELIVERY_REPORT。原Phase4報告保留於Git歷史及outputs/phase4，不修改其原始結果。
