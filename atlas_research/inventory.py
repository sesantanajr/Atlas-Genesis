"""Optional operator-provisioned read sources, never imported by the engine.

The host provides delegated tokens at call time. Do not invoke network reads
from the cognitive worker. Feed its catalogue from SnapshotCache instead.
"""
from __future__ import annotations

import http.client
import json
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Tuple
from urllib.parse import urlsplit
from uuid import UUID

from atlas_genesis.commitments import Device, Group, Inventory, Scope, Snapshot


@dataclass(frozen=True)
class ReadCapability:
    name: str
    permission: str
    fields: Tuple[str, ...]
    version: int = 1
    timeout: int = 8
    page_limit: int = 25
    bytes_per_page: int = 2_000_000
    effect: str = "external_read"
    recovery: str = "mark unavailable, respect Retry-After"


INTUNE = ReadCapability("managedDevices", "DeviceManagementManagedDevices.Read.All",
                        ("azureADDeviceId", "deviceName", "lastSyncDateTime"))
MEMBERS = ReadCapability("members", "GroupMember.ReadBasic.All", ("deviceId",))
CALENDAR = ReadCapability("calendar", "Calendars.ReadBasic", ("id", "start", "end", "subject"))
GITHUB = ReadCapability("issues", "issues:read", ("number", "title", "state", "updated_at"))


class Unavailable(Exception):
    def __init__(self, reason="unavailable", retry=60):
        self.reason, self.retry = reason, retry
        super().__init__(reason)


def _get(url, token, cap):
    parts = urlsplit(url)
    conn = http.client.HTTPSConnection(parts.hostname, timeout=cap.timeout)
    try:
        path = parts.path + ("?" + parts.query if parts.query else "")
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json",
                   "User-Agent": "AtlasGenesis-read/1"}
        if cap == MEMBERS:
            headers["ConsistencyLevel"] = "eventual"
        conn.request("GET", path, headers=headers)
        r = conn.getresponse()
        if r.status in (401, 403):
            raise Unavailable("denied")
        if r.status in (429, 503):
            value = r.getheader("Retry-After") or ""
            raise Unavailable("limited", max(60, int(value)) if value.isdecimal() else 300)
        if r.status != 200:
            raise Unavailable()
        raw = r.read(cap.bytes_per_page + 1)
        if len(raw) > cap.bytes_per_page:
            raise Unavailable("incomplete")
        return json.loads(raw)
    except (ValueError, OSError, http.client.HTTPException) as exc:
        raise Unavailable() from exc
    finally:
        conn.close()


class GraphReader:
    """One approved tenant. The token callback is bound to that tenant in the host."""
    base = "https://graph.microsoft.com/v1.0"

    def __init__(self, scope: Scope, token: Callable, transport=_get, clock=time.time):
        if scope.area != "work":
            raise PermissionError("requires a dedicated work database")
        self.tenant = str(UUID(scope.tenant))
        self.scope, self.token, self.transport, self.clock = scope, token, transport, clock
        self.retry_at = 0

    def _pages(self, cap, path):
        if self.clock() < self.retry_at:
            raise Unavailable("limited", self.retry_at - self.clock())
        token = self.token(self.tenant, cap.permission)
        if not token:
            raise Unavailable("denied")
        url = self.base + path + "?$select=" + ",".join(cap.fields)
        if cap == MEMBERS:
            url += "&$count=true"
        seen = set()
        end = self.clock() + 45
        while url:
            if not isinstance(url, str) or len(url) > 8192 or url in seen:
                raise Unavailable("invalid")
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or parsed.netloc != "graph.microsoft.com"
                    or parsed.path != "/v1.0" + path or parsed.fragment):
                raise Unavailable("invalid")
            if len(seen) >= cap.page_limit or self.clock() >= end:
                raise Unavailable("incomplete")
            seen.add(url)
            try:
                data = self.transport(url, token, cap)
            except Unavailable as exc:
                self.retry_at = self.clock() + exc.retry
                raise
            if not isinstance(data, dict) or not isinstance(data.get("value"), list):
                raise Unavailable("invalid")
            for row in data["value"]:
                if not isinstance(row, dict):
                    raise Unavailable("invalid")
                yield row
            url = data.get("@odata.nextLink")

    def inventory(self, groups: Tuple[Group, ...]):
        """Intersect Intune observations with direct, authorised Entra group members."""
        samples = []
        if not groups or len(groups) > 12:
            raise ValueError("choose 1 to 12 groups")
        ids = [str(UUID(g.key)) for g in groups]
        now = self.clock()
        try:
            members = {}
            for gid in ids:
                path = f"/groups/{gid}/members/microsoft.graph.device"
                members[gid] = {str(UUID(str(row["deviceId"]))) for row in self._pages(MEMBERS, path)}
            allowed = set().union(*members.values())
            devices = {}
            if allowed:
                for row in self._pages(INTUNE, "/deviceManagement/managedDevices"):
                    key = str(row.get("azureADDeviceId", "")).lower()
                    if key not in allowed:
                        continue
                    value = datetime.fromisoformat(str(row["lastSyncDateTime"]).replace("Z", "+00:00"))
                    if key in devices or value.tzinfo is None:
                        raise Unavailable("conflict")
                    devices[key] = Device(key, str(row.get("deviceName") or key)[:100], value.timestamp())
            for group, gid in zip(groups, ids):
                rows = tuple(devices[k] for k in sorted(members[gid]) if k in devices)
                complete = len(rows) == len(members[gid]) == group.count
                samples.append(Snapshot(str(now), group.key, now, rows, "" if complete else "incomplete"))
        except (Unavailable, TypeError, ValueError, KeyError, OSError) as exc:
            issue = getattr(exc, "reason", "unavailable")
            samples = [Snapshot(str(now), group.key, now, issue=issue) for group in groups]
        return Inventory(self.scope, "Microsoft Graph · Intune", groups, tuple(samples))

    def calendar(self):
        return [{k: r.get(k) for k in CALENDAR.fields} for r in self._pages(CALENDAR, "/me/events")]


class SnapshotCache:
    """Publish immutable snapshots across the adapter / cognitive thread boundary."""
    def __init__(self, scope):
        self.current = Inventory(scope)
        self.lock = threading.Lock()

    def publish(self, inventory):
        if inventory.scope != self.current.scope:
            raise PermissionError("workspace mismatch")
        with self.lock:
            self.current = inventory

    def __call__(self, now):
        with self.lock:
            return self.current


def github_issues(repository, token, transport=_get):
    """One explicit page of issue titles and state. No write endpoint."""
    if not token or not re.fullmatch(r"[\w-]+/[a-zA-Z0-9_][\w.-]*", repository):
        raise ValueError("select a repository and credential")
    rows = transport(f"https://api.github.com/repos/{repository}/issues?per_page=50", token, GITHUB)
    if not isinstance(rows, list):
        raise Unavailable("invalid")
    return [{k: r.get(k) for k in GITHUB.fields} for r in rows if "pull_request" not in r]
