# 主動回想：容器與文件解析

原版已將四個發布埠綁 127.0.0.1，這個共同維護成果必須保留。這次進一步只公開 Gateway loopback 埠，n8n、Ollama、Qdrant 進 internal 網路，不把網路可達當認證。

閱讀 `docker-compose.yml` common 設定、gateway/n8n/qdrant/updater 的環境變數、`Dockerfile`、`gateway/files.py/file_worker.py`。Gateway 是非 root、read_only、tmpfs、drop capabilities、no-new-privileges、CPU/memory/PID 限制；Qdrant read/write key 分離，只有 updater 收到寫入 key。n8n execution 保存關閉；正式流程沒有 code／shell tool，且封鎖相關 nodes。

每張 image 用 digest 固定 bytes；這提高重現性，不代表永遠安全。Python requirements.lock 固定 runtime transitives，pip-audit 查已知 advisory，Trivy 包含 OS/native packages。供應鏈攻擊與尚未公布漏洞不會因掃描零結果消失。Pillow 曾在本輪掃描回報修補版本，已升級再測，而非忽略掃描失敗。

更精確地說，這裡固定的是上游FROM映像digest；Gateway與Qdrant衍生映像仍會取建置當日apt安全更新，並非可重建出完全相同bytes的hermetic build。研究結果保存當次掃描映像ID與版本；正式發布應另保存最終image digest／套件清單及更新流程，不能只依本機local tag辨識。

文件副檔名、MIME、magic number 都可被偽造；三者一致仍要實際解析與大小／頁數／像素限制。子程序可被 kill，Linux 再限制 CPU／address space，但與 Gateway 共用容器 UID 和 network，並非強沙箱。若正式接收不可信文件，獨立無網路解析 worker、seccomp／AV 是進一步方案。

可攜預設 CPU，`docker-compose.gpu.yml` 額外要求 NVIDIA GPU；不可為了測試改動使用者既有 Ollama 的公開埠或 volume。管理 override 僅用於設定 editor／下載模型，完成後回到預設 Compose。

驗證：bootstrap 後 `docker compose config --quiet`；`python -m pytest tests/integration/test_files.py -q`；`pip-audit -r requirements.lock`。完整容器 smoke 指令見研究紀錄。PyMuPDF 採 AGPL／商業雙授權，散布方式需確認所選授權條款；見套件官方授權資訊，不能因技術可用忽略依賴授權。

練習／追問：

1. 127.0.0.1 與 Docker internal 各限制哪一段流量？為什麼 Gateway 另有 edge 網路？
2. 拿 read key 嘗試建 collection 應得到什麼結果？n8n 是否持有 write key？
3. read_only 容器如何允許 SQLite／OCR 暫存？找出 volumes 與 tmpfs。
4. `latest` 與 digest pin 的更新責任如何不同？
5. 為什麼「解析子程序逾時」不等於「能防所有 PDF 原生程式漏洞」？
