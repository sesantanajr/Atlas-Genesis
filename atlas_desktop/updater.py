"""Opt-in Windows release updater; no arbitrary URL, shell or silent install."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

REPO = "sesantanajr/Atlas-Genesis"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASE = f"https://github.com/{REPO}/releases/download/"
MAX_MSI = 2 * 1024**3
CHUNK = 1024 * 1024
VERSION = re.compile(r"v?(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


class UpdateError(Exception):
    pass


def version_tuple(value):
    match = VERSION.fullmatch(str(value))
    if not match:
        raise UpdateError("Not a stable three-part version")
    return tuple(int(x) for x in match.groups())


def _trusted(url):
    p = urlsplit(url)
    return (p.scheme == "https" and p.netloc.lower() in {
        "api.github.com", "github.com", "release-assets.githubusercontent.com",
        "objects.githubusercontent.com"
    })


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _trusted(newurl):
            raise UpdateError("Blocked release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url):
    if not _trusted(url):
        raise UpdateError("Untrusted release host")
    request = urllib.request.Request(url, headers={
        "User-Agent": "AtlasGenesis-Windows-Updater",
        "Accept": "application/json" if url == LATEST else "application/octet-stream",
        "Accept-Encoding": "identity",
    })
    return urllib.request.build_opener(_Redirects()).open(request, timeout=25)


def read_small(url, opener=_open, limit=2_000_000):
    with opener(url) as resp:
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise UpdateError("Release metadata exceeds limit")
    return data


def release_offer(data, installed, language):
    """Accept only the official stable release, matching version and asset path."""
    tag = data.get("tag_name")
    if data.get("draft") is not False or data.get("prerelease") is not False:
        return None
    v = version_tuple(tag)
    if v <= version_tuple(installed):
        return None
    version = ".".join(map(str, v))
    if tag != "v" + version:
        raise UpdateError("Unexpected release tag")
    locale = "pt-BR" if language == "pt-BR" else "en-US"
    name = f"AtlasGenesis-{version}-x64-{locale}.msi"
    assets = data.get("assets") or []
    prefix = RELEASE + tag + "/"

    def find(filename):
        matches = [a for a in assets if a.get("name") == filename]
        if len(matches) != 1:
            raise UpdateError(f"Missing or duplicate release asset: {filename}")
        a = matches[0]
        if a.get("browser_download_url") != prefix + filename:
            raise UpdateError("Unexpected release asset URL")
        return a

    msi = find(name)
    find("SHA256SUMS.txt")
    size = msi.get("size")
    if type(size) is not int or not 0 < size <= MAX_MSI:
        raise UpdateError("Unexpected installer size")
    digest = msi.get("digest")
    if digest is not None and (not isinstance(digest, str) or
                               not digest.startswith("sha256:") or not SHA256.fullmatch(digest[7:])):
        raise UpdateError("Unexpected published digest")
    return {"version": version, "name": name, "size": size, "url": prefix + name,
            "checksums": prefix + "SHA256SUMS.txt", "digest": digest[7:] if digest else None}


def checksum_for(text, filename):
    matches = []
    for line in text.splitlines():
        match = re.fullmatch(r"([a-fA-F0-9]{64}) [ *](.+)", line)
        if match and match.group(2) == filename:
            matches.append(match.group(1).lower())
    if len(matches) != 1:
        raise UpdateError("Missing or duplicate installer checksum")
    return matches[0]


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for data in iter(lambda: fh.read(CHUNK), b""):
            h.update(data)
    return h.hexdigest()


def download_verified(offer, folder, opener=_open, progress=lambda n: None):
    expected = checksum_for(read_small(offer["checksums"], opener, 65536).decode("utf-8-sig"),
                            offer["name"])
    if offer.get("digest") and expected != offer["digest"]:
        raise UpdateError("GitHub digest and published checksum disagree")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # New private staging file, never reuse a partial or overwrite an installer.
    fd, tmp_name = tempfile.mkstemp(prefix="atlas-update-", suffix=".part", dir=folder)
    tmp = Path(tmp_name)
    h, count = hashlib.sha256(), 0
    try:
        with os.fdopen(fd, "wb") as out, opener(offer["url"]) as resp:
            while True:
                data = resp.read(CHUNK)
                if not data:
                    break
                count += len(data)
                if count > offer["size"] or count > MAX_MSI:
                    raise UpdateError("Download exceeds advertised size")
                out.write(data)
                h.update(data)
                progress(count)
        if count != offer["size"] or h.hexdigest() != expected:
            raise UpdateError("Installer size or SHA-256 mismatch")
        dest = tmp.with_suffix(".msi")
        tmp.rename(dest)
        try:
            if sys.platform == "win32":
                # Preserve Windows internet-zone warnings; never unblock or bypass them.
                Path(str(dest) + ":Zone.Identifier").write_text(
                    "[ZoneTransfer]\r\nZoneId=3\r\n", encoding="ascii")
        except OSError:
            dest.unlink(missing_ok=True)
            raise UpdateError("Could not mark downloaded installer as internet-origin")
        return dest, expected
    finally:
        tmp.unlink(missing_ok=True)


class UpdateManager:
    """One background operation, with explicit user action for each network step."""
    def __init__(self, folder, installed, opener=_open):
        self.folder = Path(folder)
        self.installed = installed
        self.opener = opener
        self.lock = threading.Lock()
        self.state = {"state": "idle", "installed": installed}
        self.offer = None
        self.staged = None

    def snapshot(self):
        with self.lock:
            return dict(self.state)

    def _set(self, **changes):
        with self.lock:
            self.state.update(changes)

    def _start(self, target, state, *, required=None):
        with self.lock:
            if self.state["state"] in ("checking", "downloading"):
                raise UpdateError("Update already running")
            if required is not None and self.state["state"] != required:
                raise UpdateError("Check for an available update first")
            self.state = {"state": state, "installed": self.installed}
        def run():
            try:
                target()
            except Exception as exc:
                self._set(state="error", error=str(exc)[:240])
        threading.Thread(target=run, daemon=True, name="atlas-updater").start()
        return self.snapshot()

    def check(self, language):
        def work():
            # Remove only the installer staged by this manager, never unrelated files.
            if self.staged:
                self.staged[0].unlink(missing_ok=True)
            self.offer = None
            self.staged = None
            data = json.loads(read_small(LATEST, self.opener))
            self.offer = release_offer(data, self.installed, language)
            if self.offer:
                self._set(state="available", version=self.offer["version"], size=self.offer["size"])
            else:
                self._set(state="current")
        return self._start(work, "checking")

    def download(self):
        def work():
            # _start reserves the available state before this thread runs.
            offer = dict(self.offer)
            self._set(version=offer["version"], size=offer["size"], downloaded=0)
            self.staged = download_verified(offer, self.folder, self.opener,
                                            lambda n: self._set(downloaded=n))
            self._set(state="ready", version=offer["version"], verified=True)
        return self._start(work, "downloading", required="available")

    def installer(self):
        with self.lock:
            if self.state["state"] != "ready" or not self.staged:
                raise UpdateError("No verified update ready")
            path, expected = self.staged
            try:
                actual = file_digest(path)
            except OSError as exc:
                raise UpdateError("Verified installer is no longer accessible") from exc
            if actual != expected:
                raise UpdateError("Installer changed since verification")
            return path
