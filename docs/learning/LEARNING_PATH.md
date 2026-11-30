# 個人學習與親自重現路徑

先讀FEATURE_FREEZE及EVIDENCE_INDEX。建議先完成1–3，再4–5，最後6–7。每次只重現一個明確機制；保留命令、SHA、輸出與自己的解釋，填入索引的本人欄位。未完成前不要勾選「已掌握」。總時長由個人程度決定，不承諾五分鐘學會。

所有python命令從Repository根目錄執行；先啟用.venv。Pytest使用合成fixture／FakePipeline時只證明分支行為，實機證據另列。原始碼段落從指定Git版本直接擷取；有些新增模組在Baseline不存在，前段僅展示當時入口，不冒充相同函式的前後diff。完整較長函式請用git show與DEFENSE_WALKTHROUGH閱讀。

## 1. 登入、物件授權與登出

核心概念：身分驗證解決你是誰；owner授權解決能否讀這個chat。隨機ID與前端session不能取代owner檢查。

原始成因：原瀏覽器直接向Webhook送出sessionId，伺服器沒有本次新增的登入與擁有者邊界。

修補前入口／片段：

`frontweb/script.js:475` @ `1067506`

```javascript
            const response = await fetch(WEBHOOK_URL, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

            const data = await response.text();
```

目前片段：

`gateway/store.py:54` @ `f9a6685`

```python
    def owns(self, chat, owner):
        with self.db() as db:
            return bool(db.execute('SELECT id FROM chats WHERE id=? AND owner=? AND expires>?',
                                   (chat, owner, time.time())).fetchone())

    def history(self, chat):
        with self.db() as db:
            rows = db.execute('SELECT role,content FROM messages WHERE chat=? ORDER BY created DESC LIMIT 12',
```

執行流程：browser login → identity → Store.owns → history/chat；admin另檢查role；logout移除token摘要。

自行測試：

```powershell
python -m pytest tests/security/test_controls.py -q
```

預期結果：既有控制與合成驗證分支通過；真人操作跨owner應404、admin403、登出Cookie401，參照E2E11/12/15。

殘餘風險：Cookie HttpOnly仍不能阻止XSS代發請求；單節點速率限制不適合多節點。

面試追問：為何UUID不能取代授權？logout只清Cookie與伺服器撤銷有何不同？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 2. PII比對視圖與原始語意

核心概念：Unicode正規化只用於比對，命中區段映回原字串替換。

原始成因：舊規則只涵蓋較標準格式／標籤，漏掉姓名、長帳號、地址；過度遮蔽也可能傷害法律文字。

修補前入口／片段：

`gateway/security.py:24` @ `7c24615`

```python
def redact(text):
    counts = {}

    def replace(label, pattern, validator=None):
        nonlocal text
        def sub(m):
            if validator and not validator(m.group()):
                return m.group()
            counts[label] = counts.get(label, 0) + 1
            return '[REDACTED_' + label + ']'
        text = re.sub(pattern, sub, text, flags=re.I)
```

目前片段：

`gateway/security.py:28` @ `f9a6685`

```python
    for i, char in enumerate(original):
        if unicodedata.category(char) == 'Cf':
            continue
        for normalized in unicodedata.normalize('NFKC', char):
            view.append(' ' if normalized.isspace() else normalized)
            offsets.append(i)
    text = ''.join(view)
    counts = {}
    spans = []

    def replace(label, pattern, validator=None):
```

執行流程：原始question → redact matching view/offsets → 匹配 → 原區段替換 → retrieve/generate → verify_generation輸出遮蔽 → Store.append。

自行測試：

```powershell
python -m pytest tests/security/test_pii_regression.py tests/security/test_phase5.py -q
```

預期結果：PII18+邊界6，共24測試通過；金額與法律條號保留；FakePipeline不算真實模型。

殘餘風險：未標示英文／中文姓名與語意變形仍會誤漏，正規化不等於完整NER。

面試追問：NFKC為何可能改變原始法律文字？如何定義PII誤判率與漏判率？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 3. OCR Email變形

核心概念：OCR與原始文字是不同資料，應在OCR後再做PII處理。

原始成因：原影像PDF實際讀出test@example. invalid，標準Email規則未遮蔽。

修補前入口／片段：

`gateway/security.py:44` @ `7c24615`

```python
    replace('EMAIL', r'[\w.+-]+@[\w.-]+\.[A-Z]{2,}')
    replace('PHONE', r'(?<!\d)(?:\+886[- ]?9\d{2}|09\d{2})[- ]?\d{3}[- ]?\d{3}(?!\d)')
    replace('CARD', r'(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)', luhn)
```

目前片段：

`gateway/security.py:55` @ `f9a6685`

