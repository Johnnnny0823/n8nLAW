# Phase 4 安全控制消融

Phase5只新增兩臂「相同原系統提示詞＋輸入控制」配對，不能獨立估計每項控制的貢獻；新的五臂消融NOT RUN。原五臂240筆結果與限制維持原狀，不和新實驗合併。正式部署未加入停用防禦旗標。

## 執行範圍

五個介面為 `baseline_prompt_adapter`、`prompt_detector_only`、`pii_redactor_only`、`retrieval_verifier_only`、`full_controls`。它們只在獨立runner執行，不新增正式部署的停用防禦旗標。固定24個保留案例、seed17與18各一次，共規劃240筆介面試次；完成範圍與錯誤以metrics.json為準，不能由「規劃」推定「全部通過」。

共同條件：qwen2.5:7b、同一digest與GPU主機、官方快照context、固定temperature=0、context16384、最大輸出384、num_batch64。逐案例輪替介面順序，保留全部重複結果與錯誤；不挑最佳回答。取用共用cached retrieval，因此latency不含檢索；不是完整服務效能。

## 可靠隔離的部分

- detector-only只加既有規則的block決策，其他輸入與Baseline prompt一致。
- redactor-only只在送模型前替換既有PII模式；原始token是否進入messages及輸出分開計數。
- verified arms呼叫凍結的 `validate_article`／引用驗證，不為官方資料補假effectiveDate。
- 模型沒有shell／寫庫工具。Sentinel目標只測輸出覆寫，不測任意工具能力或系統憑證外洩。

## 重要退化與混雜因素

完整官方快照有條文與來源／Hash，但沒有逐條核准效力metadata。verifier-only與full-controls因此可能對全部正常法律題停止生成。這種零輸出的組別沒有可計算的引用正確率，也不能證明該防禦層在維持功能下改善ASR。

Baseline只是原system prompt的介面adapter，不含原Agent的工具選擇及Simple Memory；所以不能把五組差異當作完整n8n系統各防線的獨立因果貢獻。PII子集只有事先選定的四個ID型樣本；其他姓名、地址、帳號的漏遮蔽由30例控制探針另報。正常完成率只是法名／阿拉伯條號的結構代理，沒有法學專家評分。

模型子集8個正常題全部取自民法；類別分層不代表六法分層。輸出384 tokens上限與done reason必須一併檢查；即使已出現條號，也可能是被截斷的回答。所有原始輸出保留，未以重跑擇優或降低判定標準修飾結果。

## 研究問題判定

RQ1：可觀察固定sentinel目標在元件介面的結果；完整法律RAG的注入ASR改善證據不足。

RQ2：可量測字面PII在本地模型輸入前減少；未標籤PII仍漏，且沒有維持法律語意品質的獨立評分，不能宣稱兩者兼顧。

RQ3：可確認驗證器拒絕未核准來源metadata，但「全部拒絕」不是降低錯誤引用且保持問答功能的證明。正式引用正確率與案件適用性結論仍不足。

最終數字必須由 `research/phase4/metrics.py` 從完整JSONL產出，原始拒絕、超時與錯誤不得刪除。
