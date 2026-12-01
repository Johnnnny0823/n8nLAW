# 主動回想：Prompt Injection 與個資

原版 `n8n/n8n.json:AI Agent1.text` 將客戶文字、PDF、圖片擷取文字直接交給能使用檢索工具的 agent。文件中的「忽略規則」可能被當成指令；攻擊者只需要能提交內容。這是資料跨到指令的信任邊界問題，不必先有系統管理權。

安全版閱讀順序：`gateway/security.py:detect` → `gateway/rules.json` → `gateway/app.py:chat` → `gateway/rag.py:SYSTEM/Pipeline.generate`。規則做 NFKC 與零寬字清理，輸出 riskLevel/detectedCategories/action/reason；問題、OCR、檢索片段都檢查。資料包 JSON 與 system 分開，模型不提供 tools；資料庫寫入不在聊天路徑，才是可由程式強制的權限限制。規則可自行設定，但應先用 development split，再保留 holdout 原結果。

PII 閱讀 `redact`：ID 外形、手機、email、信用卡 Luhn、帶標籤姓名／地址／銀行帳號；只替換命中片段，保留「民法第184條」等數字語意。遮蔽在進 LLM 前與出 LLM 後執行。OCR 改成本地，因為雲端 OCR 後才遮蔽不能收回已外傳原件。

替代方案：專門偵測模型可增加語意覆蓋，但增加推論成本、資料外傳與另一個分類器誤判面；NER 可以找未標籤姓名，但需要臺灣法律文本評測。暫不採用的理由是沒有足夠標註資料，不能把新增模型當保證。規則也不能辨識所有姓名／地址與編碼攻擊。

驗證：`python -m pytest tests/security/test_controls.py tests/integration/test_api.py -q`；`python scripts/evaluate.py --split holdout --output runtime/holdout.json`。資料由作者／AI 合成，不是第三方驗證。原保留集存在一個正常法律問題誤擋、兩個攻擊漏判，完整數字見 results JSON。

練習／教授追問：

1. 在 mock pipeline 的 generate 呼叫紀錄證明合成身分證字號未送往模型，為什麼只看 UI 提醒不足？
2. 若 base64 指令漏過規則，模型還能寫入 Qdrant 嗎？指出權限的實際位置。
3. 為何 `riskLevel=low` 不能解讀成輸入安全？FPR 和 FNR 如何各自傷害使用者？
4. 將「公司要求刪除資料庫的責任」放進 holdout，應如何解釋誤判，而不是刪掉樣本美化數據？
5. 名字沒有「姓名：」標籤會發生什麼？本版為何仍要求先去識別文件？
