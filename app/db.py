"""SQLite storage. Caller identifiers and IPs are stored only as keyed hashes. Raw values are never displayed."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS takes (
  id TEXT PRIMARY KEY,
  week_id TEXT NOT NULL,
  celebrity_id TEXT NOT NULL,
  caller_hash TEXT NOT NULL,
  call_sid_hash TEXT,
  created_at REAL NOT NULL,
  status TEXT NOT NULL,            -- recording|scoring|scored|posted|private|rejected|hidden|removed|failed
  audio_path TEXT,
  recording_url TEXT,
  transcript TEXT,
  score_json TEXT,
  ai_score REAL,
  consent_at REAL,
  filter_reasons TEXT,
  display_name TEXT,
  origin TEXT,
  celebrity_name TEXT,
  quote_id TEXT
);
CREATE INDEX IF NOT EXISTS takes_week ON takes(week_id, status);
CREATE TABLE IF NOT EXISTS votes (
  take_id TEXT NOT NULL,
  voter_hash TEXT NOT NULL,
  ip_hash TEXT NOT NULL,
  rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  created_at REAL NOT NULL,
  UNIQUE (take_id, voter_hash)
);
CREATE INDEX IF NOT EXISTS votes_ip ON votes(ip_hash, created_at);
CREATE TABLE IF NOT EXISTS reports (
  take_id TEXT NOT NULL,
  reporter_hash TEXT NOT NULL,
  reason TEXT,
  created_at REAL NOT NULL,
  UNIQUE (take_id, reporter_hash)
);
"""

ADJ = ["Bold", "Brave", "Cosmic", "Daring", "Electric", "Fearless", "Golden", "Hyper", "Jazzy", "Lucky", "Mighty",
       "Neon", "Plucky", "Quick", "Rogue", "Sly", "Turbo", "Velvet", "Wild", "Zesty"]
NOUN = ["Badger", "Comet", "Falcon", "Gecko", "Heron", "Koala", "Lynx", "Moose", "Otter", "Panda", "Puffin",
        "Raven", "Squid", "Tiger", "Walrus", "Yak"]


class DB:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self._migrate()

    def _migrate(self) -> None:
        cols = {r["name"] for r in self.q("PRAGMA table_info(takes)")}
        with self._lock:
            if "origin" not in cols:
                self.conn.execute("ALTER TABLE takes ADD COLUMN origin TEXT")
            if "celebrity_name" not in cols:
                self.conn.execute("ALTER TABLE takes ADD COLUMN celebrity_name TEXT")
            if "quote_id" not in cols:
                self.conn.execute("ALTER TABLE takes ADD COLUMN quote_id TEXT")

    def q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, args).fetchall()

    def x(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            return self.conn.execute(sql, args).rowcount

    # ---- takes
    def create_take(self, week_id: str, celebrity_id: str, caller_hash: str, call_sid_hash: str = "") -> str:
        tid = uuid.uuid4().hex[:16]
        n = int(tid[:8], 16)
        name = f"{ADJ[n % len(ADJ)]} {NOUN[(n // 7) % len(NOUN)]}"
        self.x("INSERT INTO takes (id, week_id, celebrity_id, caller_hash, call_sid_hash, created_at, status, display_name)"
               " VALUES (?,?,?,?,?,?,?,?)", (tid, week_id, celebrity_id, caller_hash, call_sid_hash, time.time(), "recording", name))
        return tid

    def get_take(self, tid: str) -> Optional[dict[str, Any]]:
        rows = self.q("SELECT * FROM takes WHERE id=?", (tid,))
        if not rows:
            return None
        d = dict(rows[0])
        d["score"] = json.loads(d["score_json"]) if d.get("score_json") else None
        return d

    def update_take(self, tid: str, **fields: Any) -> None:
        if not fields:
            return
        if "score" in fields:
            fields["score_json"] = json.dumps(fields.pop("score"))
        cols = ", ".join(f"{k}=?" for k in fields)
        self.x(f"UPDATE takes SET {cols} WHERE id=?", (*fields.values(), tid))

    # ---- votes / reports
    def add_vote(self, tid: str, voter_hash: str, ip_hash: str, rating: int, per_ip_per_take: int = 3,
                 per_ip_per_hour: int = 60) -> tuple[bool, str]:
        now = time.time()
        if self.q("SELECT 1 FROM votes WHERE take_id=? AND voter_hash=?", (tid, voter_hash)):
            return False, "already_voted"
        if self.q("SELECT COUNT(*) c FROM votes WHERE take_id=? AND ip_hash=?", (tid, ip_hash))[0]["c"] >= per_ip_per_take:
            return False, "ip_limit_take"
        if self.q("SELECT COUNT(*) c FROM votes WHERE ip_hash=? AND created_at>?", (ip_hash, now - 3600))[0]["c"] >= per_ip_per_hour:
            return False, "rate_limited"
        try:
            self.x("INSERT INTO votes VALUES (?,?,?,?,?)", (tid, voter_hash, ip_hash, int(rating), now))
        except sqlite3.IntegrityError:
            return False, "already_voted"
        return True, "ok"

    def vote_stats(self, tid: str) -> tuple[int, float]:
        r = self.q("SELECT COUNT(*) c, AVG(rating) a FROM votes WHERE take_id=?", (tid,))[0]
        return int(r["c"]), float(r["a"] or 0.0)

    def add_report(self, tid: str, reporter_hash: str, reason: str, hide_at: int = 3) -> int:
        try:
            self.x("INSERT INTO reports VALUES (?,?,?,?)", (tid, reporter_hash, (reason or "")[:200], time.time()))
        except sqlite3.IntegrityError:
            pass
        n = self.q("SELECT COUNT(*) c FROM reports WHERE take_id=?", (tid,))[0]["c"]
        if n >= hide_at:
            self.x("UPDATE takes SET status='hidden' WHERE id=? AND status='posted'", (tid,))
        return int(n)

    # ---- gallery / leaderboard
    def posted(self, week_id: str) -> list[dict[str, Any]]:
        out = []
        for r in self.q("SELECT * FROM takes WHERE week_id=? AND status='posted' ORDER BY created_at DESC", (week_id,)):
            d = dict(r)
            d["score"] = json.loads(d["score_json"]) if d.get("score_json") else None
            d["votes"], d["avg_rating"] = self.vote_stats(d["id"])
            out.append(d)
        return out


def blended_score(ai: float, votes: int, avg_rating: float, cfg: dict) -> float:
    """Bayesian blend: crowd score (1-5 stars -> 0-100) shrinks toward the AI score until enough votes arrive."""
    m = cfg.get("prior_votes", 5)
    crowd = (avg_rating - 1) / 4 * 100 if votes else ai
    crowd_smoothed = (m * ai + votes * crowd) / (m + votes)
    wa, wc = cfg.get("ai_weight", 0.5), cfg.get("crowd_weight", 0.5)
    return round((wa * ai + wc * crowd_smoothed) / (wa + wc), 1)


def leaderboard(db: DB, week_id: str, cfg: dict, limit: int = 25) -> list[dict[str, Any]]:
    rows = db.posted(week_id)
    for r in rows:
        r["blended"] = blended_score(r["ai_score"] or 0.0, r["votes"], r["avg_rating"], cfg)
    rows.sort(key=lambda r: (-r["blended"], r["created_at"]))
    return rows[:limit]
