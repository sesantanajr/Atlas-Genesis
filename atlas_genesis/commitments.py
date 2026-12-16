"""Durable read-only commitments. Only the cognitive writer calls mutators.

All times are UTC epoch seconds. The host supplies authorised catalogue data
and observations. No connector, credential or action lives in this module.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .cir.requests import Request, Scope

DEFAULT_ZONE = "America/Sao_Paulo"
OPEN = ("draft", "clarifying", "active", "paused", "blocked", "failed")
TRANSITIONS = {
    "draft": {"clarifying", "active", "blocked", "cancelled"},
    "clarifying": {"active", "blocked", "cancelled", "expired"},
    "active": {"paused", "blocked", "completed", "failed", "cancelled", "expired"},
    "blocked": {"active", "clarifying", "expired", "cancelled"},
    "paused": {"active", "blocked", "expired", "cancelled"},
    "failed": {"active", "blocked", "expired", "cancelled"},
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS commitments(
 id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL, origin TEXT NOT NULL,
 revision INTEGER NOT NULL, state TEXT NOT NULL, due REAL, deadline REAL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS due_goals ON commitments(scope, due);
CREATE INDEX IF NOT EXISTS live_goals ON commitments(scope,state)
 WHERE state IN ('draft','clarifying','active','paused','blocked','failed');
CREATE TABLE IF NOT EXISTS commitment_events(
 seq INTEGER PRIMARY KEY, scope TEXT NOT NULL, goal INTEGER NOT NULL REFERENCES commitments(id),
 event_key TEXT NOT NULL, kind TEXT NOT NULL, at REAL NOT NULL, data TEXT NOT NULL,
 UNIQUE(goal,event_key));
CREATE INDEX IF NOT EXISTS goal_events ON commitment_events(scope,goal,seq);
CREATE INDEX IF NOT EXISTS scope_events ON commitment_events(scope,seq);
CREATE INDEX IF NOT EXISTS goal_changes ON commitment_events(scope,goal,seq) WHERE kind!='observed';
CREATE TABLE IF NOT EXISTS commitment_baseline(
 goal INTEGER PRIMARY KEY REFERENCES commitments(id), scope TEXT NOT NULL, readings TEXT NOT NULL);
"""


@dataclass(frozen=True)
class Group:
    key: str
    name: str
    count: int
    platform: str


@dataclass(frozen=True)
class Device:
    key: str
    label: str
    last_sync: Optional[float]


@dataclass(frozen=True)
class Snapshot:
    event: str
    group: str
    observed: float
    devices: Tuple[Device, ...] = ()
    issue: str = ""


def zone(name: str):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        # Windows embedded Python may have no IANA data. Current Brazilian
        # time only. Do not infer DST transitions for other zones.
        if name in (DEFAULT_ZONE, "UTC"):
            return timezone(timedelta(hours=-3 if name == DEFAULT_ZONE else 0))
        raise ValueError("missing time zone data")


def display(timestamp, name):
    return datetime.fromtimestamp(timestamp, zone(name)).strftime("%d/%m/%Y %H:%M %z") if timestamp else "—"


def deadline_at(value: str, now: float, name: str) -> Optional[float]:
    """Reject missing hours, past, ambiguous and nonexistent local instants."""
    tz = zone(name)
    local = datetime.fromtimestamp(now, tz)
    m = re.fullmatch(r"(?:(hoje|today|amanha|tomorrow|\d{4}-\d{2}-\d{2}) (?:as |at )?)?"
                     r"(\d\d?)(?:h(\d\d)?|:(\d\d)|\s*(am|pm))", value.strip())
    if not m:
        return None
    day, hour, minute, other, ampm = m.groups()
    try:
        date = local.date()
        if day in ("amanha", "tomorrow"):
            date += timedelta(days=1)
        elif day and "-" in day:
            date = datetime.strptime(day, "%Y-%m-%d").date()
        h = int(hour)
        if ampm:
            if not 1 <= h <= 12:
                return None
            h = h % 12 + 12 * (ampm == "pm")
        target = datetime(date.year, date.month, date.day, h, int(minute or other or 0), tzinfo=tz)
        if target.replace(fold=1).utcoffset() != target.utcoffset() or target.timestamp() <= now:
            return None
        return target.timestamp()
    except ValueError:
        return None


