from sqlalchemy import create_engine, event as sa_event, text
from pathlib import Path
from time import time
import json
from dataclasses import asdict
from ..core.settings import Config, defaults

MIGRATIONS = [
    """CREATE TABLE videos(id TEXT PRIMARY KEY,name TEXT,demo INTEGER,created REAL);
CREATE TABLE zones(id INTEGER PRIMARY KEY AUTOINCREMENT,video TEXT REFERENCES videos ON DELETE CASCADE,name TEXT,body TEXT,UNIQUE(video,name));
CREATE TABLE models(id TEXT PRIMARY KEY,provenance TEXT);
CREATE TABLE sessions(id TEXT PRIMARY KEY,video TEXT REFERENCES videos ON DELETE CASCADE,model TEXT REFERENCES models,status TEXT,created REAL,config TEXT,zones TEXT,frames INTEGER DEFAULT 0,seconds REAL DEFAULT 0,fps REAL,latency REAL,ram REAL,error TEXT);
CREATE TABLE tracks(session TEXT REFERENCES sessions ON DELETE CASCADE,track INTEGER,first REAL,last REAL,PRIMARY KEY(session,track));
CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT,session TEXT REFERENCES sessions ON DELETE CASCADE,track INTEGER,zone TEXT,kind TEXT,time REAL,explanation TEXT,status TEXT DEFAULT 'pending');
CREATE TABLE evidence(event INTEGER PRIMARY KEY REFERENCES events ON DELETE CASCADE,jpeg BLOB NOT NULL,clip BLOB);
CREATE TABLE reviews(id INTEGER PRIMARY KEY,event INTEGER REFERENCES events ON DELETE CASCADE,status TEXT,created REAL);
CREATE TABLE evaluations(id INTEGER PRIMARY KEY,model TEXT REFERENCES models,report TEXT,created REAL);
CREATE TABLE settings(id INTEGER PRIMARY KEY,body TEXT);
CREATE INDEX event_filter ON events(session,status)""",
    """CREATE TABLE incidents(id INTEGER PRIMARY KEY, session TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE);
ALTER TABLE events ADD COLUMN incident INTEGER REFERENCES incidents ON DELETE CASCADE;
INSERT INTO incidents SELECT id,session FROM events;
UPDATE events SET incident=id;
CREATE INDEX incident_events ON events(incident,id)""",
    """ALTER TABLE sessions ADD COLUMN duration REAL;
ALTER TABLE sessions ADD COLUMN active_seconds REAL;
ALTER TABLE sessions ADD COLUMN cpu_percent REAL;
ALTER TABLE sessions ADD COLUMN output_bytes INTEGER""",
]


