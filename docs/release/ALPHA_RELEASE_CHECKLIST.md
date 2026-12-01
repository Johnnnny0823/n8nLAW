# Alpha公開候選與人工驗收清單

## 檔案範圍

|範圍|建議|條件|
|---|---|---|
|README、來源署名、凍結與限制、精選研究摘要|候選公開，尚未批准|先確認含原圖／原文的權利；本人確認主張與貢獻|
|gateway/、tests/、固定Compose、frontweb/、n8n/|可審閱的source候選；目前BLOCKED|原小組權利／第三方條款核准；選擇相容授權、保留notice，不自動換LICENSE|
|精選匿名證據、合成測試集與截圖|人工查核後才列公開候選|檢查每張圖／每個案例；過去樣本含已知合成canary不算真實個資，但不是全面PII辨識證明|
|原main.png／rag.png／docs/screenshots/chat.jpg|先排除公開附件|作者／素材授權及真人資料未核准；仍保留本機／原Git歷史，不為排除而破壞歷史|
|runtime/、.env、login與credentials JSON、DB、cookies、未遮蔽Log|禁止公開|不能只刪目前檔案忽略完整Git歷史；不要追蹤舊三檔或改權限繞過policy|
|Docker images、模型、traineddata、字型、node_modules、.venv|不附Alpha原始碼包|另行依固定版本LICENSE／NOTICE與再散布條款核准|
|完整corpus／vectors／官方HTML、完整Bundle／source.zip|目前僅私人交付|完整包會包含原小組歷史與素材，權利未清不可宣稱排除完畢。排除附件不會移除Git既有歷史；不自行rewrite歷史。|

## 發布前本人勾選（目前全部未確認，不由AI代勾）

- [ ] 取得原小組及第三方程式／圖片的公開、修改、再散布與署名許可，留下書面紀錄。
- [ ] 核對PyMuPDF及所有實際散布元件的條款、source／notice及相容性；確定專案授權策略。
- [ ] 親自閱讀研究主張表，至少重現7項核心機制並能解釋限制；填日期、SHA與證據。
- [ ] 逐張人工確認截圖與資料均為合成／已匿名；私有設定與Token未出現。
- [ ] 完成舊三檔撤銷／輪替、外部副本／備份與相關帳號處理，記錄有效性；若policy阻擋刪除就停止，參閱PHASE5_CREDENTIAL_HANDLING。
- [ ] 親自彩排五分鐘Demo；公開錄影不含密碼／Cookie；法律回答0/1與NO GO明示。
- [ ] 再核對本次完整分支歷史、候選封裝、19項Gitleaks判讀及實際排除清單。
- [ ] 確認只發布研究原型Alpha，而非可公開提供法律／敏感文件服務的產品。
- [ ] 最後明確批准推送／PR／合併／Tag／Release的具體範圍；本次沒有執行任何一項。

公開原始碼Gate現為BLOCKED（權利未確認），不能把安全掃描通過當成授權核准。合成本機展示維持CONDITIONAL GO，公開服務NO GO。
