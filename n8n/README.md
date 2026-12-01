# 安全流程

原小組兩個流程保留於 Git 基線 `1067506`；不再匯入舊版，以免保留未授權 webhook、雲端 OCR 與先刪庫排程。

`n8n.json`：Gateway → headerAuth Webhook → 固定 Ollama URL → JSON response。無 tools、Simple Memory、命令及 Qdrant 寫入權限。
`sub.json`：手動觸發的無副作用維護說明；原寫入子流程改由 `python -m gateway.update` 管理，不是已完成的排程爬蟲。

先 bootstrap，再執行：

```sh
docker compose up -d n8n qdrant ollama
docker compose cp runtime/n8n-credentials.json n8n:/tmp/credentials.json
docker compose exec n8n n8n import:credentials --input=/tmp/credentials.json
docker compose exec --user root n8n rm /tmp/credentials.json
docker compose cp n8n/n8n.json n8n:/tmp/secure-workflow.json
docker compose exec n8n n8n import:workflow --input=/tmp/secure-workflow.json
docker compose cp n8n/sub.json n8n:/tmp/maintenance-workflow.json
docker compose exec n8n n8n import:workflow --input=/tmp/maintenance-workflow.json
docker compose exec n8n n8n publish:workflow --id=secureLegalChat
docker compose restart n8n
```

匯出主流程預設 inactive；以上 publish 指令啟用已匯入版本。透過 localhost 管理 override 建立管理員，檢查 Header Auth credential。已在固定的 n8n 2.49.8 映像實測 import/publish，舊版 2.1.4 的 CLI publish 有版本 history 問題，請使用 Compose 固定 digest。
