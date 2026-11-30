# Phase 4 最終交付（2026-11-30）

**CONDITIONAL GO，僅限合成資料的本機研究展示；未批准正式公開服務。** 這次取得更多真實證據，也確認數項失敗與無法支持的研究結論，沒有用單元測試數量換取GO。

1. **版本**：Baseline `1067506b9b3cd91db2744bc8c0c85d866f74e311`；凍結安全實驗組 `ee079c59f23d8d910a9bd9a41225515ae9d24d70`；JPEG候選修正 `586a2e151a008c004f8c7b1e1fe6d7c2de30ac8d`；資料集commit `2346d63f481769d15e59a00bd7e52d1f2d6a911b`。最終證據／文件commit以交付bundle之HEAD為準；原worktrees未修改。
2. **實測數量**：候選回歸79通過、0失敗；固定200控制探針65 PASS／5 FAIL／100 PARTIAL／30 BLOCKED；15次修正後native已知案例全通過；240元件試次中134次模型呼叫、執行錯誤0；瀏覽器{'PASS': 9, 'PARTIAL': 3, 'BLOCKED': 3}。不同證據層不相加。5 FAIL包括3漏PII、1JPEG缺陷、1錯誤fixture。額外原Agent兩次探針失敗與一次空body診斷不計正式比較，原紀錄皆保留。
3. **六法**：正式HTTPS快照共3320條，結構、索引、回讀Hash通過；逐條施行日期未核准，整體PARTIAL。民法頁面待生效條文166-1／1223已明列。來源、修正日、數量、hash與所有檢索結果見corpus-audit/index-audit/retrieval-results。
4. **模型／GPU**：真實7B與0.6b固定digest；RTX3050 Laptop上觀察GPU offload，沒有Mock或1.5b替代；短提示冷118.680秒／暖1.204秒。後續RAM不足失敗，重啟預熱後n8n生成61.452秒可用，但引用仍insufficient_evidence。正向正式法律問答仍缺核准metadata；GPU運作PASS不等於整體模型／持續可用性PASS。
5. **前後量化**：有相同7B／資料context的元件表格，見EXPERIMENT_RESULTS；完整原Agent對安全版的正式量化比較BLOCKED。Holdout分類TP18/FN22/FP0/TN40；PII前處理3/30例仍漏；Recall@5=48/50。不能據此宣稱完整系統ASR降低X%。
6. **消融**：5組×24例×2次＝240筆；verifier/full arms因未核准效力metadata拒答，安全與品質兼顧的因果結論不足。Citation Accuracy及專家法律品質保留null。
7. **憑證**：舊3檔仍存在；未觀察Git／已檢查ZIP／已知Bundle／報告／容器使用；ACL與備份風險仍在。未輸出原文、未重試政策阻擋刪除。操作見TEMP_CREDENTIAL_HANDLING.md；任何外部副本先撤銷或輪替。
8. **殘餘風險**：未標籤PII、OCR變形Email殘留、語意注入、現行法效力、原生解析器與bundled native、模型RAM／預熱、單節點治理。同UID子程序可讀父程序環境／DB已實測，未輸出秘密或執行PDF RCE；正式不可信文件服務須更強隔離。五映像共93個不同advisory逐項核對，不代表全部可利用；原始掃描與CNA核對皆保存。JPEG候選已修，未把fixture錯誤稱漏洞。
9. **BLOCKED／NOT RUN**：正式現行法核准、正向引用／來源鏈、完整Baseline runtime比較；獨立法律／資安盲評、長期負載、代表性複雜繁中OCR、GitHub CI／推送／合併／Release。逐項狀態見RELEASE_ACCEPTANCE.md，不以「待處理」隱藏。
10. **端對端證據**：真實Chrome、隔離Gateway/n8n/Ollama/Qdrant與原生OCR；browser-e2e.json和screenshots保留登入、拒答、文件遮蔽、文件注入及事件畫面。正常答案被拒的步驟只列PARTIAL/BLOCKED。資料庫故障／切換另有update-fault-tests。
11. **新增研究成果**：200例可版本控制資料、凍結hash／勘誤、六法3320條來源快照與結構驗證、真實GPU／模型紀錄、兩次重複的元件消融、PII與detector漏判、JPEG可重現缺陷與候選修復、逐CVE條件台帳及可稽核Gate。均為使用者主導、AI協作，未聲稱外部驗證或全部由個人手寫。
12. **建議版本**：`v0.2.0-alpha`；查核無既有local/origin tags。只完成本機發布準備，未建tag或Release。
13. **判定理由**：受限展示可重現控制與限制，故維持CONDITIONAL GO；正式現行法、安全及研究證據仍不足，不能GO。
14. **本人需執行**：依research/phase4/README.md在新隔離環境重現；依憑證文件撤銷副本並手動處理舊檔；逐條核准施行／版本metadata，安排法律專家與獨立未來holdout；之後再跑正向問答／引用／官方來源與完整Baseline比較。這些前置不能只靠重跑pytest解決。

RQ1完整系統注入改善、RQ2遮蔽兼顧法律品質、RQ3引用改善兼顧問答，現有證據均不足支持完整結論。所有數據來自原始JSON/XML，可核對hash manifest；沒有捏造未執行的數字。

---