class Store:
    def __init__(self, root: Path, recover=True):
        self.root = root
        for folder in ("uploads", "evidence"):
            (root / folder).mkdir(exist_ok=True, parents=True)
        self.engine = create_engine(
            "sqlite:///" + str(root / "sentinel.db"), connect_args={"timeout": 15}
        )

        @sa_event.listens_for(self.engine, "connect")
        def configure(db, _):
            db.execute("PRAGMA foreign_keys=ON")

        with self.engine.begin() as c:
            version = c.exec_driver_sql("pragma user_version").scalar()
            if version > len(MIGRATIONS):
                raise ValueError("Database newer than application")
            if version < len(MIGRATIONS):
                c.exec_driver_sql("BEGIN IMMEDIATE")
            for i, m in enumerate(MIGRATIONS[version:], version + 1):
                for stmt in m.split(";"):
                    c.exec_driver_sql(stmt)
                c.exec_driver_sql(f"pragma user_version={i}")
            c.execute(
                text("insert or ignore into settings values(1,:body)"),
                dict(body=defaults().model_dump_json()),
            )
            if not recover:
                return
            c.execute(
                text(
                    "update sessions set status='interrupted' where status in ('running','paused','stopping')"
                )
            )

    def rows(self, sql, **params):
        with self.engine.begin() as c:
            return [dict(r) for r in c.execute(text(sql), params).mappings()]

    def write(self, sql, **params):
        with self.engine.begin() as c:
            return c.execute(text(sql), params).lastrowid

    def config(self):
        return Config.model_validate_json(
            self.rows("select body from settings")[0]["body"]
        )

    def zones(self, video):
        return [
            dict(id=r["id"], **json.loads(r["body"]))
            for r in self.rows(
                "select * from zones where video=:v order by id", v=video
            )
        ]

    def add_video(self, v, name, demo, zones):
        with self.engine.begin() as c:
            c.execute(
                text("insert into videos values(:v,:n,:d,:t)"),
                dict(v=v, n=name, d=demo, t=time()),
            )
            for z in zones:
                c.execute(
                    text("insert into zones(video,name,body) values(:v,:n,:b)"),
                    dict(v=v, n=z.name, b=z.model_dump_json()),
                )

    def start(self, s, v, model, config, zones):
        with self.engine.begin() as c:
            c.execute(
                text("insert or ignore into models values(:m,:p)"),
                dict(m=model, p=config.model),
            )
            c.execute(
                text(
                    "insert into sessions(id,video,model,status,created,config,zones) values(:s,:v,:m,'running',:t,:c,:z)"
                ),
                dict(
                    s=s,
                    v=v,
                    m=model,
                    t=time(),
                    c=config.model_dump_json(),
                    z=json.dumps(zones),
                ),
            )

    def observe(self, s, obs, jpeg, clip=None, *, previous=None):
        with self.engine.begin() as c:
            if previous is None:
                incident = c.execute(
                    text("insert into incidents(session) values(:s)"), dict(s=s)
                ).lastrowid
            else:
                incident = c.execute(
                    text(
                        "select incident from events where id=:i and session=:s and track=:track and zone=:zone"
                    ),
                    dict(i=previous, s=s, track=obs.track, zone=obs.zone),
                ).scalar_one()
            i = c.execute(
                text(
                    "insert into events(session,track,zone,kind,time,explanation,incident) values(:s,:track,:zone,:kind,:time,:explanation,:incident)"
                ),
                dict(s=s, incident=incident, **asdict(obs)),
            ).lastrowid
            c.execute(
                text("insert into evidence values(:i,:j,:c)"), dict(i=i, j=jpeg, c=clip)
            )
            return i

    def review(self, i, status):
        with self.engine.begin() as c:
            if not c.execute(
                text("update events set status=:s where id=:i"), dict(i=i, s=status)
            ).rowcount:
                raise KeyError(i)
            c.execute(
                text("insert into reviews(event,status,created) values(:i,:s,:t)"),
                dict(i=i, s=status, t=time()),
            )

    def events(self, session=None, status=None):
        return self.rows(
            "select e.*,v.name video_name,v.demo, a.clip is not null has_clip from events e join evidence a on a.event=e.id join sessions s on e.session=s.id join videos v on s.video=v.id where (:s is null or e.session=:s) and (:r is null or e.status=:r) order by e.id desc",
            s=session,
            r=status,
        )

    def incidents(self, session=None, status=None):
        groups = {}
        for event in self.events(session):
            group = groups.setdefault(
                event["incident"], dict(id=event["incident"], timeline=[])
            )
            group["timeline"].append(event)
        for group in groups.values():
            group["timeline"].reverse()
            states = {e["status"] for e in group["timeline"]}
            group["status"] = states.pop() if len(states) == 1 else "pending"
        return [g for g in groups.values() if not status or g["status"] == status]

    def review_incident(self, incident, last_event, status):
        with self.engine.begin() as c:
            c.exec_driver_sql("BEGIN IMMEDIATE")
            latest = c.execute(
                text("select max(id) from events where incident=:i"), dict(i=incident)
            ).scalar()
            if latest is None:
                raise KeyError(incident)
            if latest != last_event:
                raise ValueError(
                    "New evidence arrived. Refresh the incident before reviewing."
                )
            params = dict(i=incident, s=status, t=time())
            c.execute(text("update events set status=:s where incident=:i"), params)
            c.execute(
                text(
                    "insert into reviews(event,status,created) select id,:s,:t from events where incident=:i"
                ),
                params,
            )

    def remove(self, v):
        for r in self.rows("select id from sessions where video=:v", v=v):
            (self.root / "evidence" / (r["id"] + ".mp4")).unlink(missing_ok=True)
        for suffix in (".mp4", ".mpg"):
            (self.root / "uploads" / (v + suffix)).unlink(missing_ok=True)
        self.write("delete from videos where id=:v", v=v)

    def purge(self, days):
        for r in self.rows(
            "select id from videos where created<:cut and id not in (select video from sessions where status in ('running','paused','stopping'))",
            cut=time() - 86400 * days,
        ):
            self.remove(r["id"])