def inspect_sample(sample, group, now, last=None):
    """An incomplete or conflicting collection cannot close an incident."""
    if (not isinstance(sample, Snapshot) or sample.group != group.key
            or not isinstance(sample.event, str) or not sample.event
            or not isinstance(sample.devices, (tuple, list))):
        return "invalid"
    if sample.issue:
        return (sample.issue if sample.issue in ("denied", "incomplete", "conflict", "stale", "invalid")
                else "unavailable")
    if type(sample.observed) not in (int, float) or not math.isfinite(sample.observed):
        return "invalid"
    if not 0 <= now - sample.observed <= 600:
        return "stale"
    if last is not None and sample.observed <= last:
        return "stale"
    keys = set()
    for device in sample.devices:
        if (not isinstance(device, Device) or not isinstance(device.key, str)
                or not isinstance(device.label, str) or not device.label):
            return "invalid"
        if not device.key or device.key in keys:
            return "conflict"
        keys.add(device.key)
        if device.last_sync is None:
            return "unavailable"
        if (type(device.last_sync) not in (int, float) or not math.isfinite(device.last_sync)
                or not 0 <= device.last_sync <= sample.observed):
            return "conflict"
    if not keys or len(keys) != group.count:
        return "incomplete"
    return ""


class Commitments:
    def __init__(self, memory, scope: Scope = Scope()):
        self.memory = memory
        self.db = memory.ucs.db
        self.scope = scope
        self.key = json.dumps(asdict(scope), sort_keys=True)
        if not memory.ucs.readonly and not getattr(memory, "_commitments_ready", False):
            self.db.executescript(SCHEMA)
            memory._commitments_ready = True

    @staticmethod
    def _unpack(r):
        return dict(json.loads(r["payload"]), id=r["id"], revision=r["revision"], thread=r["origin"],
                    state=r["state"], due=r["due"], deadline=r["deadline"])

    def get(self, gid: int) -> dict:
        row = self.db.execute("SELECT * FROM commitments WHERE id=? AND scope=?", (gid, self.key)).fetchone()
        if not row:
            raise KeyError("unknown goal")
        return self._unpack(row)

    def list(self, limit=100):
        return [self._unpack(r) for r in self.db.execute(
            """SELECT * FROM commitments WHERE scope=?
               ORDER BY state IN ('completed','expired','cancelled'),id DESC LIMIT ?""", (self.key, limit))]

    def overview(self):
        """Small scope-only summary for the Lab. Do not return names or device data."""
        stats = dict(active=0, paused=0, pending=0, alerts=0, next=None, zone=None)
        for row in self.db.execute("""SELECT state,payload,due,deadline FROM commitments WHERE scope=?
                AND state IN ('draft','clarifying','active','paused','blocked','failed')""", (self.key,)):
            state, data, due = row[0], json.loads(row[1]), row[2]
            stats["alerts"] += len(data["alerts"])
            stats[state if state in ("active", "paused") else "pending"] += 1
            if state == "active":
                if data["issue"]:
                    stats["pending"] += 1
                if due and due < row[3] and (stats["next"] is None or due < stats["next"]):
                    stats.update(next=due, zone=data["zone"])
        return stats

    def events(self, gid: int, limit=50):
        rows = self.db.execute("""SELECT seq,kind,at,data FROM commitment_events
                                  WHERE scope=? AND goal=? ORDER BY seq DESC LIMIT ?""", (self.key, gid, limit))
        return list(reversed([dict(json.loads(r[3]), seq=r[0], kind=r[1], at=r[2]) for r in rows]))

    def changes(self, gid: int, since=None, limit=50):
        """Keep routine observations out of the change feed.

        Panels read the most recent window. A conversation advances from its
        own cursor, with no skipped changes between consecutive pages.
        """
        newest = since is None
        order = "DESC" if newest else "ASC"
        rows = self.db.execute("""SELECT seq,kind,at,data FROM commitment_events
            WHERE scope=? AND goal=? AND seq>? AND kind!='observed'
            ORDER BY seq """ + order + " LIMIT ?", (self.key, gid, since or 0, limit))
        items = [dict(json.loads(row[3]), seq=row[0], kind=row[1], at=row[2]) for row in rows]
        return items[::-1] if newest else items

    def notification_cursor(self):
        return self.db.execute("SELECT COALESCE(MAX(seq),0) FROM commitment_events WHERE scope=?",
                               (self.key,)).fetchone()[0]

    def notifications(self, after, now, allowed=None):
        """Only changes in this workspace. A client may resume from its last sequence."""
        profile = self.memory.get("atlas.profile") or {}
        quiet = profile.get("quiet")
        silent = profile.get("channel") == "silent" or profile.get("interruptions") == "none"
        if quiet:
            start, end = quiet.split("-")
            local = datetime.fromtimestamp(now, zone(profile.get("zone", DEFAULT_ZONE))).strftime("%H:%M")
            silent |= start <= local < end if start <= end else local >= start or local < end
        restriction = ""
        params = [self.key, after]
        if allowed is not None:
            restriction = " AND goal IN (" + ",".join("?" for _ in allowed) + ")"
            params.extend(sorted(allowed))
        rows = self.db.execute(
            """SELECT seq,goal,kind,at,data FROM commitment_events e JOIN commitments g
               ON e.goal=g.id AND g.scope=e.scope WHERE e.scope=? AND seq>?
               AND kind IN ('alert','recovery','completed','expired','denied','unavailable','conflict',
                            'incomplete','stale','invalid')
               AND g.state!='cancelled'""" + restriction + " ORDER BY seq LIMIT 50", params)
        items = []
        for seq, gid, kind, stamp, data in rows:
            after = seq
            event = json.loads(data)
            if (not silent and not event.get("repeated")
                    and (profile.get("interruptions") != "alerts" or kind == "alert")):
                items.append(dict(event, seq=seq, goal=gid, kind=kind, time=stamp))
        return {"items": items, "cursor": after}

    def _event(self, g, key, kind, now, **data):
        self.db.execute("""INSERT INTO commitment_events(scope,goal,event_key,kind,at,data)
                           VALUES(?,?,?,?,?,?)""", (self.key, g["id"], key, kind, now, json.dumps(data)))
        self.memory.ucs.audit("planner", kind, {"id": g["id"], "revision": g["revision"]})

    def _write(self, g, before):
        if g["state"] != before and g["state"] not in TRANSITIONS.get(before, set()):
            raise ValueError("invalid transition")
        g["revision"] += 1
        keys = {"id", "state", "deadline", "due", "thread", "revision"}
        payload = {k: v for k, v in g.items() if k not in keys}
        row = self.db.execute("""UPDATE commitments SET revision=?,state=?,due=?,deadline=?,payload=?
                                 WHERE scope=? AND id=? AND revision=?""",
                              (g["revision"], g["state"], g["due"], g["deadline"], json.dumps(payload),
                               self.key, g["id"], g["revision"] - 1))
        if not row.rowcount:
            raise ValueError("revision conflict")
        if g["state"] not in OPEN:
            self.db.execute("DELETE FROM commitment_baseline WHERE scope=? AND goal=?", (self.key, g["id"]))

    @staticmethod
    def _activate(g, now, connected):
        if g["deadline"] is not None and g["deadline"] <= now:
            g.update(state="expired", due=None, reason="deadline", final={"at": now})
        elif g["intent"] == "goal":
            g.update(state="blocked", reason="no_verifier", due=g["deadline"])
        elif not connected:
            g.update(state="blocked", reason="no_connector", due=g["deadline"])
        elif not g["group"] or not g["deadline"] or not g["seconds"]:
            why = "target" if not g["group"] else "time" if not g["deadline"] else "condition"
            g.update(state="clarifying", reason=why, due=g["deadline"])
        else:
            g.update(state="active", reason="", due=now, failures=0, accept_from=now)

    def create(self, request: Request, now: float, tz: str, source="", group=None, choices=()):
        if request.scope != self.scope or request.origin != "user":
            raise PermissionError("scope mismatch")
        if request.seconds is not None and (type(request.seconds) is not int or not 1 <= request.seconds <= 31536000):
            raise ValueError("invalid condition")
        deadline = deadline_at(request.deadline, now, tz)
        record = dict(request=request.record(), intent=request.intent, target=request.entity,
                      constraints=list(dict.fromkeys(("read_only",) + request.constraints)),
                      source=source, seconds=request.seconds, zone=tz, created=now,
                      group=asdict(group) if group else None, choices=[asdict(x) for x in choices],
                      deadline=deadline, state="draft", revision=0, due=None, checked=None, valid=None,
                      issue="", failures=0, alerts={}, opened=0, recovered=0, gaps=0, final=None)
        with self.db:
            record["id"] = self.db.execute(
                "INSERT INTO commitments(scope,origin,revision,state,payload) VALUES(?,?,0,'draft','{}')",
                (self.key, request.thread)).lastrowid
            self._activate(record, now, bool(source))
            self._write(record, "draft")
            self._event(record, "created", "created", now)
        return self.get(record["id"])

    def change(self, gid, revision, action, now, source="", group=None, deadline="", seconds=None):
        g = self.get(gid)
        before = g["state"]
        if g["revision"] != revision:
            raise ValueError("revision conflict")
        if before not in OPEN:
            raise ValueError("closed goal")
        if action == "cancel":
            g.update(state="cancelled", due=None, final={"at": now}, reason="")
        elif action == "pause" and before == "active":
            g.update(state="paused", due=g["deadline"])
        elif action in ("resume", "edit", "clarify"):
            if action == "resume" and before == "active":
                return g
            if g["deadline"] and g["deadline"] <= now:
                raise ValueError("expired")
            if group:
                if g["group"] or (g["choices"] and asdict(group) not in g["choices"]):
                    raise ValueError("target changed")
                g.update(group=asdict(group), choices=[])
            if deadline:
                when = deadline_at(deadline, now, g["zone"])
                if not when:
                    raise ValueError("ambiguous deadline")
                g["deadline"] = when
            if seconds is not None:
                if type(seconds) is not int or not 1 <= seconds <= 31536000:
                    raise ValueError("invalid condition")
                g["seconds"] = seconds
            if action == "edit" and not (deadline or seconds):
                raise ValueError("missing edit")
            if not g["source"]:
                g["source"] = source
            if action == "edit" and before in ("paused", "blocked", "failed"):
                g["due"] = g["deadline"]
            elif action == "clarify" and before != "clarifying":
                raise ValueError("not awaiting clarification")
            elif action == "edit" and before == "active":
                # Edits cannot clear a run of collection failures or bypass backoff.
                g["due"] = min(g["due"], g["deadline"])
                if seconds is not None:
                    g["accept_from"] = now
            else:
                self._activate(g, now, source and source == g["source"])
        else:
            raise ValueError("invalid action")
        with self.db:
            self._write(g, before)
            self._event(g, f"revision-{g['revision']}", action, now)
        return self.get(gid)

    def due(self, now: float):
        return [self._unpack(r) for r in self.db.execute(
            "SELECT * FROM commitments WHERE scope=? AND due<=? ORDER BY due,id LIMIT 16", (self.key, now))]

    def expire(self, gid, now):
        g = self.get(gid)
        before = g["state"]
        if before not in OPEN or not g["deadline"] or now < g["deadline"]:
            return g
        covered = (before == "active" and not g["issue"] and g["valid"] is not None
                   and g["deadline"] - g["valid"] <= 300)
        g.update(state="completed" if before == "active" and g["valid"] is not None else "expired",
                 due=None, final={"at": now, "valid": g["valid"], "open": len(g["alerts"]),
                                  "coverage": "current" if covered else "incomplete",
                                  "last_issue": g["issue"], "recovered": g["recovered"], "gaps": g["gaps"]})
        with self.db:
            self._write(g, before)
            self._event(g, "final", g["state"], now, **g["final"])
        return self.get(gid)

    def observe(self, gid, revision, sample: Snapshot, now: float):
        g = self.get(gid)
        if g["state"] != "active" or revision != g["revision"]:
            return g
        if now >= g["deadline"]:
            return self.expire(gid, now)
        if not isinstance(sample, Snapshot) or not isinstance(sample.event, str) or not sample.event:
            sample = Snapshot("invalid-" + str(revision), g["group"]["key"], now, issue="invalid")
        key = "read:" + sample.event
        if self.db.execute("SELECT 1 FROM commitment_events WHERE goal=? AND event_key=?", (gid, key)).fetchone():
            return g
        issue = inspect_sample(sample, Group(**g["group"]), now, g["valid"])
        if not issue and sample.observed < g.get("accept_from", g["created"]):
            issue = "stale"
        if not issue:
            # Compare stable identities and timestamps, never display names. Keep this
            # small, replaceable baseline outside the public goal / dialogue payload.
            values = {hashlib.sha256(f"{gid}:{d.key}".encode()).hexdigest(): d.last_sync
                      for d in sample.devices}
            row = self.db.execute("SELECT readings FROM commitment_baseline WHERE scope=? AND goal=?",
                                  (self.key, gid)).fetchone()
            prior_values = json.loads(row[0]) if row else None
            if prior_values is not None and (values.keys() != prior_values.keys() or
                    any(value < prior_values[k] for k, value in values.items())):
                issue = "conflict"
        repeated = bool(issue and issue == g["issue"])
        g.update(checked=now, issue=issue)
        with self.db:
            if issue:
                g["failures"] += 1
                g["gaps"] += 1
                g["due"] = min(g["deadline"], now + 60 * 2 ** min(3, g["failures"]))
                if issue == "denied" or g["failures"] >= 4:
                    g.update(state="blocked" if issue == "denied" else "failed",
                             reason=issue, due=g["deadline"])
            else:
                self.db.execute("INSERT OR REPLACE INTO commitment_baseline(goal,scope,readings) VALUES(?,?,?)",
                                (gid, self.key, json.dumps(values)))
                g.update(valid=sample.observed, failures=0, due=min(now + 300, g["deadline"]))
                for d in sample.devices:
                    late = sample.observed - d.last_sync > g["seconds"]
                    prior = g["alerts"].get(d.key)
                    kind = None
                    if late and not prior:
                        g["opened"] += 1
                        g["alerts"][d.key] = {"label": d.label, "last_sync": d.last_sync,
                                              "limit_at": d.last_sync + g["seconds"], "since": sample.observed}
                        kind = "alert"
                    elif prior and not late and d.last_sync > prior["last_sync"]:
                        g["recovered"] += 1
                        del g["alerts"][d.key]
                        kind = "recovery"
                    if kind:
                        self._event(g, f"{kind}:{g['revision']}:{d.key}", kind, now,
                                    device=d.label, sync=d.last_sync, observed=sample.observed,
                                    source=g["source"])
            self._write(g, "active")
            self._event(g, key, issue or "observed", now,
                        observed=sample.observed if not issue else None, repeated=repeated)
        return self.get(gid)