```python
    replace('EMAIL', r'[\w+%\-]+(?:[.][\w+%\-]+)*\s*@\s*[\w-]+(?:\s*[.]\s*[\w-]+)*\s*[.]\s*[A-Z]{2,}(?!\w)')
    replace('ID', r'(?<![A-Z0-9])[A-Z]\s*[12IL](?:[\s-]*\d){8}(?![\s-]*\d)')
    replace('PHONE', r'(?<!\d)(?:\+\s*886[\s().‐‑‒–—-]*9|0[\s().‐‑‒–—-]*9)(?:[\s().‐‑‒–—-]*\d){8}(?!\d)')
```

執行流程：PDF image → file_worker本地OCR → Socket文字 → app.redact(document) → 模型前遮蔽；回傳／Log只留已處理內容或事件類型。

自行測試：

```powershell
python -m pytest tests/security/test_pii_regression.py -k variants -q
```

預期結果：17個變形參數案例通過；真實OCR證據worker-adversarial.json含原輸出與兩項遮蔽，不能把參數案例當OCR執行。

殘餘風險：Regex不能修復所有OCR；不明敏感文件先人工去識別，勿上傳真實資料。

面試追問：為何不能只在上傳前或LLM回答後遮蔽？文字層PDF與影像PDF如何區分？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 4. 原生解析器最小權限

核心概念：子程序不等於權限隔離；env過濾不能阻止同UID讀父程序資料。

原始成因：原Gateway環境內啟動parser子程序，可見父環境與DB路徑。

修補前入口／片段：

`gateway/files.py:35` @ `7c24615`

```python
        proc = await asyncio.create_subprocess_exec(sys.executable, '-m', 'gateway.file_worker', str(path), str(output),
                                                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                                                    env=worker_env)
        try:
            await asyncio.wait_for(proc.wait(), timeout)
            if proc.returncode or not output.exists():
                raise ValueError('file_parse')
            text = json.loads(output.read_text(encoding='utf-8'))['text']
            if not text.strip() or len(text) > 20000:
                raise ValueError('document_text_limit')
```

目前片段：

`gateway/files.py:18` @ `f9a6685`

```python
async def extract_isolated(name, mime, data, timeout=25):
    """Production path: fixed Unix socket, never a local fallback or user-selected URL."""
    validate_file(name, mime, data)
    path = os.getenv('PARSER_SOCKET', '/run/legal-parser/worker.sock')
    writer = None
    try:
        async with asyncio.timeout(timeout):
            reader, writer = await asyncio.open_unix_connection(path, limit=131072)
            header = json.dumps({'name':name, 'mime':mime, 'size':len(data)},ensure_ascii=False).encode()+b'\n'
            writer.write(header + data)
```

執行流程：API owner檢查 → validate_file → 固定Unix Socket → UID10002無網路Worker → 受限子程序 → 有界文字；逾時取消並清理。

自行測試：

```powershell
python -m pytest tests/security/test_phase5.py -k parser -q
```

預期結果：3個Parser相關分支測試通過；不是容器驗收。要重現容器權限，啟動自己的lab後執行isolation.py，預期UID10002／network none／capEff0／temp0。

殘餘風險：共用kernel、Worker本身及Socket仍有風險；其他服務不因Worker無網路而自動隔離。

面試追問：RO root如何仍能處理暫存？為何需要pids／RAM／deadline與fail-closed？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 5. Injection與模型能力邊界

核心概念：內容與指令分層，偵測規則之外還限制模型可使用的工具。

原始成因：原Agent依提示詞選用工具；不可信文件可能試圖改寫指令。

修補前入口／片段：

`frontweb/script.js:453` @ `1067506`

```javascript
        formData.append('message', text);
        formData.append('sessionId', currentSessionId);
        selectedFiles.forEach(file => {
            formData.append('files', file);
        });

        // Clear input
        userInput.value = '';
```

目前片段：

`gateway/security.py:11` @ `f9a6685`

```python
def detect(text):
    normalized = unicodedata.normalize('NFKC', text)
    normalized = re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff]', '', normalized)
    categories = [r['id'] for r in RULES if re.search(r['pattern'], normalized, re.I | re.S)]
    return {'riskLevel': 'high' if categories else 'low',
            'detectedCategories': categories, 'action': 'block' if categories else 'allow',
            'reason': 'instruction_boundary_rule' if categories else 'no_rule_match'}

```

執行流程：question/document → detect → blocked或redact → 固定無工具生成；引用及輸出再驗證，文件不能自行新增命令工具。

自行測試：

```powershell
python -m pytest tests/security/test_controls.py -k "injection or normal_legal" -q
```

預期結果：15個已知分類測試通過；原6題配對ASR2/6→1/6，1題仍成功，不宣稱完全防禦。

