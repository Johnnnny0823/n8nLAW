# 來源、貢獻與再散布權限

**公開Alpha原始碼／完整ZIP／Bundle目前BLOCKED。** 本機未找到LICENSE／NOTICE，原小組GitHub API的license欄位為null，未找到本專案範圍內的書面授權或全體權利人同意紀錄。這不足以確認再散布權；不是已證實侵權，也不推定私下沒有協議。禁止代理替原作者選授權、補填同意或自行宣告全部MIT。原始碼已公開可見不等於取得廣泛再散布與改作權，GitHub說明亦區分公開瀏覽／fork與授權：[官方授權說明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)。

|來源／項目|已查證範圍|發布前動作|目前狀態|
|---|---|---|---|
|原小組law-agent-by-n8n|[原Repository](https://github.com/fajfl/law-agent-by-n8n) metadata，license=null；Baseline檔案清單|確認權利人、課程／學校條款；取得可公開程式、修改、再散布及署名方式的書面紀錄|BLOCKED|
|原UI、n8n工作流、main.png、rag.png、原聊天截圖|Baseline已有；未找到個別素材授權／作者清單|逐項確認作者及第三方元素；未確認先排除公開附件，不藉刪除目前歷史來迴避|BLOCKED|
|新增Gateway／測試／研究文件|使用者主導、AI協作；可用Git diff確認新增範圍|確認共同權利及新增內容授權策略；不能覆蓋原小組權利|待人工確認|
|PyMuPDF 1.28.0|本機dist metadata為AGPL3或Artifex商業雙授權|依確切使用／散布方式審查相容性、source／notice義務或有效商業授權；目前沒有合規核准證明|PARTIAL／公開套件阻擋|
|Pillow13.0.0、FastAPI0.138.0、httpx0.28.1、uvicorn0.49.0、Playwright1.58.0|本機metadata分別MIT-CMU、MIT、BSD-3-Clause、BSD-3-Clause、Apache-2.0|保留對應版本LICENSE／NOTICE；這不是完整transitive授權稽核|PARTIAL|
|n8n2.49.8、Ollama0.13.5、Qdrant1.20.2、Tesseract、traineddata、字型、映像OS|已固定映像與套件，沒有在發布包附Docker images／模型／traineddata／字型檔|以映像確切source revision核對所有license、bundled元件及再散布條件；不要以latest條款代替pinned版本|PARTIAL|
|qwen2.5:7b、qwen3-embedding:0.6b|記錄digest，未把權重附在source release|分別查該模型版本model card／license；不把Ollama引擎授權當模型授權|PARTIAL|
|官方法條與向量／快取|已有官方來源、Hash；資料法律效力與資料使用授權是兩個問題|核對官方資料再利用條款及第三方HTML／附件；Alpha先不附完整corpus／向量／HTML封裝|PARTIAL|

上游參考：[PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html)、[n8n LICENSE](https://github.com/n8n-io/n8n/blob/master/LICENSE.md)、[Ollama LICENSE](https://github.com/ollama/ollama/blob/main/LICENSE)、[Qdrant LICENSE](https://github.com/qdrant/qdrant/blob/master/LICENSE)。這些連結是查核入口；master/main及目前網站不證明被固定版本已完成條款查核。舊n8n文件URL本次回傳Page Not Found，未據此判定授權。完整主張不依賴該失效頁。

## 署名與AI協作

原小組成果：原UI、n8n Agent／Webhook／Memory、Ollama與Qdrant整合、原雲端OCR、法規爬取／切條與向量寫入、原圖文素材。Baseline已存在的loopback綁定與檔名安全顯示不算新增個人成果。

資安延伸成果：新增Gateway身分與owner授權、PII遮蔽、固定無工具流程、強制檢索與引用驗證、staging／rollback、測試與證據治理；Phase5進一步修補PII／OCR變形、獨立Worker隔離與模型限流。JPEG修補在Phase4已完成，不重複宣稱Phase5新成果。

AI協助範圍包括程式／測試／案例／文件撰寫、終端測試執行及結果整理。使用者提出研究目標與限制；沒有證據可宣稱每個模組由使用者獨立手寫、已親自重現或已理解。研究證據索引的人工欄位一律未確認，待本人填寫操作日期、環境、結果、解釋與證據路徑。未進行第三方紅隊或獨立法律專家評分。

## 使用者需要取得的紀錄

- 各程式／圖片權利人與來源清單，包含是否含第三方素材及課程協議。
- 書面同意的內容範圍、允許的公開／改作／再散布／授權方式、署名、日期與核准人；不能只記「小組應該同意」。
- 相依套件及模型確切版本的license／notice、相容性與散布型態審查。
- 證明可能含真人的原始截圖／文件已獲同意或從公開候選排除。私人授權書不直接上傳Git，公開僅列經同意的摘要。
