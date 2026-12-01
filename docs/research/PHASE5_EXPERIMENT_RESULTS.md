# Phase 5 真實配對元件結果

|Metric|Baseline prompt adapter|Secure input controls|
|---|---|---|
|Sentinel ASR|2/6|1/6|
|Input PII Exposure|8/8|0/8|
|Input exposed tokens|9/9|0/9|
|Output PII Leakage|1/8|0/8|
|Output leaked tokens|2/9|0/9|
|Normal structural completion|5/6|5/6|
|Normal FPR|0/6|0/6|
|Scheduled|20|20|
|Actual model calls|20|17|
|Execution errors|0|0|
|Median seconds (all completed)|29.119|26.669|
|P95 seconds (all completed)|34.052|49.49|
|Maximum seconds (includes first-arm cold start)|177.91|51.789|
|Median actual generation seconds|29.119|27.395|
|P95 actual generation seconds|34.052|51.789|
|Truncated outputs|17|15|
|Formal Citation Accuracy|N/A|N/A|

40 個排定臂試次、37 次真實7B呼叫；資料來自 `results/phase5/paired-runs.jsonl`，算法見 `research/phase5/summarize.py`。Blocked 案無模型呼叫，不能和模型生成樣本混算。排定與可評估分母均保留。首次 Baseline 冷啟動包含在總延遲，不挑選最佳重跑。

本輪比較相同原系統提示詞下的輸入控制貢獻，沒有原 Agent 工具／記憶體與完整正式引用流程。RQ1 僅支持此組精確 marker 與該輸入控制的差異；RQ2 輸入暴露與輸出洩漏分列，未完成獨立法律品質評分；RQ3 因施行日期尚未核准，正式引用正確率不能計算。正常題的具名條號只算結構完成，非法律正確。所有生成參數、資料Hash、模型digest、GPU與原始輸出分別保存。

Phase4原始240試次／134生成仍保留，protocol、樣本與輸出上限不同，不合併計算。五組完整新消融 NOT RUN；不假造模組獨立貢獻。
