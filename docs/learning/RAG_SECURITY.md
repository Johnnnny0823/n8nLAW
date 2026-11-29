# 主動回想：檢索、引用與法規版本

原版已在主流程做條號 regex 初切，不能把「新加入依條文切塊」當成本次全部新創。問題在 sub.json 又固定 2000 字切割、缺版本／來源／hash，而且檢索只由 system prompt 要求，模型可以不做。

閱讀 `gateway/rag.py:is_legal/Pipeline.retrieve/validate_article/verify_generation`。只有精確問候白名單不檢索；其餘強制先查，沒有合格證據就不呼叫生成。候選片段須在來源 allowlist、版本／時間條件內，且無命中注入或 PII。來源 URL 由伺服器證據決定，不能讓模型自行宣告 verified=true。

驗證單位是「完整 quote 等於本輪檢索原文、法律名與阿拉伯條號相同」。answer 內出現未支援條號就整體停止呈現，降低把壞引用藏在正文的情況；嚴格格式會影響正常完成率，也不檢查其他未帶條號的推理事實。不是語意正確性證明。retrievedAt 是擷取日，effectiveDate 是經維護者審查生效日，version 是官方修正資訊，三者不能混用。

實際小模型曾把「民法第184條」整段放到lawName、讓articleNumber空白；驗證器確實拒絕。改進後優先只讓模型選本輪E0–E7，程式直接附上原文與metadata，不再要求模型複製長條文。未知代碼照樣拒絕，完整物件引用仍需逐字比對。練習比較「讓模型產生原文」與「讓模型指向伺服器已有證據」的信任邊界差異。

`gateway/update.py:parse_law/build/switch/rollback` 沿條文結構保留項目換行，不任意跨條切割。完整來源抓取與版本核對後再建新庫，count 成功再一次切 alias；舊庫保留。hash 防意外變更，不能防有寫入權限的攻擊者重新算 hash。沒有寫入 key 的模型不能更新資料庫。

本版保留 vector similarity + metadata filtering，沒有導入 hybrid search/reranker，因為缺人類標註 benchmark，不能只靠名詞宣稱提升。需要未來以各法跨類問題、正解條文、時態與難例計算 Recall@K，才知道瓶頸。

驗證：`python -m pytest tests/integration/test_rag_update.py tests/security/test_controls.py -q`。實際 Qdrant smoke 只證明合成庫切換／回滾與連線，不代表六法正式內容正確。

練習／追問：

1. 法條存在與適用於個案為何不同？verified=true 的範圍應怎麼說？
2. 故意改一字 quote、改成不存在的法律、未來 effectiveDate，應各在哪一層拒絕？
3. 若 staging 第三批上傳失敗，舊服務還能檢索嗎？指出 alias 何時改動。
4. 新庫條文突然少 90%，為什麼成功 HTTP 200 仍不能切換？
5. 保留舊庫但已超過 30 天時，回滾與查詢 freshness 如何衝突？
