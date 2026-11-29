"""Render each advisory with traceable reachability limits, without equating severity with exploitability."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def main():
    data=json.loads((ROOT/'runtime/phase4/evidence/native-triage.json').read_text(encoding='utf-8'))
    lines=['# 原生依賴逐項風險台帳','',
        '來源為既有 pinned-image Trivy命中與本輪CVE CNA主來源核對。36筆為PUBLISHED，1筆仍未核實；不是37個已確認可利用漏洞。新建映像的OS套件可能與前次掃描不同，完整重掃尚須列入發布Gate。','',
        '共同緩解：只收PDF/PNG/JPEG、magic與實際解碼、單OCR slot、子程序CPU/記憶體/逾時、唯讀根檔案系統、移除capabilities、內網服務、獨立維護寫入key。這些不能消除native程式漏洞。','',
        '|CVE／套件與版本|受影響條件（CNA）|目前路徑與證據|修補／升級風險|發布阻擋|',
        '|---|---|---|---|---|']
    for item in data['advisories']:
        packages=sorted({p['package']+' '+p['version'] for p in item['packages']})
        desc=item.get('description','')
        low=desc.lower()
        if '.traineddata' in low or 'traineddata' in low:
            reach='需控制OCR模型資料；上傳白名單不收traineddata，語言與模型路徑固定。未證明文件可觸發；供應鏈仍可信任根風險。'
            block='受限展示不單因此命中阻擋；正式發布須確認模型來源及套件適用性。'
        elif 'infocmp' in low:
            reach='條件涉及infocmp CLI；file_worker不呼叫它，無任意命令工具。未發現HTTP文件路徑，仍保留套件更新責任。'
            block='不是已確認遠端阻擋項；需記錄可達性審查。'
        elif 'tiffcrop' in low:
            reach='條件涉及tiffcrop CLI；服務不呼叫它，直接TIFF上傳拒絕。嵌入解碼器仍須另查，不能一概推定不可達。'
            block='需完成適用性確認；不以未重現當安全。'
        elif 'libxml2' in low or any(p['package']=='libxml2' for p in item['packages']):
            reach='API不收XML，不呼叫XInclude/XPointer；PyMuPDF bundled native與系統libxml2須分清。未證明PDF/OCR路徑使用該易受影響函式。'
            block='公開敏感文件服務前須完成函式／build條件審查；受限合成展示為PARTIAL。'
        else:
            reach='套件存在已核對；攻擊輸入、程式入口與build條件尚未逐一重現。runtime-inventory.json保留版本與ELF連結。'
            block='未完成適用性／緩解驗收，阻擋正式公開發布。'
        item['assessedReachability']=reach;item['releaseAssessment']=block
        fixed=sorted({p['scannerFix'] for p in item['packages'] if p.get('scannerFix')})
        upstream=[]
        for affected in item.get('affected',[]):
            upstream.append({'product':affected.get('product'),'versions':affected.get('versions',[])})
        item['vendorAffectedVersionStatements']=upstream
        fix='前次stable掃描未列出修補版；CNA版本範圍見JSON，不能把upstream修補等同Debian已回補。' if not fixed else '掃描列出的修補版：'+','.join(fixed)
        fix+=' 升級須回歸OCR/ABI/索引與7B流程。'
        def cell(s):return s.replace('|','／').replace('\n',' ')
        description=desc[:350] if desc else '主來源未核實；不得猜測漏洞機制。'
        link='['+item['cve']+']('+item['primarySource']+')'
        lines.append('|'+cell(link+'；'+'；'.join(packages))+'|'+cell(description)+'|'+cell(reach)+'|'+cell(fix)+'|'+cell(block)+'|')
    target=ROOT/'docs/security'
    (target/'NATIVE_RISK_REGISTER.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (ROOT/'runtime/phase4/evidence/native-triage-assessed.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Rendered',len(data['advisories']),'advisory records with conditions and reachability limits')

if __name__=='__main__':main()
