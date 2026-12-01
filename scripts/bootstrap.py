"""Generate local-only secrets and n8n header credential; never print credentials."""
import argparse
import getpass
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gateway.auth import password_hash

parser = argparse.ArgumentParser()
parser.add_argument('--username', default='researcher')
args = parser.parse_args()
path = Path('.env')
if path.exists():
    raise SystemExit('Refusing to overwrite .env')
password = getpass.getpass('New administrator password (minimum 14 characters): ')
if len(password) < 14:
    raise SystemExit('Password too short')
key, read, write, encryption = (secrets.token_urlsafe(48) for _ in range(4))
accounts = {args.username: {'passwordHash': password_hash(password), 'role': 'admin'}}
env = {'PUBLIC_ORIGIN': 'http://localhost:8088', 'COOKIE_SECURE': 'false',
       'ACCOUNTS_JSON': json.dumps(accounts, separators=(',', ':')), 'N8N_GATEWAY_KEY': key,
       'QDRANT_READ_KEY': read, 'QDRANT_WRITE_KEY': write, 'N8N_ENCRYPTION_KEY': encryption}
path.write_text('\n'.join(k + "='" + v + "'" for k, v in env.items()) + '\n', encoding='utf-8')
directory = Path('runtime')
directory.mkdir(exist_ok=True)
credential = [{'id': 'secure-gateway-header', 'name': 'Gateway Header', 'type': 'httpHeaderAuth',
               'data': {'name': 'X-Gateway-Key', 'value': key}}]
(directory / 'n8n-credentials.json').write_text(json.dumps(credential), encoding='utf-8')
print('Created ignored .env and runtime/n8n-credentials.json. Restrict local file permissions before use.')
