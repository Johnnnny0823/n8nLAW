"""Create isolated Phase 4 configuration without printing secrets or altering old files."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from gateway.auth import password_hash

base = ROOT/'runtime/phase4'
config = base/'config'
config.mkdir(parents=True,exist_ok=True)
for name in ('evidence','sources','private'):
    (base/name).mkdir(exist_ok=True)
if (config/'phase4.env').exists():
    raise SystemExit('Refusing to overwrite Phase 4 credentials')
password = secrets.token_urlsafe(24)
accounts={name:{'passwordHash':password_hash(password),'role':role}
          for name,role in [('phase4-user','user'),('phase4-other','user'),('phase4-admin','admin')]}
keys={key:secrets.token_urlsafe(48) for key in ['N8N_GATEWAY_KEY','N8N_ENCRYPTION_KEY','QDRANT_READ_KEY','QDRANT_WRITE_KEY']}
env={**keys,'ACCOUNTS_JSON':json.dumps(accounts,separators=(',',':')),
     'PHASE4_ROOT':str(ROOT).replace('\\','/'),
     'PHASE4_SECURE_TREE':str(ROOT.parent/'phase4-secure').replace('\\','/'),
     'PUBLIC_ORIGIN':'http://127.0.0.1:18088','CHAT_MODEL':'qwen2.5:7b'}
(config/'phase4.env').write_text('\n'.join(k+"='"+v+"'" for k,v in env.items())+'\n',encoding='utf-8')
(config/'login.json').write_text(json.dumps({'username':'phase4-user','password':password}),encoding='utf-8')
(config/'n8n-credentials.json').write_text(json.dumps([{'id':'secure-gateway-header','name':'Gateway Header',
    'type':'httpHeaderAuth','data':{'name':'X-Gateway-Key','value':keys['N8N_GATEWAY_KEY']}}]),encoding='utf-8')
snapshot={'baseline':subprocess.check_output(['git','rev-parse','1067506'],cwd=ROOT,text=True).strip(),
          'secure':subprocess.check_output(['git','rev-parse','ee079c5'],cwd=ROOT,text=True).strip(),
          'startingBranch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
          'tags':subprocess.check_output(['git','tag','--list'],cwd=ROOT,text=True).splitlines(),
          'baselineUnmodified':True,'secretsPrinted':False}
(base/'evidence/versions.json').write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf-8')
print('Isolated configuration created. Old runtime credentials unchanged.')
