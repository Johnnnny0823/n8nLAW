import contextlib
import json
import secrets
import sqlite3
import time
from pathlib import Path


class Store:
    def __init__(self, path, ttl=86400, event_ttl=604800):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path, self.ttl, self.event_ttl = str(path), ttl, event_ttl
        with self.db() as db:
            db.executescript('''
              PRAGMA journal_mode=WAL;
              CREATE TABLE IF NOT EXISTS logins(token TEXT PRIMARY KEY, owner TEXT, expires REAL);
              CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, owner TEXT, expires REAL);
              CREATE TABLE IF NOT EXISTS messages(chat TEXT, role TEXT, content TEXT, created REAL);
              CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, timestamp REAL, type TEXT,
                risk TEXT, action TEXT, rule TEXT, request TEXT);
              CREATE TABLE IF NOT EXISTS versions(name TEXT PRIMARY KEY, manifest TEXT, created REAL);
            ''')

    @contextlib.contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def purge(self):
        now = time.time()
        with self.db() as db:
            db.execute('DELETE FROM logins WHERE expires < ?', (now,))
            db.execute('DELETE FROM chats WHERE expires < ?', (now,))
            db.execute('DELETE FROM messages WHERE chat NOT IN (SELECT id FROM chats)')
            db.execute('DELETE FROM events WHERE timestamp < ?', (now - self.event_ttl,))

    def event(self, kind, request_id, risk='low', action='allow', rule='none'):
        # Callers use fixed rule IDs only. Never accept content, IPs, usernames or filenames.
        with self.db() as db:
            db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',
                       (secrets.token_hex(16), time.time(), kind, risk, action, rule, request_id))

    def create_chat(self, owner):
        chat = secrets.token_hex(24)
        with self.db() as db:
            db.execute('INSERT INTO chats VALUES (?,?,?)', (chat, owner, time.time() + self.ttl))
        return chat

    def owns(self, chat, owner):
        with self.db() as db:
            return bool(db.execute('SELECT id FROM chats WHERE id=? AND owner=? AND expires>?',
                                   (chat, owner, time.time())).fetchone())

    def history(self, chat):
        with self.db() as db:
            rows = db.execute('SELECT role,content FROM messages WHERE chat=? ORDER BY created DESC LIMIT 12',
                              (chat,)).fetchall()
        return [dict(x) for x in reversed(rows)]

    def append(self, chat, question, answer):
        with self.db() as db:
            now = time.time()
            if not db.execute('SELECT id FROM chats WHERE id=? AND expires>?', (chat, now)).fetchone():
                return
            db.executemany('INSERT INTO messages VALUES (?,?,?,?)',
                           [(chat, 'user', question[:8000], now), (chat, 'assistant', answer[:8000], now + .001)])
            # Keep memory bounded even within the TTL.
            db.execute('DELETE FROM messages WHERE chat=? AND rowid NOT IN '
                       '(SELECT rowid FROM messages WHERE chat=? ORDER BY created DESC LIMIT 12)', (chat, chat))

    def delete(self, chat, owner):
        if not self.owns(chat, owner):
            return False
        with self.db() as db:
            db.execute('DELETE FROM messages WHERE chat=?', (chat,))
            db.execute('DELETE FROM chats WHERE id=? AND owner=?', (chat, owner))
        return True

    def dashboard(self):
        with self.db() as db:
            totals = {r['type']: r['n'] for r in db.execute('SELECT type,count(*) n FROM events GROUP BY type')}
            events = [dict(x) for x in db.execute('SELECT * FROM events ORDER BY timestamp DESC LIMIT 100')]
            versions = [dict(x) for x in db.execute('SELECT name,created FROM versions ORDER BY created DESC LIMIT 10')]
        return {'total': sum(totals.values()), 'counts': totals, 'events': events, 'versions': versions}
