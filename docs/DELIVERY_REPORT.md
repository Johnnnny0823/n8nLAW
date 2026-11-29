# Secure Legal RAG 交付報告

## 交付判定

已完成可執行的安全工程版本與合成驗證，**尚未滿足正式六法與研究評測的全部 Definition of Done**。未聲稱正式法律服務可上線，也未捏造未完成的模型／法律評測。

## 1. 架構差異

原前端直連 n8n Agent，改為同源 Gateway 統一授權、遮蔽、強制檢索與引用驗證；n8n仍編排固定Ollama呼叫，Qdrant仍儲存法規。Mistral／Google Drive路徑移出預設部署，改本地OCR與可信來源維護CLI。Simple Memory改為有owner／TTL／刪除的SQLite，不新增不必要的PostgreSQL服務。

## 2. 修改及新增檔案

完整清單見同目錄 `CHANGE_MANIFEST.txt`。主要分組：

- gateway/：app、auth、security/rules、files/file_worker、rag、update、store、warmup。
- frontweb/：保留頁面風格，接Gateway登入／session、安全狀態、引用與admin事件表，純文字呈現。
- n8n/：兩份可匯入JSON與操作說明；原流程完整保留在基線Git歷史。
- Compose/Dockerfile/.env.example/requirements：網路、權限、資源、固定依賴與可取得OS修補。
- tests/、scripts/、.github/：安全／整合／browser、固定split分類評測、真實服務smoke及未推送的CI設定。
- docs/：修改前稽核、威脅模型、架構／隱私、研究方法／結果／限制、4份學習筆記。

## 3. 發現與修補

無驗證入口、session owner缺失、可省略檢索、先外傳文件、弱上傳驗證及先刪庫更新均有程式修補與對應測試；注入、PII及native解析只能降低風險。原版已存在的文字／檔名escaping不是本次新漏洞。[完整狀態](security/VULNERABILITY_REPORT.md)。

## 4. 實際完成

個別登入與權限、限流／大小／deadline／同源、短期隔離記憶、local OCR、多重上傳檢查、可配置注入偵測、前後PII遮蔽、強制檢索、證據ID／法條引用獨立驗證、來源／版本／hash、新庫切換／回滾、可存取控制的真實事件統計與使用者提醒、可執行測試與學習筆記。

## 5. 尚未完成及原因

未建立經人審生效日期的完整官方六法；網站新版結構已修正，但部分條文尚未生效，不能以修正日代替施行日。未完成完整原版／新版同條件評測與外部法律評分；未實測7B完整問答／GPU穩定性；原生依賴仍有未修補advisory；自動版本審查排程、強隔離parser、正式多節點身份／容量治理仍待補。詳見 [限制](research/LIMITATIONS.md)。

## 6. 測試指令與結果

README、METHODOLOGY列出可重現指令。最終次數與實際服務結果見 `research/results/verification.json`；依賴與容器摘要見同目錄。未推送，所以GitHub Actions仍未執行，不能宣稱雲端CI通過。

## 7. 前後比較

README架構表是可由程式比對的控制前後差異；基線沒有Gateway／owner／引用驗證／staging。保留集TP10/TN7/FP1/FN2只評估新規則，不是完整前後ASR實驗。完整比較保留未測，避免不同模型／資料／OCR條件導致不公平數字。

## 8. 仍存在的風險

規則語意繞過與正常問題誤擋、未標籤PII、模型法律推理錯誤、有效日期資料品質、原生parser漏洞、主機／n8n管理員信任根、單程序限流、SQLite磁碟殘留，以及掃描未有修補版的OS/advisory。引用「已比對」不等於案件「已確定適用」。

## 9. 啟動與Demo

依README建立venv、安裝lock、bootstrap（自己設定新密碼）、build Gateway與Qdrant、暫時啟用管理override下載模型、匯入credential/workflows、publish後回到預設Compose並預熱。開localhost:8088。先用問候／合成PII／壞檔／注入展示，再於一次性合成庫執行smoke；正式法律問答必須先人工核對官方版本並匯入，不可把合成庫當作正式法規。

## 10. 個人研究成果摘要

把課程RAG專題轉成可審查的安全工程案例：從信任邊界與既有反證開始，把授權、資料最小化、生成權限、引用證據及更新完整性實作成程式控制，再以合成攻擊、失敗案例與文件說明限制。這是使用者主導、AI協作的延伸成果；原小組功能保留歸屬，不宣稱獨立第三方驗證或CVE。

## 11. Branch與Commits

分支 `feature/secure-legal-rag`，基線 `1067506`；`f7322ee`保存修改前稽核，`79bed82`為主要程式／測試實作，`2876fa0`改善證據代碼引用與增加拒絕測試，`fc9c183`讓尚未建立法規庫的新部署回覆證據不足。文件commit見交付Git bundle的 `git log`。沒有推送或修改上游組員Repository。

## 12. 需要你參與的事項

建立自己的帳號／密碼；核對官方六法版本、生效日期及待生效條文排除清單；在自己的資源下驗證7B／GPU；找法律與資安審查者設計真正獨立保留集與同條件比較；處理剩餘native依賴與正式部署治理。透過學習筆記重跑測試、回答主動回想題，確認能自行解釋修改，而非只展示畫面。
