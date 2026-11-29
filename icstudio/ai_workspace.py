"""Local, project-scoped assistant investigations. Keep credentials out of the journal."""
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import time

from .model import uid


class Investigations:
    def __init__(self, root, project_id):
        self.path = Path(root) / 'assistant-investigations.sqlite3'
        self.project = project_id

    @contextmanager
    def db(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute('PRAGMA foreign_keys=ON')
                db.execute('PRAGMA trusted_schema=OFF')
                db.execute('CREATE TABLE IF NOT EXISTS investigations (id TEXT PRIMARY KEY, project TEXT NOT NULL, title TEXT NOT NULL, version INTEGER NOT NULL, updated REAL NOT NULL, state TEXT NOT NULL, branch TEXT NOT NULL DEFAULT "")')
                db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, thread TEXT NOT NULL REFERENCES investigations(id), kind TEXT NOT NULL, data TEXT NOT NULL)')
                db.execute('CREATE TABLE IF NOT EXISTS procedures (project TEXT, name TEXT, data TEXT NOT NULL, PRIMARY KEY(project,name))')
                yield db
        except sqlite3.Error as exc:
            raise ValueError('Could not access the assistant journal. '+str(exc)) from exc

    def list(self):
        with self.db() as db:
            return [dict(r) for r in db.execute('SELECT id,title,version,branch FROM investigations WHERE project=? ORDER BY updated DESC,id', (self.project,))]

    def save(self, key, version, title, state, event=None):
        title = title.strip()[:120]
        if not title:
            raise ValueError('Give this investigation a name.')
        data = json.dumps(state, ensure_ascii=False, allow_nan=False)
        with self.db() as db:
            if key is None:
                key = uid()
                version = 0
                db.execute('INSERT INTO investigations(id,project,title,version,updated,state) VALUES(?,?,?,1,?,?)',
                           (key,self.project,title,time.time(),data))
            elif db.execute('UPDATE investigations SET title=?,version=version+1,updated=?,state=? WHERE id=? AND project=? AND version=?',
                            (title,time.time(),data,key,self.project,version)).rowcount != 1:
                raise ValueError('The investigation changed in another window. Reopen it before saving.')
            if event:
                self._event(db,key,*event)
        return key, version+1

    def load(self, key):
        with self.db() as db:
            item = db.execute('SELECT * FROM investigations WHERE project=? AND id=?',(self.project,key)).fetchone()
            if not item:
                raise ValueError('This investigation is unavailable in the current project.')
            return {**dict(item), 'state':json.loads(item['state'])}

    @staticmethod
    def _event(db,key,kind,data):
        db.execute('INSERT INTO events(thread,kind,data) VALUES(?,?,?)',
                   (key,kind,json.dumps(data,ensure_ascii=False,allow_nan=False)))

    def record(self,key,kind,data):
        with self.db() as db:
            if not db.execute('SELECT 1 FROM investigations WHERE id=? AND project=?',(key,self.project)).fetchone():
                raise ValueError('The investigation is unavailable.')
            self._event(db,key,kind,data)

    def history(self,key):
        with self.db() as db:
            return [(r['kind'],json.loads(r['data'])) for r in db.execute(
                'SELECT e.kind,e.data FROM events e JOIN investigations i ON e.thread=i.id WHERE i.id=? AND i.project=? ORDER BY e.seq',(key,self.project))]

    def set_branch(self,key,branch):
        with self.db() as db:
            if db.execute('UPDATE investigations SET branch=? WHERE id=? AND project=? AND branch IN ("",?)',
                          (branch,key,self.project,branch)).rowcount != 1:
                raise ValueError('This investigation already has another branch.')

    def procedures(self):
        with self.db() as db:
            return {r['name']:json.loads(r['data']) for r in db.execute('SELECT name,data FROM procedures WHERE project=? ORDER BY name',(self.project,))}

    def save_procedure(self,name,data):
        if not name.strip() or len(name)>100 or not data.get('steps'):
            raise ValueError('Give the procedure a name and choose at least one test or plan.')
        with self.db() as db:
            db.execute('INSERT INTO procedures VALUES(?,?,?) ON CONFLICT(project,name) DO UPDATE SET data=excluded.data',
                       (self.project,name.strip(),json.dumps(data,allow_nan=False)))
