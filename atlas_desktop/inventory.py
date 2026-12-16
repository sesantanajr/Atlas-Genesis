"""Opt-in Windows heartbeat. No listener or remote command channel."""
from __future__ import annotations

import http.client
import json
import re
import sys
import time
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Registration:
    device: str
    endpoint: str
    owner: str
    tenant: str


def inventory(registration, now=time.time):
    if sys.platform != "win32":
        raise OSError("Windows inventory is unavailable")
    version = sys.getwindowsversion()
    return {"schema": 1, "device": registration.device, "owner": registration.owner,
            "tenant": registration.tenant, "platform": "Windows", "build": version.build,
            "observed": now()}


def publish_once(registration, token, collect=inventory, connection=http.client.HTTPSConnection):
    """Called explicitly by the enrolled device. The only response accepted is an ACK."""
    parts = urlsplit(registration.endpoint)
    if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password
            or parts.query or parts.fragment or parts.path != "/inventory" or not token
            or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", registration.device)):
        raise ValueError("invalid registration")
    state = collect(registration)
    if (state["device"], state["owner"], state["tenant"]) != (
            registration.device, registration.owner, registration.tenant):
        raise PermissionError("registration mismatch")
    payload = {k: state[k] for k in ("schema", "device", "owner", "tenant", "platform", "build", "observed")}
    conn = connection(parts.hostname, parts.port or 443, timeout=8)
    try:
        conn.request("POST", "/inventory", json.dumps(payload).encode(),
                     {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        return conn.getresponse().status == 204
    finally:
        conn.close()


def last_contact(state, now, max_age=600):
    if not state:
        return {"status": "unknown", "age_seconds": None}
    age = now - state["observed"]
    return {"status": "recent" if 0 <= age <= max_age else "stale",
            "age_seconds": age, "observed": state["observed"]}
