# 舊三檔的人工撤銷與安全處理

本次不輸出原文、不刪除、不截斷、不改ACL，也不使用其他工具繞過先前blocked by policy。三檔位置及逐檔Test-Path／Git驗證命令見 `docs/security/PHASE5_CREDENTIAL_HANDLING.md`。尚未確認外部副本、備份或原n8n_data中的有效性；服務未啟動不等於密碼已撤銷。

|項目／用途|本人應執行的處置|處理後驗證|
|---|---|---|
|runtime/test.env中的n8n Gateway header key|辨識實際持有該值的測試服務與Header Auth credential；若曾復用，僅在該服務輪替，停止使用舊值|新值的合成測試成功；舊值請求該已確認測試服務應被拒，不能把秘密送到未知外部站點|
|Qdrant read/write key|確認實際測試instance；輪替server設定與其授權client，控制影響範圍|舊read/write key拒絕、新read僅查詢、新write限維護端；保留狀態碼，不記錄Header|
|runtime/test-login.json的合成帳號密碼|停用或換密碼，撤銷該測試服務全部Session；不更動未知正式帳號|舊密碼不能登入，舊Session不能存取；不只清瀏覽器Cookie|
|runtime/n8n-credentials.json的Header Auth匯入|核對匯入過的測試n8n，停用舊credential並更新對應workflow設定；未找到仍須記錄unknown|舊credential不能呼叫授權路徑；新測試只使用新值|
|N8N_ENCRYPTION_KEY|這是儲存憑證的加密金鑰，不是一般API key；不得直接替換既有DB的值以免無法解密|若舊測試DB已不存在，將舊值退役不復用；原n8n_data未稽核，需擁有者依確切版本的支援遷移程序、備份與復原驗證另行處理，本次不操作|
|副本、備份、其他程序讀取|確認ZIP、備份、同步資料夾、同帳號程序與持有者；有暴露可能即優先撤銷／輪替|紀錄已處理位置、保留期限、處理者及未能確認範圍；一般刪檔不會撤回備份|

目前舊secure-legal-rag測試服務／volume未在前次稽核中找到，原n8n_data保留；不能據此宣稱原DB或外部副本的舊值已失效。Phase5私有設定使用新合成值；lab已停止，這些新設定仍不可打包或復用成正式服務帳號。

確認撤銷／備份處理後，若政策允許，由本人使用原文件提供的 `Remove-Item -LiteralPath` 明確指定單檔，無Force、無遞迴；再次阻擋就停止，勿換shell／工具、改權限或清空內容。不要在此階段啟動自動刪除。

本人紀錄：用途／服務、處理日期、新舊驗證狀態碼、撤銷者、備份狀態與最終Test-Path結果皆**尚未確認**。記錄不含憑證原文。完成後重跑記憶體內精確值比對及Gitleaks；檢查完整Git歷史，不只工作目錄。
