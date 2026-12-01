Suggested title: `feat: harden legal RAG and prepare evidence-based alpha acceptance`

Draft only. Do not create or publish this PR without the user's release confirmation.

## Summary

```diff
 Browser -> n8n Agent -> optional tools / cloud OCR
+Browser -> authenticated Gateway -> local bounded OCR / PII controls
+        -> mandatory retrieval -> fixed n8n generation -> citation verification
+Trusted operator -> reviewed staging -> atomic collection switch / rollback
+Phase 4 -> frozen data / real models / raw evidence / explicit release gates
```

將既有法律RAG加入伺服器授權、owner session、資料最小化、無工具生成與引用查核。本輪驗收另修正合法JPEG被拒的相容性缺陷，保留凍結版本、失敗案例及勘誤。新增200例固定研究資料、官方六法快照與索引查核、實際7B／GPU及可重現元件研究。

維持 **CONDITIONAL GO，僅限合成資料的本機受限展示**。3,320條官方快照不等於已核准現行法：逐條施行日期、正向法律問答／引用／官方來源顯示、法律專家品質及完整Baseline Agent比較仍未完成。verifier組全拒答的零攻擊輸出不能支持安全與功能兼顧的結論。

## Evidence

- **Before:** Baseline `1067506` 原始碼無Webhook authentication，前端sessionId作memory key，模型自行選檢索；這是靜態邊界證據，不是他人部署的利用證明。
  **After:** Gateway授權與跨帳號／管理API控制有實際API及隔離服務瀏覽器記錄；完整清單、截圖與分母見 `docs/research/results/phase4/`、`docs/RELEASE_ACCEPTANCE.md`。
- **Before:** 凍結安全版 `ee079c5` 的合法JPEG觸發 `AttributeError: JpegImageFile.n_frames`；原FAIL保留。
  **After:** 候選 `586a2e1` 使用單frame預設值；79項完整回歸通過，15次真實native文件／OCR已知案例回歸通過。這不是未見holdout成績。
- **Before:** 前階段只有合成庫／較小模型smoke，沒有正式六法研究索引或7B GPU證據。
  **After:** 官方六法3,320條全量寫入／Hash回讀一致，50題明確條號Recall@5=48/50；真實qwen2.5:7b與qwen3-embedding:0.6b的digest／VRAM／延遲已記錄。完整模型試次與錯誤以metrics.json為準，不以規劃數量宣稱PASS。
- **Limits retained:** 200探針65 PASS／5 FAIL／100 PARTIAL／30 BLOCKED；5 FAIL含3個PII漏遮蔽、JPEG缺陷與錯誤development fixture。新holdout Detection=18/40，不是防禦成功率。原生依賴適用性與備份／舊秘密檔風險尚未全解除。完整原Agent啟用受未鎖定community node阻擋，adapter結果不代替正式系統前後比較。

## Merge Danger

**Door:** two-way

程式與文件可回退；本PR不執行資料庫遷移、既有collection刪除、舊憑證檔刪除或正式部署。研究Compose使用專屬volumes與唯讀模型權重，停用控制只在研究runner存在。合併本身不代表通過正式發布Gate。

**Blast Radius:** application

Gateway改變登入、session、文件與生成流程；使用前需建立新帳號與service keys、核准現行法metadata並匯入固定n8n流程。真實敏感資料／公開法律服務仍不應發布。暫存憑證人工處理、原生風險及未測項目見安全文件；不提供過度安全保證。
