"""A small SQLite file for what people tell the bot: verdicts on drafts, the drafts themselves, and
the rules each person confirmed. One connection per call, so any thread may use it."""
from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
create table if not exists events (id integer primary key, at text, user text, channel text, thread text,
                                   job text, verdict text, note text);
create table if not exists drafts (id integer primary key, at text, user text, channel text, thread text,
                                   run integer, platform text, ask text, body text);
create table if not exists rules (id integer primary key, at text, user text, rule text, status text,
                                  channel text, thread text);
create table if not exists learning (id integer primary key, at text, user text, channel text, thread text, state text);
"""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Store:
    def __init__(self, home: Path):
        self.path = Path(home) / "feedback.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.run(lambda db: db.executescript(SCHEMA))
        self.add_column("drafts", "job", "text")  # which request the draft answered (channel:ts)

    def add_column(self, table: str, column: str, kind: str) -> None:
        """Add a column to a file made by an earlier version."""
        def work(db):
            if column not in [r[1] for r in db.execute(f"pragma table_info({table})")]:
                db.execute(f"alter table {table} add column {column} {kind}")
        self.run(work)

    def run(self, work):
        with self.lock:
            db = sqlite3.connect(self.path, timeout=10)
            db.row_factory = sqlite3.Row
            try:
                out = work(db)
                db.commit()
                return out
            finally:
                db.close()

    def rows(self, sql: str, *args) -> list[dict]:
        return self.run(lambda db: [dict(r) for r in db.execute(sql, args).fetchall()])

    # verdicts ---------------------------------------------------------------------------
    def event(self, user: str, channel: str, thread: str, job: str, verdict: str, note: str = "") -> None:
        self.run(lambda db: db.execute(
            "insert into events (at, user, channel, thread, job, verdict, note) values (?,?,?,?,?,?,?)",
            (now(), user, channel, thread, job, verdict, note[:2000])))

    def events(self, channel: str, thread: str) -> list[dict]:
        return self.rows("select * from events where channel=? and thread=? order by id", channel, thread)

    # drafts -----------------------------------------------------------------------------
    def save_drafts(self, user: str, channel: str, thread: str, run: int, ask: str, drafts: dict,
                    job: str = "") -> None:
        def work(db):
            for platform, body in drafts.items():
                db.execute("insert into drafts (at, user, channel, thread, run, platform, ask, body, job) "
                           "values (?,?,?,?,?,?,?,?,?)",
                           (now(), user, channel, thread, run, platform, ask[:2000], body, job))
        self.run(work)

    def drafts(self, user: str, channel: str, thread: str) -> list[dict]:
        return self.rows("select * from drafts where user=? and channel=? and thread=? order by run, id",
                         user, channel, thread)

    # rules ------------------------------------------------------------------------------
    def add_rule(self, user: str, rule: str, channel: str = "", thread: str = "", status: str = "pending") -> int:
        """A rule starts as a question (pending). Only the person's own press makes it active."""
        return self.run(lambda db: db.execute(
            "insert into rules (at, user, rule, status, channel, thread) values (?,?,?,?,?,?)",
            (now(), user, rule.strip()[:500], status, channel, thread)).lastrowid)

    def rule(self, rule_id: int) -> dict | None:
        found = self.rows("select * from rules where id=?", rule_id)
        return found[0] if found else None

    def set_rule(self, rule_id: int, status: str) -> None:
        self.run(lambda db: db.execute("update rules set status=? where id=?", (status, rule_id)))

    def rules(self, user: str) -> list[dict]:
        return self.rows("select * from rules where user=? and status='active' order by id", user)

    # learning how someone writes (learn.py) -----------------------------------------------
    def learning(self, user: str, channel: str, thread: str, state: str) -> None:
        self.run(lambda db: db.execute("insert into learning (at, user, channel, thread, state) values (?,?,?,?,?)",
                                       (now(), user, channel, thread, state)))

    def learning_state(self, user: str, channel: str, thread: str) -> str:
        found = self.rows("select state from learning where user=? and channel=? and thread=? order by id desc limit 1",
                          user, channel, thread)
        return found[0]["state"] if found else ""