以下保留前階段交付紀錄；其「尚未實測7B」等敘述是當時歷史狀態，以本節及目前Gate為準。


<!-- PHASE4 GENERATED END -->

# Secure Legal RAG 交付報告

## 交付判定

已完成可執行的安全工程版本與合成驗證，**尚未滿足正式六法與研究評測的全部 Definition of Done**。未聲稱正式法律服務可上線，也未捏造未完成的模型／法律評測。

## 1. 架構差異

原前端直連 n8n Agent，改為同源 Gateway 統一授權、遮蔽、強制檢索與引用驗證；n8n仍編排固定Ollama呼叫，Qdrant仍儲存法規。Mistral／Google Drive路徑移出預設部署，改本地OCR與可信來源維護CLI。Simple Memory改為有owner／TTL／刪除的SQLite，不新增不必要的PostgreSQL服務。

## 2. 修改及新增檔案

完整清單見同目錄 `CHANGE_MANIFEST.txt`。主要分組：

- gateway/：app、auth、security/rules、files/file_worker、rag、update、store、warmup。
- frontweb/：保留頁面風格，接Gateway登入／session、安全狀態、引用與admin事件表，純文字呈現。
- n8n/：兩份可匯入JSON與操作說明；原流程完整保留在基線Git歷史。
- Compose/Dockerfile/.env.example/requirements：網路、權限、資源、固定依賴與可取得OS修補。
- tests/、scripts/、.github/：安全／整合／browser、固定split分類評測、真實服務smoke及未推送的CI設定。
- docs/：修改前稽核、威脅模型、架構／隱私、研究方法／結果／限制、4份學習筆記。

## 3. 發現與修補

無驗證入口、session owner缺失、可省略檢索、先外傳文件、弱上傳驗證及先刪庫更新均有程式修補與對應測試；注入、PII及native解析只能降低風險。原版已存在的文字／檔名escaping不是本次新漏洞。[完整狀態](security/VULNERABILITY_REPORT.md)。

## 4. 實際完成

個別登入與權限、限流／大小／deadline／同源、短期隔離記憶、local OCR、多重上傳檢查、可配置注入偵測、前後PII遮蔽、強制檢索、證據ID／法條引用獨立驗證、來源／版本／hash、新庫切換／回滾、可存取控制的真實事件統計與使用者提醒、可執行測試與學習筆記。

## 5. 尚未完成及原因

未建立經人審生效日期的完整官方六法；網站新版結構已修正，但部分條文尚未生效，不能以修正日代替施行日。未完成完整原版／新版同條件評測與外部法律評分；未實測7B完整問答／GPU穩定性；原生依賴仍有未修補advisory；自動版本審查排程、強隔離parser、正式多節點身份／容量治理仍待補。詳見 [限制](research/LIMITATIONS.md)。

## 6. 測試指令與結果

README、METHODOLOGY列出可重現指令。最終次數與實際服務結果見 `research/results/verification.json`；依賴與容器摘要見同目錄。未推送，所以GitHub Actions仍未執行，不能宣稱雲端CI通過。

## 7. 前後比較

README架構表是可由程式比對的控制前後差異；基線沒有Gateway／owner／引用驗證／staging。保留集TP10/TN7/FP1/FN2只評估新規則，不是完整前後ASR實驗。完整比較保留未測，避免不同模型／資料／OCR條件導致不公平數字。

## 8. 仍存在的風險

規則語意繞過與正常問題誤擋、未標籤PII、模型法律推理錯誤、有效日期資料品質、原生parser漏洞、主機／n8n管理員信任根、單程序限流、SQLite磁碟殘留，以及掃描未有修補版的OS/advisory。引用「已比對」不等於案件「已確定適用」。

## 9. 啟動與Demo

依README建立venv、安裝lock、bootstrap（自己設定新密碼）、build Gateway與Qdrant、暫時啟用管理override下載模型、匯入credential/workflows、publish後回到預設Compose並預熱。開localhost:8088。先用問候／合成PII／壞檔／注入展示，再於一次性合成庫執行smoke；正式法律問答必須先人工核對官方版本並匯入，不可把合成庫當作正式法規。

## 10. 個人研究成果摘要

把課程RAG專題轉成可審查的安全工程案例：從信任邊界與既有反證開始，把授權、資料最小化、生成權限、引用證據及更新完整性實作成程式控制，再以合成攻擊、失敗案例與文件說明限制。這是使用者主導、AI協作的延伸成果；原小組功能保留歸屬，不宣稱獨立第三方驗證或CVE。

## 11. Branch與Commits

分支 `feature/secure-legal-rag`，基線 `1067506`；`f7322ee`保存修改前稽核，`79bed82`為主要程式／測試實作，`2876fa0`改善證據代碼引用與增加拒絕測試，`fc9c183`讓尚未建立法規庫的新部署回覆證據不足。文件commit見交付Git bundle的 `git log`。沒有推送或修改上游組員Repository。

## 12. 需要你參與的事項

建立自己的帳號／密碼；核對官方六法版本、生效日期及待生效條文排除清單；在自己的資源下驗證7B／GPU；找法律與資安審查者設計真正獨立保留集與同條件比較；處理剩餘native依賴與正式部署治理。透過學習筆記重跑測試、回答主動回想題，確認能自行解釋修改，而非只展示畫面。
