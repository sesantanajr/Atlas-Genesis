"""A careful HTTP client for research: public web only.

* http and https only, default ports only;
* the host must resolve to public addresses (no loopback, private, link-local,
  multicast or reserved ranges), checked again on every redirect — so a page
  cannot make Atlas reach the user's router or local services;
* robots.txt is honoured for pages;
* one request per second per site, a size limit and timeouts;
* a generic User-Agent naming the project, never the user.
"""

from __future__ import annotations

import gzip
import io
import ipaddress
import json
import re
import socket
import threading
import time
import urllib.error
import urllib.request
import urllib.robotparser
from typing import Callable, Dict, Optional, Tuple
from urllib.parse import urlencode, urlsplit

USER_AGENT = "AtlasGenesis/0.7 (research assistant; +https://github.com/sesantanajr/Atlas-Genesis)"
TEXT_TYPES = ("text/html", "application/xhtml+xml", "text/plain", "application/json")


class Blocked(Exception):
    """The URL is not allowed (scheme, port, private address or robots.txt)."""


class FetchError(Exception):
    pass


class Response:
    def __init__(self, url: str, status: int, content_type: str, body: bytes, charset: Optional[str]):
        self.url = url
        self.status = status
        self.content_type = content_type
        self.body = body
        self.charset = charset

    def text(self) -> str:
        charset = self.charset
        if not charset:
            m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", self.body[:4096], re.I)
            charset = m.group(1).decode("ascii", "ignore") if m else "utf-8"
        try:
            return self.body.decode(charset, errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.text())


def check_url(url: str, resolver: Callable = socket.getaddrinfo) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise Blocked(f"scheme {parts.scheme!r} not allowed")
    host = (parts.hostname or "").lower()
    if not host:
        raise Blocked("no host")
    try:
        port = parts.port
    except ValueError:
        raise Blocked("bad port")
    if port not in (None, 80, 443):
        raise Blocked(f"port {port} not allowed")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa")):
        raise Blocked("local host name")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        addresses = [literal]
    else:
        try:
            infos = resolver(host, port or (443 if parts.scheme == "https" else 80), 0, socket.SOCK_STREAM)
        except (socket.gaierror, UnicodeError, OSError) as exc:
            raise FetchError(f"cannot resolve {host}: {exc}")
        addresses = [ipaddress.ip_address(i[4][0].split("%", 1)[0]) for i in infos]
    if not addresses:
        raise FetchError(f"cannot resolve {host}")
    for ip in addresses:
        mapped = getattr(ip, "ipv4_mapped", None)
        check = mapped or ip
        if not check.is_global or check.is_multicast:
            raise Blocked(f"{host} resolves to a non-public address")


def _peer_address(resp):
    """The address the response really came from (best effort; None if unknown)."""
    try:
        sock = resp.fp.raw._sock
        ip = ipaddress.ip_address(sock.getpeername()[0].split("%", 1)[0])
    except Exception:          # not a plain socket (tests, other Python builds): unknown
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def _proxied(url: str) -> bool:
    """A configured proxy (HTTP_PROXY and the like) is the peer, not the site."""
    scheme = urlsplit(url).scheme
    proxies = urllib.request.getproxies()
    return bool(proxies.get(scheme)) and not urllib.request.proxy_bypass(urlsplit(url).hostname or "")


class _Redirects(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def __init__(self, resolver):
        super().__init__()
        self.resolver = resolver

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.resolver)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Fetcher:
    def __init__(self, *, user_agent: str = USER_AGENT, timeout: float = 12.0, max_bytes: int = 3_000_000,
                 min_interval: float = 1.0, resolver: Callable = socket.getaddrinfo, robots: bool = True):
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.min_interval = min_interval
        self.resolver = resolver
        self.use_robots = robots
        self._opener = urllib.request.build_opener(_Redirects(resolver))
        self._last: Dict[str, float] = {}
        self._robots: Dict[str, Tuple[float, Optional[urllib.robotparser.RobotFileParser]]] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------ basics
    def _wait_turn(self, host: str) -> None:
        with self._lock:
            now = time.monotonic()
            due = self._last.get(host, 0.0) + max(self.min_interval, 1.05 if host == "api.mwmbl.org" else 0)
            self._last[host] = max(now, due)
        if due > now:
            time.sleep(due - now)

    def get(self, url: str, *, params: Optional[dict] = None, data: Optional[dict] = None,
            accept: str = "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5", language: str = "pt-BR,pt;q=0.9,en;q=0.8",
            check_robots: bool = False) -> Response:
        if params:
            url = url + ("&" if "?" in url else "?") + urlencode(params)
        check_url(url, self.resolver)
        if check_robots and self.use_robots and not self.allowed(url):
            raise Blocked("robots.txt does not allow this page")
        host = (urlsplit(url).hostname or "").lower()
        self._wait_turn(host)
        body = urlencode(data).encode() if data else None
        req = urllib.request.Request(url, data=body, headers={
            "User-Agent": self.user_agent, "Accept": accept, "Accept-Language": language,
            "Accept-Encoding": "gzip",
            **({"Content-Type": "application/x-www-form-urlencoded"} if body else {})})
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                peer = _peer_address(resp)
                if peer is not None and not _proxied(url) and (not peer.is_global or peer.is_multicast):
                    # The name resolved to a public address when checked and to a private one
                    # when connecting (DNS rebinding): nothing is read from it.
                    raise Blocked("the connection went to a non-public address")
                ctype = resp.headers.get_content_type() or ""
                charset = resp.headers.get_content_charset()
                if ctype and not (ctype.startswith(TEXT_TYPES) or ctype.endswith("+json")):
                    raise FetchError(f"not a text page ({ctype})")
                raw = resp.read(self.max_bytes + 1)
                encoding = resp.headers.get("Content-Encoding", "").strip().lower()
                if encoding == "gzip":
                    if len(raw) > self.max_bytes:
                        raise FetchError("compressed response exceeds limit")
                    try:
                        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                            raw = stream.read(self.max_bytes + 1)
                    except (OSError, EOFError) as exc:
                        raise FetchError("malformed gzip response") from exc
                    if len(raw) > self.max_bytes:
                        raise FetchError("decompressed response exceeds limit")
                elif encoding not in ("", "identity"):
                    raise FetchError("unsupported content encoding")
                return Response(resp.geturl(), resp.status, ctype, raw[: self.max_bytes], charset)
        except Blocked:
            raise
        except urllib.error.HTTPError as exc:
            raise FetchError(f"HTTP {exc.code}")
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, Blocked):
                raise reason
            raise FetchError(str(reason)[:200])

    # ------------------------------------------------------------ robots
    def allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        base = f"{parts.scheme}://{parts.netloc}"
        with self._lock:
            cached = self._robots.get(base)
        if cached is None or time.monotonic() - cached[0] > 3600:
            parser: Optional[urllib.robotparser.RobotFileParser] = urllib.robotparser.RobotFileParser()
            try:
                resp = self.get(base + "/robots.txt", accept="text/plain,*/*;q=0.5")
                parser.parse(resp.text().splitlines())
            except (FetchError, Blocked):
                # No robots.txt (4xx) means everything is allowed (RFC 9309); an unreachable
                # robots.txt does not block a single page a person asked for.
                parser = None
            cached = (time.monotonic(), parser)
            with self._lock:
                self._robots[base] = cached
        parser = cached[1]
        return True if parser is None else parser.can_fetch(self.user_agent, url)


__all__ = ["Fetcher", "Response", "Blocked", "FetchError", "check_url", "USER_AGENT"]