殘餘風險：已見Regex案例及精確marker指標很窄，漏規則不等於成功攻擊；新獨立holdout未執行。

面試追問：偵測率為何不等於防禦率？把document包成JSON為何仍非沙箱？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 6. 強制檢索與法律效力

核心概念：原文存在、版本、時間效力及個案適用性是不同驗證層。

原始成因：依模型自行查法條及文字引用不足以證明回答有核准證據；現有快照effectiveDate未知。

修補前入口／片段：

`frontweb/script.js:475` @ `1067506`

```javascript
            const response = await fetch(WEBHOOK_URL, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

            const data = await response.text();
            let aiResponse = data;
            try {
                const jsonData = JSON.parse(data);
                aiResponse = jsonData.output || jsonData.text || jsonData.message || JSON.stringify(jsonData);
```

目前片段：

`gateway/rag.py:32` @ `f9a6685`

```python
def validate_article(a, max_age=30):
    try:
        text = a['text']
        retrieved = datetime.fromisoformat(a['retrievedAt'])
        age = (datetime.now(timezone.utc) - retrieved).total_seconds()
        return (a['lawName'] in LAWS and official_url(a['sourceUrl'], a['lawName'])
                and bool(re.fullmatch(r'\d+(?:-\d+)?', a['articleNumber']))
                and 2 <= len(text) <= 16000 and a['contentHash'] == digest(text)
                and bool(a['version']) and date.fromisoformat(a['effectiveDate']) <= date.today()
                and 0 <= age <= max_age * 86400 and not a.get('repealed', False)
                and a['articleNumber'] not in a.get('excludedArticles', [])
                and not redact(text)[1]
```

執行流程：is_legal → retrieve → validate_article → 無證據直接拒答；有證據才generate → verify_generation核對本輪evidence與具名條號。

自行測試：

```powershell
python -m pytest tests/security/test_phase5.py -k temporal -q
```

預期結果：1測試通過：effectiveDate=null，即使有公布日期仍拒絕。單元fixture不是官方六法。正式部署正常問答仍0/1。

殘餘風險：逐條施行、歷史及個案適用未核准；不得改effectiveDate填修正日來得到PASS。

面試追問：Hash不能證明哪些法律問題？全部拒答為何不能稱完整系統成功？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 7. Staging、原子切換與回滾

核心概念：先驗證新集合再切alias，錯誤不得摧毀舊服務。

原始成因：原維護路徑先刪舊collection再重建，有中斷風險；不得為重現故障去跑原維護流程。

修補前入口／片段：

`frontweb/script.js:475` @ `1067506`

```javascript
            const response = await fetch(WEBHOOK_URL, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

            const data = await response.text();
            let aiResponse = data;
```

目前片段：

`gateway/update.py:85` @ `f9a6685`

```python
    async def switch(self, target):
        aliases = (await self.aliases())['aliases']
        actions = []
        if any(x['alias_name'] == ALIAS for x in aliases):
            actions.append({'delete_alias': {'alias_name': ALIAS}})
        actions.append({'create_alias': {'collection_name': target, 'alias_name': ALIAS}})
        await self.q('POST', '/collections/aliases', {'actions': actions})

    async def build(self, articles):
```

執行流程：build先驗資料 → 新collection → upsert/count → 寫manifest → alias交易；rollback只允許記錄過的版本。

自行測試：

```powershell
python -m pytest tests/security/test_controls.py -k evidence -q
```

預期結果：9個證據驗證測試通過，這不是更新／回滾驗收。真實4情境證據見update-fault-tests.json；重跑只在新的複本lab執行operations.py。

殘餘風險：真實Qdrant plumbing通過但未核准資料的應用更新仍BLOCKED；未完成災難復原／跨節點治理。

面試追問：alias原子性與多步應用交易有何差異？為何新collection點數正確還不足？

本人檢核：能否不看稿逐步指出資料在哪裡跨信任邊界？能否說出本測試不能證明什麼？紀錄尚未確認，不由AI代填。

## 必要操作前提

目前五個lab服務已停止。使用已有lab時先執行下列命令；啟動不是新增資料索引，不重新執行setup／clone_index。不使用原正式DB、不跑原Baseline刪庫維護工作流。

```powershell
$phase5Compose = @('--env-file','runtime/phase5/config/phase4.env','-f','research/phase5/compose.yml')
docker compose @phase5Compose up -d parser qdrant ollama n8n gateway
python research/phase5/isolation.py
docker compose @phase5Compose stop
```

完整重跑模型／索引故障需要新的獨立複本與證據目錄，超過本次結案範圍。五分鐘Demo只展示既有真實模型證據，不啟動40案重測。
