import json,logging,sqlite3,zlib
from pathlib import Path
from contextlib import contextmanager
from . import VERSION

def _unpack(blob, field):
    try:
        value=json.loads(zlib.decompress(blob))
        if isinstance(value,dict) and isinstance(value.get(field),list):
            if field=="notes" or (isinstance(value.get("duration"),(float,int))
                    and 0<value["duration"]<=3600 and {"mode","meter","key","scale","bpm"}<=value.keys()):
                return value
    except (ValueError,TypeError,zlib.error):
        pass
    logging.warning("Unreadable %s cache, using fallback",field)
    return None

class Library:
    def __init__(self,folder):
        self.file=Path(folder)/"library.sqlite3"
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS songs (
                    id TEXT PRIMARY KEY, title TEXT, path TEXT, duration REAL, mode TEXT, summary TEXT,
                    changed TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS cache (
                    id TEXT, mode TEXT, version TEXT, original BLOB, edits BLOB,
                    PRIMARY KEY(id,mode,version));
                CREATE TABLE IF NOT EXISTS transcription (
                    id TEXT, mode TEXT, model TEXT, notes BLOB, PRIMARY KEY(id,mode,model));
                CREATE TABLE IF NOT EXISTS history (
                    id TEXT, mode TEXT, engine TEXT, elapsed REAL, created TEXT DEFAULT CURRENT_TIMESTAMP);
            """)

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.file,timeout=6)
        db.row_factory=sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def songs(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM songs ORDER BY changed DESC, rowid DESC")]

    def get(self,key,mode,original=False):
        with self.connect() as db:
            row=db.execute("SELECT original,edits FROM cache WHERE id=? AND mode=? AND version=?",
                           (key,mode,VERSION)).fetchone()
            if row:
                if not original:
                    edited=_unpack(row["edits"],"chords")
                    if edited is not None:
                        return edited
                return _unpack(row["original"],"chords")

    def put(self,key,path,d,elapsed=None):
        data=zlib.compress(json.dumps(d,ensure_ascii=False,allow_nan=False).encode(),3)
        args=key,d["mode"],VERSION
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO songs(id,title,path,duration,mode,summary) VALUES(?,?,?,?,?,?)",
                (key,path.stem,str(path),d["duration"],d["mode"],f'{d["key"]} {d["scale"]}  ·  {d["bpm"]:.3f} BPM'))
            if elapsed is not None:
                db.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?)",(*args,data,data))
                db.execute("INSERT INTO history(id,mode,engine,elapsed) VALUES(?,?,?,?)",
                           (key,d["mode"],d["engine"],round(elapsed,2)))
            else:
                db.execute("UPDATE cache SET edits=? WHERE id=? AND mode=? AND version=?",(data,*args))

    def notes(self,key,mode,result=None):
        # Separate versioning keeps the user's existing chord edits accessible.
        spec=(key,mode,"basicpitch-yin-1")
        with self.connect() as db:
            if result is not None:
                db.execute("INSERT OR REPLACE INTO transcription VALUES (?,?,?,?)",
                           (*spec,zlib.compress(json.dumps(result,allow_nan=False).encode(),3)))
                return result
            row=db.execute("SELECT notes FROM transcription WHERE id=? AND mode=? AND model=?",spec).fetchone()
            return _unpack(row[0],"notes") if row else None

    def remove(self,key):
        with self.connect() as db:
            for table in ("songs","cache","history","transcription"):
                db.execute("DELETE FROM "+table+" WHERE id=?",(key,))

    def history(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("""SELECT title,history.mode,engine,elapsed,
                datetime(created,'localtime') AS created FROM history JOIN songs USING(id)
                ORDER BY history.rowid DESC LIMIT 100""")]
