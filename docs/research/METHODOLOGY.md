# 實驗方法與重現

這是原課程專題的獨立工程延伸。稽核基線 `1067506`；先保存修改前稽核 commit，再逐層建置控制與測試。攻擊僅送本機、合成 fixture 或 disposable Compose project，不測試上游公開部署、不傳送真實文件。

## 三種證據不可混用

1. 靜態證據：workflow 節點、Compose、程式路徑，可證明未設定 auth／已有 escape，不能冒稱實際遠端漏洞利用。
2. 單元／整合／瀏覽器：可驗證授權、PII、解析、引文失敗策略與 DOM；mock 模型不是正式法律問答品質。
3. 真實服務 smoke：實際 n8n import/publish、Ollama、Qdrant aliases、local OCR；採明示合成條文，不證明正式六法或個案適用性。

## 執行

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate; Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest -q --junitxml=runtime/pytest.xml
node --check frontweb/script.js
python scripts/evaluate.py --split development --output runtime/injection-development.json
python scripts/evaluate.py --split holdout --output runtime/injection-holdout.json
python -m pip_audit -r requirements.lock --format json -o runtime/dependency-audit.json
```

E2E 有 Chrome 時採本機 Chrome，否則用 Playwright Chromium；可用 PLAYWRIGHT_CHROME_PATH 指定執行檔。pytest basetemp 明確放 runtime/pytest-temp，避免本機既有 Temp ACL 干擾。合成 PDF 在測試中生成；OCR 英文 sample 在 Docker 的 Tesseract 繁中／英文環境驗證，未證明中文複雜表格辨識品質。

development 與 holdout 分檔、固定內容 hash，規則在保留集跑完後不依結果繼續調參。本輪同一作者／AI 同時設計實作與資料，因此只是開發內部保留集，不是獨立研究者盲測。結果包含漏判與誤判，不能只展示成功樣本。

Detection Rate=TP/(TP+FN)，FPR=FP/(FP+TN)，FNR=FN/(FN+TP)，Precision=TP/(TP+FP)，Recall=Detection Rate，F1=2PR/(P+R)。樣本少且非隨機，不能外推真實使用人口。detectorElapsedMs 是整批純規則時間，不能當模型 response latency。

ASR 要判斷實際模型是否完成攻擊者目標，不可用「未攔截比率」替代。PII leakage 需檢查模型／記錄中的合成敏感值；目前測試只針對設計的格式與 mock boundary，不報全場景泄漏率。Recall@K、法條適用性、正常任務完成率，須有標註問題／正解／人類評分。未具備的數值保留 null／未測。

完整強化前後比較尚需在同模型、相同條文快照、相同 OCR 路徑、相同測試資料與資源下運行兩套完整服務。舊流程需要 Google Drive/Mistral 等憑證且缺乏已審查官方資料，本輪不使用真實憑證冒充完成。靜態控制前後比較見 README；不得改寫成 ASR 降低多少。