@dataclass(frozen=True)
class Inventory:
    """Authorised, immutable view supplied by the host. No active I/O."""
    scope: Scope
    source: str = ""
    groups: Tuple[Group, ...] = ()
    samples: Tuple[Snapshot, ...] = ()
    unavailable: bool = False


def tick(book: Commitments, inventory: Inventory, now: float) -> int:
    """At most one evaluation per due goal. No spin when a snapshot is repeated."""
    if inventory.scope != book.scope:
        raise PermissionError("inventory scope")
    due = book.due(now)
    for g in due:
        if now >= g["deadline"]:
            book.expire(g["id"], now)
            continue
        if g["state"] != "active":
            continue
        key = g["group"]["key"]
        reading = None
        if g["source"] == inventory.source and Group(**g["group"]) in inventory.groups:
            reading = next((s for s in inventory.samples if s.group == key), None)
        reason = "unavailable" if inventory.unavailable or inventory.source == g["source"] else "denied"
        if reading is None:
            reading = Snapshot(f"missing-{g['revision']}", key, now, issue=reason)
        result = book.observe(g["id"], g["revision"], reading, now)
        if result["revision"] == g["revision"]:
            book.observe(g["id"], g["revision"],
                         Snapshot(f"repeat-{g['revision']}", key, now, issue="stale"), now)
    return len(due)
