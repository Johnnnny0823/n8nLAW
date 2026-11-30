"""New Phase 5 lab; never modifies Phase 4 sources, results or configuration."""
from pathlib import Path
import json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'research/phase4/setup.py').read_text(encoding='utf-8')
source=source.replace("runtime/phase4","runtime/phase5").replace('phase4-','phase5-').replace('18088','18089').replace('PHASE4_','PHASE5_')
exec(compile(source,str(__file__),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
raw=(ROOT/'research/phase4/compose.yml').read_text()
raw=raw.replace('name: legal-phase4','name: legal-phase5').replace('PHASE4_','PHASE5_').replace('runtime/phase4','runtime/phase5')
raw=raw.replace('image: legal-phase4-gateway:ee079c5','image: legal-phase5-gateway:local').replace('context: ${PHASE5_SECURE_TREE}','context: ${PHASE5_ROOT}')
raw=raw.replace('127.0.0.1:18088','127.0.0.1:18089').replace('OLLAMA_MAX_LOADED_MODELS: "2"','OLLAMA_MAX_LOADED_MODELS: "1"').replace('OLLAMA_MAX_QUEUE: "2"','OLLAMA_MAX_QUEUE: "1"')
raw=raw.replace('volumes: ["gateway_data:/data"]','group_add: ["10003"]\n    volumes: ["gateway_data:/data", "parser_socket:/run/legal-parser:ro"]')
raw=raw.replace('  n8n:\n','  parser:\n    image: legal-phase5-gateway:local\n    entrypoint: [python, -m, gateway.parser_server]\n    user: "10002:10003"\n    network_mode: none\n    cap_drop: [ALL]\n    security_opt: ["no-new-privileges:true"]\n    read_only: true\n    volumes: ["parser_socket:/run/legal-parser"]\n    tmpfs: ["/tmp:size=128m,noexec,nosuid,uid=10002,gid=10003"]\n    mem_limit: 1g\n    cpus: 1\n    pids_limit: 32\n  n8n:\n')
raw=raw.replace('N8N_ENCRYPTION_KEY: ${N8N_ENCRYPTION_KEY}','N8N_ENCRYPTION_KEY: ${N8N_ENCRYPTION_KEY}\n      N8N_CONCURRENCY_PRODUCTION_LIMIT: "1"')
raw=raw.replace('  gateway_data: {}','  parser_socket: {}\n  gateway_data: {}')
raw=raw.replace('PYTHONPATH: /app:/research','PYTHONPATH: /app:/research\n    group_add: ["10003"]')
raw=raw.replace('volumes:\n      - ${PHASE5_ROOT}/research:/research:ro','volumes:\n      - parser_socket:/run/legal-parser:ro\n      - ${PHASE5_ROOT}/research:/research:ro')
# Reuse the already built Qdrant image; data are copied offline, never re-embedded.
raw=raw.replace('context: ${PHASE5_ROOT}\n      dockerfile: Dockerfile.qdrant','context: ${PHASE5_SECURE_TREE}\n      dockerfile: Dockerfile.qdrant')
(ROOT/'research/phase5/compose.yml').write_text(raw,encoding='utf-8',newline='\n')
e=ROOT/'runtime/phase5/evidence'
p4=ROOT/'docs/research/results/phase4'
manifest={p.relative_to(p4).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in p4.rglob('*') if p.is_file()}
(e/'phase4-preservation.json').write_text(json.dumps({'phase4Commit':'7c24615bd053ec405ead1d3235dfce23c52b3cf2','files':manifest},indent=2)+'\n')
print('Phase 5 configuration and Phase 4 preservation manifest created')
