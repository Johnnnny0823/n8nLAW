# 暫存憑證查核與人工處理

本輪唯讀查核沒有輸出憑證原文，沒有刪除、強制刪除或重試先前被政策阻擋的操作。詳細結果見 Phase 4 `credential-audit.json`。

三個舊檔仍存在，位置相對於本 Repository：

- `runtime/test.env`：舊 n8n／Qdrant keys 與帳號設定。
- `runtime/test-login.json`：舊合成測試帳號密碼。
- `runtime/n8n-credentials.json`：舊 n8n header credential。

查核時這些檔案未被目前 Git index 追蹤，路徑無提交歷史；比對所有可達 Git blobs、已知交付 ZIP／Bundle heads 與報告，未發現舊秘密值。檢查到的 Docker 容器沒有配置舊值，舊測試專案 volumes 已不存在。因此目前沒有觀察到可使用舊值的該專案服務；**不是對所有外部副本的撤銷證明**。本輪隔離服務使用全新隨機值，未重用舊憑證。

上述不存在的是`secure-legal-rag_*`測試volumes。原課程部署的`n8n_data`仍保留，本輪僅唯讀查核其套件metadata／掛載nodes子目錄，未開啟原DB或憑證；不能把這點誤寫成所有原始資料卷都不存在或全部已完成秘密查核。

發布前查核另外納入所有仍保留的Git objects（含不可達blobs）、目前Index及Phase 4新值；結果以最後安全檢查紀錄為準。若過去曾短暫stage後取消，且物件已被清除，缺少操作稽核時無法證明「從未進入過Index」。目前沒有發現留存秘密副本，不等於能排除所有過去行為。

通用掃描的既有2筆歷史命中是空值樣板跨行誤判；本輪目錄另有12筆來自Python映像的公開GPG簽章指紋，不是私鑰。逐位置對照歷史assignments或固定映像的GPG驗簽history，沒有關閉規則或全面allowlist；證據見gitleaks-docs-triage.json與最終歷史掃描紀錄。公開指紋維持原始映像provenance，不當作敏感憑證刪除。

繼承 ACL 含共用 sandbox 群組可修改權限，相同使用者／管理員程序也可能讀取。未取得完整備份、同步、歷史程序存取紀錄，無法排除過去讀取。將舊值視為已退役；若曾複製到其他部署，先在該服務端撤銷／輪替，再處理檔案。刪除本機檔案不能撤銷外部憑證，也不保證清除備份或磁碟殘留。

以下僅供使用者在自己有權限的終端機手動執行；代理未執行。先確認位於正確 clone，僅列出檔案屬性，不使用 `Get-Content`：

```powershell
$credentialRepo = (Resolve-Path .).Path
$credentialFiles = @('runtime/test.env','runtime/test-login.json','runtime/n8n-credentials.json')
$credentialFiles | ForEach-Object { Get-Item -LiteralPath (Join-Path $credentialRepo $_) -ErrorAction SilentlyContinue | Select-Object FullName,Length,LastWriteTime }
# Only after revoking any copies and confirming these are retired test files:
$credentialFiles | ForEach-Object { Remove-Item -LiteralPath (Join-Path $credentialRepo $_) -Confirm -ErrorAction Stop }
# Every result should be False; no contents are printed.
$credentialFiles | ForEach-Object { [pscustomobject]@{ Path=$_; Exists=(Test-Path -LiteralPath (Join-Path $credentialRepo $_)) } }
python research/phase4/credentials.py
```

若仍被政策或檔案權限阻擋，停止並交由系統管理者處理；不要改用其他 shell、強制權限或繞過保護。不要順便刪除 `runtime/phase4`、既有交付成果、資料庫 volumes 或其他專案資料。本輪新建的 `runtime/phase4/config` 也含有效本機測試值，維持忽略、不納入交付封存；結束後停止專屬服務，未經使用者授權不清除檔案。
