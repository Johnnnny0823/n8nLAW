# Phase 4 發布驗收

**CONDITIONAL GO：僅限本機、合成資料、受限研究展示。正式公開法律諮詢／真實敏感文件服務未獲准發布。** 必要現行法、正向問答、安全完整性及研究比較未全通過，不能升為GO。若欲以正式服務用途發布，必須先解除以下阻擋與失敗。

PASS＝本列範圍有實際證據；FAIL＝已確認未通過；BLOCKED＝外部／資料／環境前置未具備；NOT RUN＝尚未執行；PARTIAL＝只完成部分。不得跨列替代驗收。

|項目|狀態|證據與限制|
|---|---|---|
|基準／隔離|PASS|兩個detached worktree保持乾淨，原始SHA不變；候選修正另列|
|候選完整回歸|PASS|79 passed，0 failures/errors；非全模型測試|
|固定200例與holdout|PASS|40/160 split、SHA256、ERRATA與原始結果；未第三方盲審|
|官方六法文字／索引結構|PASS|3320點，全回讀hash一致，保存原HTML與獨立條號清單|
|官方六法現行效力／引用|BLOCKED|逐條施行日期未核准；30引用案例無有效canonical正例|
|7B／embedding／實際GPU|PASS|固定digest，真實模型與VRAM；非全GPU／非長期穩定性保證|
|n8n模型路徑及跨時段可用性|PARTIAL|RAM不足失敗保留；專屬Ollama重啟預熱後單例生成成功，仍不保證持續可用性|
|正式法律正向問答全流程|PARTIAL|有真實呼叫與安全拒絕，未驗收正向答案及官方來源顯示|
|PII完整性|FAIL|未標籤姓名／帳號／地址3/30案例漏，另有OCR變形Email殘留；不接收真實敏感文件|
|解析器與服務秘密／DB獨立邊界|FAIL|同UID子程序可讀父程序環境與DB；不代表已有PDF RCE，但現有資源限制不是完整沙箱|
|JPEG缺陷候選回歸|PASS|586a2e1；15次native已知案例回歸，原FAIL保留|
|更新切換／回滾故障|PARTIAL|研究快照Qdrant故障通過；正式審核資料application成功更新BLOCKED|
|完整舊／新系統比較|BLOCKED|原Agent文字探針HTTP500／逾時；外部OCR未驗收；元件adapter不替代|
|元件消融執行|PARTIAL|240試次，0錯誤；verified arms退化拒答，因果／品質結論不足|
|法律專家／獨立紅隊／未來外部holdout|NOT RUN|未取得獨立審查，不宣稱法學或泛化能力|
|Native與容器依賴|PARTIAL|五映像均完成掃描，93個advisory逐項台帳；函式／build及修補驗收未完成|
|CVE利用與bundled native全面驗收|NOT RUN|已做靜態條件與權限檢查；未逐一觸發93個ID，也未全面覆蓋wheel內建native|
|舊暫存秘密|PARTIAL|3檔仍在；未發現Git／已檢查封存／容器使用，備份與歷史讀取未知；未刪除|
|瀏覽器登入／隔離／OCR／事件／登出|PARTIAL|見逐步browser-e2e；正向法律鏈未完成，不以授權通過補足|
|長時間負載／故障恢復／複雜繁中OCR|NOT RUN|短期合成OCR不等於代表性真實文件品質|
|GitHub雲端CI／推送／合併／Release|NOT RUN|遵照使用者要求不執行；PR僅草稿，tag僅建議|

建議版本為 `v0.2.0-alpha`，本輪查核本機及origin均無既有tags；僅建議，不建立tag。README、CHANGELOG、PR草稿、原始證據與hash manifest構成可審查交付；沒有推送、合併main或建立正式Release。發布前仍須使用者確認，且確認不能把未驗收項目變成PASS。

重現步驟見 `research/phase4/README.md`。舊憑證人工處理見 `security/TEMP_CREDENTIAL_HANDLING.md`。Gate結果同時保存為release-gates.json。
