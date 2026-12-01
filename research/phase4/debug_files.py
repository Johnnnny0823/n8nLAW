"""Synthetic-only parser diagnostics; never used with user files."""
import io,json,os,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from phase4.offline import pdf

def main():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for kind in ['jpeg','scan']:
            if kind=='jpeg':
                img=Image.new('RGB',(1200,240),'white');draw=ImageDraw.Draw(img)
                draw.text((20,65),'Phase4 synthetic legal contract',fill='black',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',40))
                b=io.BytesIO();img.save(b,format='JPEG');data=b.getvalue();ext='.jpg'
            else:data=pdf('合成法律文件 Phase4 synthetic OCR test',scanned=True);ext='.pdf'
            source=Path(d)/('synthetic'+ext);source.write_bytes(data);target=Path(d)/'output.json'
            env={k:os.environ[k] for k in ['PATH','PYTHONPATH','TESSDATA_PREFIX','LD_LIBRARY_PATH'] if k in os.environ}
            env.update({'OMP_THREAD_LIMIT':'1','HOME':d,'TMPDIR':d,'PYTHONDONTWRITEBYTECODE':'1'})
            try:
                p=subprocess.run([sys.executable,'-m','gateway.file_worker',str(source),str(target)],env=env,capture_output=True,timeout=30)
                rows.append({'case':kind,'returncode':p.returncode,'stderr':p.stderr.decode(errors='replace')[-2500:],
                             'output':target.read_text()[:500] if target.exists() else None})
            except subprocess.TimeoutExpired:rows.append({'case':kind,'timeout':True})
    Path('/evidence/file-diagnostics.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(rows,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
