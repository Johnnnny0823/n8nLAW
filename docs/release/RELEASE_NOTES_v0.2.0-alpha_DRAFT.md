# v0.2.0-alpha — Draft / Not Published

基於原小組法律AI專題的資安研究原型，僅適用合成資料及受控本機展示。不提供正式法律意見，不應接收真實敏感文件，不適合公開服務或正式商業部署。原始碼再散布權利尚未核准，此版本名未建立Tag或Release。

工程成果：Gateway登入與Session owner授權、輸入／輸出PII遮蔽、OCR變形Email修補、獨立受限Parser Worker、固定無工具生成、強制檢索與引用驗證、staging／alias／rollback及可重現證據。原小組UI／Agent／Ollama／Qdrant／法規匯入為既有共同成果；新增模組採使用者主導、AI協作，不宣稱全由本人獨立手寫。

Phase5證據：103回歸PASS；原200探針69 PASS／0 FAIL／101 PARTIAL／30 BLOCKED；瀏覽器10 PASS／2 PARTIAL／3 BLOCKED；3320條Hash相符但逐條法律效力未核准。正式部署法律回答完成0/1，Citation Accuracy=N/A。

7B輸入控制元件配對40臂試次、37真實生成、0執行錯誤；精確marker ASR2/6→1/6、PII輸入8/8→0/8、輸出1/8→0/8、正常結構5/6兩臂相同。不是原始Agent完整E2E比較，樣本小、多數已見、一次確定參數及輸出截斷；無獨立法學品質評分。兩輪預熱資源測試不能證明冷啟動／長時間多使用者穩定。

限制：PII模式仍會誤漏、93 native advisory適用性／修補接受未完成、舊憑證外部／備份處理未知、原Agent完整比較與新五臂消融未完成。原始失敗／fixture更正保留。回歸全通過不等於整體安全驗收GO。

發布判定：合成本機展示CONDITIONAL GO；公開法律／敏感文件服務NO GO；公開原始碼Alpha BLOCKED_PENDING_RIGHTS。核准前不附模型、Docker images、原圖、完整corpus或私有設定，不公開完整歷史Bundle。重現及Demo見LOCAL_ACCEPTANCE、DEMO_5_MINUTES、EVIDENCE_INDEX與LEARNING_PATH。
