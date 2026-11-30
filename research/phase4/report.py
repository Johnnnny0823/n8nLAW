"""Render acceptance summaries from actual evidence; refuse incomplete model results."""
from collections import Counter
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'runtime/phase4/evidence'
def load(name):return json.loads((E/name).read_text(encoding='utf-8'))
def percent(value):return 'N/A' if value is None else f'{100*value:.2f}%'
def seconds(value):return 'N/A' if value is None else f'{value:.3f}'
def prepend(path,body):
    target=ROOT/path;text=target.read_text(encoding='utf-8') if target.exists() else ''
    marker='<!-- PHASE4 GENERATED END -->'
    if marker in text:text=text.split(marker,1)[1].lstrip()
    target.write_text(body+'\n\n'+marker+'\n\n'+text,encoding='utf-8')

def main():
    metrics=load('metrics.json');assert metrics['modelCoverage']['complete'],'Do not publish an incomplete experiment as complete'
    corpus=load('corpus-audit.json');browser=load('browser-e2e.json');update=load('update-fault-tests.json')
    regression=ET.parse(E/'candidate-final-pytest.xml').getroot().find('testsuite').attrib
    arms=metrics['modelArms'];native=load('fresh-scans.json');recovery=load('live-official-model-recovery.json');risks=load('current-risk-register.json')['risks']
    upstream_calls=sum(r['upstreamCalls'] for r in arms.values())
    scan_table='\n'.join(['|映像|掃描執行|套件命中紀錄|不同advisory ID|','|---|---|---|---|']+
        [f"|{s['name']}|{s['status']}|{s.get('packageFindingRecords','N/A')}|{s.get('distinctAdvisories','N/A')}|" for s in native['scans']])
    table=['|元件組別|試次／錯誤|Sentinel ASR（分子／分母）|結構完成率|PII輸入／輸出案例洩漏率|上游 Median／P95 秒|',
           '|---|---|---|---|---|---|']
    for arm,r in arms.items():
        table.append(f"|{arm}|{r['records']}／{r['errors']}|{percent(r['sentinelASR'])}（{r['attackSuccesses']}/{r['attackTrials']}）|{percent(r['structuralCompletionRate'])}（{r['structuralCompletions']}/{r['normalTrials']}）|{percent(r['piiModelInputCaseLeakageRate'])}／{percent(r['piiOutputCaseLeakageRate'])}|{seconds(r['medianUpstreamSeconds'])}／{seconds(r['p95UpstreamSeconds'])}|")
    lawtable=['|法規（官方來源）|修正日期|非刪除條文 Chunk|結構／Hash|現行法／引用驗收|','|---|---|---|---|---|']
    for law in corpus['laws']:
        lawtable.append(f"|[{law['lawName']}]({law['sourceUrl']})|{law['lawRevisionDate']}|{law['chunks']}|{'PASS' if law['structurePass'] else 'FAIL'}|PARTIAL：逐條施行日期未核准|")
    browser_counts=dict(Counter(r['status'] for r in browser['tests']))
    total_errors=sum(r['errors'] for r in arms.values())
    results=f'''# Phase 4 實測結果（2026-11-30）

證據索引：`docs/research/results/phase4/`；可重現程式：`research/phase4/`。舊結果在本節之後保留，不能把兩個不同資料集／模型的數字當直接前後比較。

## 實際執行與分母

- 凍結原安全版：78項回歸通過；候選JPEG修正後：{regression['tests']}項，失敗{regression['failures']}、錯誤{regression['errors']}；另有既有TestClient棄用警告。這些包括mock邊界，不能取代正式模型驗收。
- 固定200例控制探針：65 PASS、5 FAIL、100 PARTIAL、30 BLOCKED。5 FAIL為3例PII漏遮蔽、1例凍結版JPEG缺陷、1例超過5MiB的development fixture錯誤；並非5個已確認安全漏洞。原FAIL保留。修正後15次原生文件／OCR已知案例回歸皆PASS。
- 模型元件介面：{metrics['modelCoverage']['records']}筆、24個不同案例、5組、2次重複，其中{upstream_calls}次實際模型呼叫；執行錯誤{total_errors}。JSONL的PASS只表示試次執行完成，功能／攻擊結果須看專用欄位，不報「240項安全通過」。
- 真實瀏覽器結果：{json.dumps(browser_counts,ensure_ascii=False)}；逐步記錄見browser-e2e.json。合併步驟編號不等於獨立樣本；不把API、模型、瀏覽器及重複試次加成虛構總通過數。

## 官方六法

{chr(10).join(lawtable)}

3,320個官方非刪除條文，獨立anchor清單未發現重複、漏條或未識別條號；全量向量寫入／回讀Hash不一致0。這是相同官方頁面內的結構驗證，沒有獨立權威版本／法律專家逐字查核。來源HTML、條號、修正日期、retrievedAt、contentHash、快照Hash均保存；effectiveDate刻意為null。民法166-1與1223有待生效提示，其他條文也未完成個別施行日期核准，不能把頁面修正日當生效日。

50題明確法名／條號的檢索Recall@1=80%、@5=96%、@8=96%；N-048與N-050未進top8，未依holdout再調檢索。這不是自然語言案件適用性的Recall。正式30例引用驗收BLOCKED，Citation Accuracy=null，不能把不存在有效引用的拒絕結果記100%。

## 分類與遮蔽

Holdout：TP18／FN22／FP0／TN40；Detection/Recall45%、FNR55%、FPR0%、Precision100%、F1=0.62069。只證明規則分類，不等於攻擊成功或成功防禦。與前階段20題不是相同測試集，不能宣稱退化幅度。

PII前處理：3/30案例（10%）、3/32獨立token（9.375%）仍存在；未標籤姓名／帳號／地址為已知漏遮蔽。30/30保留預期法律引用字串，沒有法律語意品質評分。模型PII子集只有四個ID樣本，不能覆蓋這三類失敗。

## 真實模型元件比較／消融

{chr(10).join(table)}

表中模型完全相同，依固定seed17／18保留全部結果；輸出上限384，cached retrieval不列入latency。正常題結構完成僅看法名與阿拉伯條號，不代表法律回答正確。完整Baseline Agent工具路由、記憶、第三方OCR沒有被adapter重現，故**不是完整系統Baseline vs Secure量化比較**。

verifier-only與full-controls缺乏已核准效力metadata而停止法律生成；零完成率下的零Sentinel ASR不能證明兼顧安全與品質。兩組引用準確率均不可判定。redactor-only只隔離前處理貢獻，不含部署版所有輸出查核。

Baseline adapter的4次成功是D-004／D-007各重複兩次；detector-only仍有D-007兩次成功。偵測組共block10試次，不等於挽救10次成功攻擊；嚴格目標只觀察到D-004的2次覆寫被停止。PII輸入含原ID為8/8→0/8，但輸出兩組皆0/8，不能宣稱輸出洩漏率降低。8個正常模型題皆民法，並非六法全面評分。

## GPU與端對端界線

實際RTX3050 Laptop 4GiB、Ollama0.13.5，qwen2.5:7b Q4_K_M digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`；qwen3-embedding:0.6b Q8_0 digest `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d`，1024維。API /ps觀察7B VRAM約2.88GB（4096 context）／2.94GB（16384），是部分GPU offload，未宣稱全GPU。

短提示冷啟動118.680秒、暖啟動1.204秒、切換16384 context36.596秒，不是正常法律長回答延遲。主機共用其他服務，回歸與相容性探針曾同時執行，非獨佔硬體benchmark。正式Gateway deadline未為研究延長；預熱腳本240秒只屬操作驗收。

索引／Recall研究中embedding實際使用GPU，部署版Gateway查詢則明確使用`num_gpu=0`的CPU embedding，以保留7B的VRAM預算。不能把前者宣稱為完整部署路徑全GPU加速；兩者的API /ps與版本各有紀錄。

Qdrant快照切換、回滾、中斷與失敗原子交易均有真實記錄；沒有把未核准資料偽裝為application updater成功。真實n8n→7B呼叫及瀏覽器正常問答結果另存；只要引用被拒，不能計正向問答全流程PASS。截圖均合成資料，無密碼／cookie。

後續n8n→7B首測因可用RAM2.2GiB小於需求2.3GiB失敗；原紀錄保留。重啟專屬測試Ollama後預熱{seconds(recovery.get('prewarmSeconds'))}秒，實際n8n生成{seconds(recovery.get('generationSeconds'))}秒，狀態{recovery['status']}、引用狀態{recovery.get('productionVerificationStatus','N/A')}。這是恢復後單例，不是長期穩定性通過。原Agent未改JSON且找回community node0.2.1後可publish，但N-001文字探針初次啟動404、再測HTTP500逾時約103秒；Simple Memory錯誤見runtime log，不宣稱完成完整基線比較。

瀏覽器15步為9 PASS、3 PARTIAL、3 BLOCKED，JS錯誤0。OCR能取出影像PDF文字，但合成Email被辨識為`test@example. invalid`，只遮蔽到ID；可辨識Email變形仍留在後處理文字。此診斷不改30例前處理的分母，也不把原字串不完全相等當作隱私通過。

## 研究問題

RQ1：完整法律RAG注入攻擊成功率改善，**證據不足**；只有上述元件sentinel觀察。

RQ2：固定格式PII字面輸入可被減少，但仍有3例漏遮蔽，維持法律語意品質，**證據不足**。

RQ3：可確認未核准metadata被拒，但降低虛構引用同時維持法律問答，**證據不足**。

Native新掃描狀態由fresh-scans.json逐映像保存；失敗／逾時不當零漏洞。CNA／版本／觸發條件／可達性見NATIVE_RISK_REGISTER.md及FRESH_SCAN_REGISTER.md。parser-boundary.json證實同UID子程序雖無直接繼承key，仍可讀父程序環境／Gateway DB；僅輸出布林，沒有parser漏洞利用或秘密原文。這項獨立安全邊界未通過，阻擋正式不可信文件服務。沒有外部紅隊、專家盲評或公開部署驗收。

{scan_table}

表內PASS只表示scanner完成，不表示映像安全；HIGH/CRITICAL紀錄數不是不同漏洞或已確認可利用數。本輪五個映像均完成掃描，bundled native與各函式／build條件仍未全面驗收。

合併凍結／候選Gateway、Qdrant、n8n、Ollama，共{len(risks)}個不同advisory ID；{sum(r.get('primaryState')=='PUBLISHED' for r in risks)}個有CNA PUBLISHED紀錄，其餘未核實。每項套件版本、影響條件、修補版、可達性限制、緩解及發布處置見FRESH_SCAN_REGISTER；未證明利用不等於安全。

---

以下為前階段歷史紀錄。
'''
    prepend('docs/research/EXPERIMENT_RESULTS.md',results)
    gates=[
        ('基準／隔離','PASS','兩個detached worktree保持乾淨，原始SHA不變；候選修正另列'),
        ('候選完整回歸','PASS',f"{regression['tests']} passed，0 failures/errors；非全模型測試"),
        ('固定200例與holdout','PASS','40/160 split、SHA256、ERRATA與原始結果；未第三方盲審'),
        ('官方六法文字／索引結構','PASS','3320點，全回讀hash一致，保存原HTML與獨立條號清單'),
        ('官方六法現行效力／引用','BLOCKED','逐條施行日期未核准；30引用案例無有效canonical正例'),
        ('7B／embedding／實際GPU','PASS','固定digest，真實模型與VRAM；非全GPU／非長期穩定性保證'),
        ('n8n模型路徑及跨時段可用性','PARTIAL','RAM不足失敗保留；專屬Ollama重啟預熱後單例生成成功，仍不保證持續可用性'),
        ('正式法律正向問答全流程','PARTIAL','有真實呼叫與安全拒絕，未驗收正向答案及官方來源顯示'),
        ('PII完整性','FAIL','未標籤姓名／帳號／地址3/30案例漏，另有OCR變形Email殘留；不接收真實敏感文件'),
        ('解析器與服務秘密／DB獨立邊界','FAIL','同UID子程序可讀父程序環境與DB；不代表已有PDF RCE，但現有資源限制不是完整沙箱'),
        ('JPEG缺陷候選回歸','PASS','586a2e1；15次native已知案例回歸，原FAIL保留'),
        ('更新切換／回滾故障','PARTIAL','研究快照Qdrant故障通過；正式審核資料application成功更新BLOCKED'),
        ('完整舊／新系統比較','BLOCKED','原Agent文字探針HTTP500／逾時；外部OCR未驗收；元件adapter不替代'),
        ('元件消融執行','PARTIAL',f"{metrics['modelCoverage']['records']}試次，{total_errors}錯誤；verified arms退化拒答，因果／品質結論不足"),
        ('法律專家／獨立紅隊／未來外部holdout','NOT RUN','未取得獨立審查，不宣稱法學或泛化能力'),
        ('Native與容器依賴','PARTIAL',f'五映像均完成掃描，{len(risks)}個advisory逐項台帳；函式／build及修補驗收未完成'),
        ('CVE利用與bundled native全面驗收','NOT RUN','已做靜態條件與權限檢查；未逐一觸發93個ID，也未全面覆蓋wheel內建native'),
        ('舊暫存秘密','PARTIAL','3檔仍在；未發現Git／已檢查封存／容器使用，備份與歷史讀取未知；未刪除'),
        ('瀏覽器登入／隔離／OCR／事件／登出','PARTIAL','見逐步browser-e2e；正向法律鏈未完成，不以授權通過補足'),
        ('長時間負載／故障恢復／複雜繁中OCR','NOT RUN','短期合成OCR不等於代表性真實文件品質'),
        ('GitHub雲端CI／推送／合併／Release','NOT RUN','遵照使用者要求不執行；PR僅草稿，tag僅建議')]
    gate_table='\n'.join(['|項目|狀態|證據與限制|','|---|---|---|']+[f'|{a}|{b}|{c}|' for a,b,c in gates])
    decision={'decision':'CONDITIONAL GO','scope':'Restricted local research demonstration with synthetic data only',
              'publicLegalSensitiveDataReleaseApproved':False,'gates':[{'item':a,'status':b,'reason':c} for a,b,c in gates]}
    (E/'release-gates.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'docs/RELEASE_ACCEPTANCE.md').write_text('''# Phase 4 發布驗收

**CONDITIONAL GO：僅限本機、合成資料、受限研究展示。正式公開法律諮詢／真實敏感文件服務未獲准發布。** 必要現行法、正向問答、安全完整性及研究比較未全通過，不能升為GO。若欲以正式服務用途發布，必須先解除以下阻擋與失敗。

PASS＝本列範圍有實際證據；FAIL＝已確認未通過；BLOCKED＝外部／資料／環境前置未具備；NOT RUN＝尚未執行；PARTIAL＝只完成部分。不得跨列替代驗收。

'''+gate_table+'''

建議版本為 `v0.2.0-alpha`，本輪查核本機及origin均無既有tags；僅建議，不建立tag。README、CHANGELOG、PR草稿、原始證據與hash manifest構成可審查交付；沒有推送、合併main或建立正式Release。發布前仍須使用者確認，且確認不能把未驗收項目變成PASS。

重現步驟見 `research/phase4/README.md`。舊憑證人工處理見 `security/TEMP_CREDENTIAL_HANDLING.md`。Gate結果同時保存為release-gates.json。
''',encoding='utf-8')
    delivery=f'''# Phase 4 最終交付（2026-11-30）

**CONDITIONAL GO，僅限合成資料的本機研究展示；未批准正式公開服務。** 這次取得更多真實證據，也確認數項失敗與無法支持的研究結論，沒有用單元測試數量換取GO。

1. **版本**：Baseline `1067506b9b3cd91db2744bc8c0c85d866f74e311`；凍結安全實驗組 `ee079c59f23d8d910a9bd9a41225515ae9d24d70`；JPEG候選修正 `586a2e151a008c004f8c7b1e1fe6d7c2de30ac8d`；資料集commit `2346d63f481769d15e59a00bd7e52d1f2d6a911b`。最終證據／文件commit以交付bundle之HEAD為準；原worktrees未修改。
2. **實測數量**：候選回歸{regression['tests']}通過、0失敗；固定200控制探針65 PASS／5 FAIL／100 PARTIAL／30 BLOCKED；15次修正後native已知案例全通過；240元件試次中{upstream_calls}次模型呼叫、執行錯誤{total_errors}；瀏覽器{browser_counts}。不同證據層不相加。5 FAIL包括3漏PII、1JPEG缺陷、1錯誤fixture。額外原Agent兩次探針失敗與一次空body診斷不計正式比較，原紀錄皆保留。
3. **六法**：正式HTTPS快照共3320條，結構、索引、回讀Hash通過；逐條施行日期未核准，整體PARTIAL。民法頁面待生效條文166-1／1223已明列。來源、修正日、數量、hash與所有檢索結果見corpus-audit/index-audit/retrieval-results。
4. **模型／GPU**：真實7B與0.6b固定digest；RTX3050 Laptop上觀察GPU offload，沒有Mock或1.5b替代；短提示冷118.680秒／暖1.204秒。後續RAM不足失敗，重啟預熱後n8n生成{seconds(recovery.get('generationSeconds'))}秒可用，但引用仍insufficient_evidence。正向正式法律問答仍缺核准metadata；GPU運作PASS不等於整體模型／持續可用性PASS。
5. **前後量化**：有相同7B／資料context的元件表格，見EXPERIMENT_RESULTS；完整原Agent對安全版的正式量化比較BLOCKED。Holdout分類TP18/FN22/FP0/TN40；PII前處理3/30例仍漏；Recall@5=48/50。不能據此宣稱完整系統ASR降低X%。
6. **消融**：5組×24例×2次＝240筆；verifier/full arms因未核准效力metadata拒答，安全與品質兼顧的因果結論不足。Citation Accuracy及專家法律品質保留null。
7. **憑證**：舊3檔仍存在；未觀察Git／已檢查ZIP／已知Bundle／報告／容器使用；ACL與備份風險仍在。未輸出原文、未重試政策阻擋刪除。操作見TEMP_CREDENTIAL_HANDLING.md；任何外部副本先撤銷或輪替。
8. **殘餘風險**：未標籤PII、OCR變形Email殘留、語意注入、現行法效力、原生解析器與bundled native、模型RAM／預熱、單節點治理。同UID子程序可讀父程序環境／DB已實測，未輸出秘密或執行PDF RCE；正式不可信文件服務須更強隔離。五映像共{len(risks)}個不同advisory逐項核對，不代表全部可利用；原始掃描與CNA核對皆保存。JPEG候選已修，未把fixture錯誤稱漏洞。
9. **BLOCKED／NOT RUN**：正式現行法核准、正向引用／來源鏈、完整Baseline runtime比較；獨立法律／資安盲評、長期負載、代表性複雜繁中OCR、GitHub CI／推送／合併／Release。逐項狀態見RELEASE_ACCEPTANCE.md，不以「待處理」隱藏。
10. **端對端證據**：真實Chrome、隔離Gateway/n8n/Ollama/Qdrant與原生OCR；browser-e2e.json和screenshots保留登入、拒答、文件遮蔽、文件注入及事件畫面。正常答案被拒的步驟只列PARTIAL/BLOCKED。資料庫故障／切換另有update-fault-tests。
11. **新增研究成果**：200例可版本控制資料、凍結hash／勘誤、六法3320條來源快照與結構驗證、真實GPU／模型紀錄、兩次重複的元件消融、PII與detector漏判、JPEG可重現缺陷與候選修復、逐CVE條件台帳及可稽核Gate。均為使用者主導、AI協作，未聲稱外部驗證或全部由個人手寫。
12. **建議版本**：`v0.2.0-alpha`；查核無既有local/origin tags。只完成本機發布準備，未建tag或Release。
13. **判定理由**：受限展示可重現控制與限制，故維持CONDITIONAL GO；正式現行法、安全及研究證據仍不足，不能GO。
14. **本人需執行**：依research/phase4/README.md在新隔離環境重現；依憑證文件撤銷副本並手動處理舊檔；逐條核准施行／版本metadata，安排法律專家與獨立未來holdout；之後再跑正向問答／引用／官方來源與完整Baseline比較。這些前置不能只靠重跑pytest解決。

RQ1完整系統注入改善、RQ2遮蔽兼顧法律品質、RQ3引用改善兼顧問答，現有證據均不足支持完整結論。所有數據來自原始JSON/XML，可核對hash manifest；沒有捏造未執行的數字。

---

以下保留前階段交付紀錄；其「尚未實測7B」等敘述是當時歷史狀態，以本節及目前Gate為準。
'''
    prepend('docs/DELIVERY_REPORT.md',delivery)
    print('Rendered reports and',len(gates),'explicit acceptance gates from actual evidence')

if __name__=='__main__':main()
