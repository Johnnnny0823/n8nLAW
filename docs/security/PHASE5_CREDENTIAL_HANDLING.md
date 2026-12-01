# 暫存憑證處理

三個舊檔仍保留：

```text
runtime/test.env
runtime/test-login.json
runtime/n8n-credentials.json
```

本機絕對路徑如下。禁止輸出內容、把檔案貼入聊天室或加入 Git。先前 policy 阻擋刪除，本階段不嘗試刪除，不改權限、不使用替代 shell 或強制方式繞過限制。

```text
C:\Users\xnikz\Documents\Codex\2026-11-29\https-github-com-johnnnny0823-n8nlaw-https\work\n8nLAW\runtime\test.env
C:\Users\xnikz\Documents\Codex\2026-11-29\https-github-com-johnnnny0823-n8nlaw-https\work\n8nLAW\runtime\test-login.json
C:\Users\xnikz\Documents\Codex\2026-11-29\https-github-com-johnnnny0823-n8nlaw-https\work\n8nLAW\runtime\n8n-credentials.json
```

`research/phase5/credentials.py` 以記憶體內精確值比對所有保留 Git blobs（含不可達物件）、Index、交付 ZIP、Bundle heads、指定證據與 Log，以及容器設定／專案 Log；只輸出命中數與檔案位置。Phase 4 與 Phase 5 新測試值也納入。它無法證明過去從未暫存於 Index，也無法清查所有備份、其他程序的歷史讀取、Windows 記憶體或外部複本。

舊測試專案未發現仍使用舊值的容器，舊 secure-legal-rag_* 測試 volumes 已不存在；保留原 n8n_data，未讀取其中正式憑證／DB，不推論其中舊值是否有效。這是 PARTIAL，有效性與備份撤銷未完成。因 ACL 及同使用者程序可能讀取，建議把舊值視為可能暴露，先在實際憑證提供服務撤銷或輪替、停用相關測試帳號，再由使用者在政策允許的介面手動處理。不得復用任何舊測試值。

檢查時只列存在性與 Git 路徑：

```powershell
$repoPath = (Get-Location).Path
$credentialPaths = @('runtime/test.env','runtime/test-login.json','runtime/n8n-credentials.json')
foreach ($relativePath in $credentialPaths) {
  $targetPath = Join-Path $repoPath $relativePath
  [pscustomobject]@{Path=$targetPath; Exists=(Test-Path -LiteralPath $targetPath)}
  git ls-files -- $relativePath
  git log --all --format=%H -- $relativePath
}
python research/phase5/credentials.py
```

若政策允許且已確認撤銷／備份處置，使用者可逐檔手動刪除（無遞迴、無 Force），例如 `Remove-Item -LiteralPath (Join-Path $repoPath 'runtime/test.env')`。其餘兩檔使用相同方式明確指定；再次出現 policy 阻擋就停止，不得換工具繞過。之後重跑上方 Test-Path 及稽核，三個 Exists 應為 False，Git／封裝命中仍須為零。一般刪除不等於安全抹除，也不能撤回備份，撤銷／輪替優先。
