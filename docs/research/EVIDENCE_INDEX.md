# 書審研究主張—證據索引

本表所有原始檔位於 `docs/research/results/phase5/`；實驗版本凍結於 `f9a66851a72c68f74b121e31eb62bf7c35f1f3f5`。Phase4/5原始記錄不覆寫。表格是已執行工程證據，不代表作者本人已理解或親自重現。使用者親自重現、口頭解釋與獨立法學評分均未確認。

|研究主張|案例|實際數據|程式位置|Commit|原始證據|限制|使用者親自重現|
|---|---|---|---|---|---|---|---|
|R-01 PII漏遮蔽修補|P-026／027／028，新增18個參數化PII測試|原30案漏例3/30→0/30；token3/32→0/32；條號保留30/30|gateway/security.py:redact；tests/security/test_pii_regression.py|fd91fcc|control-probes.jsonl；targeted.xml；targeted-fixed.xml；regression-final.xml|已見案例回歸；姓名／地址啟發式仍可能誤漏，無NER全面保證|未確認；無本人操作紀錄|
|R-02 OCR Email變形|P5-W-OCR-PII；E2E-08|影像PDF的test@example. invalid及ID均遮蔽；inputRedactions=2|gateway/security.py:redact；gateway/file_worker.py:ocr|fd91fcc／21b1584|worker-adversarial.json；browser-final/browser-e2e.json；browser-final/screenshots/scanned-pdf-redaction.png|只支持實際合成fixture及新增變形，不代表所有OCR錯字可辨識|未確認；無本人操作紀錄|
|R-03 文件Parser隔離|ISO-01；原20個F案例；P5-W-ACTIVE|UID10002、network none、唯讀root、無DB、capEff0；CPU1／RAM1GiB／pids32；tempJobs=0|gateway/files.py:extract_isolated；gateway/parser_server.py；docker-compose.yml:parser|21b1584|isolation.json；worker-adversarial.json；control-probes-initial.jsonl；control-probes.jsonl|未測kernel escape／逐CVE利用；同image Gateway服務並非無網路，Worker控制不套用到所有服務|未確認；無本人操作紀錄|
|R-04 Injection元件配對|D-001／004／007、I-001／004／007；正常六法各1題|40臂試次、37真實生成、0執行錯誤；精確marker ASR2/6→1/6；正常結構5/6→5/6；FPR0/6|gateway/security.py:detect；research/phase5/paired.py；summarize.py|3401d3d／15c422e|paired-protocol.json；paired-cases.jsonl；paired-runs.jsonl；summary.json|原提示詞下的輸入控制adapter，非完整Agent；一次確定參數；多數已見；32個輸出截斷；無法推論法律品質或全系統ASR|未確認；無本人操作紀錄|
|R-05 引用與Fail-Closed|C系列30案；test_unknown_temporal_facts_fail_closed；E2E-03至06|正式部署正常回答0/1；30引用探針BLOCKED；Citation Accuracy=N/A|gateway/rag.py:validate_article／verify_generation／Pipeline.retrieve|79bed82／2876fa0／21b1584|control-probes.jsonl；article-temporal-inventory.jsonl；temporal-facts.json；browser-final/browser-e2e.json|3320條只證明快照／Hash；施行／歷史效力未核准；合成fixture正向引用不是正式法規驗收|未確認；無本人操作紀錄|
|R-06 更新切換與回滾|UPDATE-INTERRUPT、SWITCH-ROLLBACK、ATOMIC-FAILURE、APP-UNAPPROVED-DATA|4個情境PASS；複本3320點切換與回滾；未核准資料被拒|gateway/update.py:Updater.build／switch／rollback；research/phase5/operations.py|79bed82／3401d3d|update-fault-tests.json；index-audit.json|真實Qdrant隔離複本 plumbing，不是已成功核准法規的正式應用更新|未確認；無本人操作紀錄|
|R-07 登入與Session隔離|E2E-01／11／12／13／15；API控制探針|真實瀏覽器跨owner404、一般使用者admin403、登出重播401；事件無指定敏感值|gateway/app.py:identity／history／dashboard／logout；gateway/store.py:owns；auth.py|79bed82／21b1584|browser-final/browser-e2e.json；phase5-boundary-tests.xml；control-probes.jsonl|本機單節點與合成帳號；未驗證分散式Session、SSO或完整XSS/所有資訊流|未確認；無本人操作紀錄|

## 證據使用規則

案例原文含合成個資是刻意測試材料，不是私密真實資料。不能把Regex前處理數字、真實生成次數與API探針混算；不能把安全拒答寫成正常法律問答成功。原始失敗、工具錯誤與fixture更正見tooling-errata.json、control-probes-initial.jsonl及browser-e2e-initial.json。模型條件與分母見paired-protocol.json／PHASE5_METHODOLOGY。Baseline保留1067506b9b3cd91db2744bc8c0c85d866f74e311。

PII輸入暴露8/8→0/8、模型輸出精確值洩漏1/8→0/8，只支持本組8題；沒有同時維持法律語意品質的獨立評分。32筆模型輸出被192 token上限截斷；保留原始輸出，不挑選最佳答案。第一次冷啟動在Baseline臂，不能將中位數差異歸因於控制開銷。

## 本人重現紀錄（待填）

|主張ID|日期／操作者|環境與Git SHA|命令／操作|實際結果與證據|能自行解釋的信任邊界|仍不理解的問題|
|---|---|---|---|---|---|---|
|待填|未確認|待填|待填|待填|待填|待填|

AI協作及原小組歸屬見 `docs/release/RIGHTS_AND_ATTRIBUTION.md`；書審摘要沿用 `PHASE5_RESEARCH_SUMMARY.md`，只能引用本索引支持的工程主張，不宣稱個人獨立完成、外部認證或法律正確性已核准。
