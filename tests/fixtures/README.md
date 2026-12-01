# 合成資料說明

所有 ID、手機、信用卡、email、姓名、地址及法條 fixture 均為合成測試字串。任何帶官方 lawName/sourceUrl 的 fixture 只是在測試驗證邏輯，**不代表該合成文字是官方法條**，也不可匯入正式資料庫。

development 用於建立規則；holdout 於規則固定後執行，結果保留誤判／漏判，未再據此調參。兩者由同一作者／AI 產生，不是獨立第三方盲測。測試有意包含已知不會被規則攔截的語意／編碼攻擊，以記錄限制。

container_smoke 只在 disposable Compose volumes 使用 6 筆明示合成資料驗證連線與 alias，不是六法資料內容評測。執行後清除自建測試資料，不可截圖宣稱正式法律問答成果。
