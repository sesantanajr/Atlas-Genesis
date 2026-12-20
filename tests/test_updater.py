"""Offline tests of release selection and update verification; no installer runs."""
import hashlib
import io
import json
import runpy
import tempfile
import time
import threading
import unittest
from pathlib import Path

from atlas_desktop.updater import (
    LATEST, MANIFEST, RELEASE, UpdateError, UpdateManager, _trusted,
    check_release, checksum_for, download_verified, release_offer,
)

PAYLOAD = b"example installer fixture"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()
NAME = "AtlasGenesis-0.8.0-x64-pt-BR.msi"
PREFIX = RELEASE + "v0.8.0/"


def release():
    return {
        "draft": False, "prerelease": False, "tag_name": "v0.8.0",
        "assets": [{"name": NAME, "size": len(PAYLOAD), "browser_download_url": PREFIX + NAME,
                    "digest": "sha256:" + DIGEST},
                   {"name": "SHA256SUMS.txt", "browser_download_url": PREFIX + "SHA256SUMS.txt"}],
    }


def opener(url):
    if url == LATEST:
        return io.BytesIO(json.dumps(release()).encode())
    if url == PREFIX + "SHA256SUMS.txt":
        return io.BytesIO(f"{DIGEST}  {NAME}\n".encode())
    if url == PREFIX + NAME:
        return io.BytesIO(PAYLOAD)
    raise AssertionError(url)


class UpdaterTests(unittest.TestCase):
    def test_exact_stable_asset_and_version(self):
        data = release()
        self.assertEqual(release_offer(data, "0.7.2", "pt-BR")["name"], NAME)
        self.assertIsNone(release_offer(data, "0.8.0", "pt-BR"))
        self.assertIsNone(release_offer(data, "1.0.0", "pt-BR"))
        data["prerelease"] = True
        self.assertIsNone(release_offer(data, "0.7.2", "pt-BR"))

    def test_noncanonical_asset_and_network(self):
        data = release()
        data["assets"][0]["browser_download_url"] = "https://evil.example/" + NAME
        with self.assertRaises(UpdateError):
            release_offer(data, "0.7.2", "pt-BR")
        for url in ["http://github.com/", "https://github.com.evil.example/",
                    "https://user@github.com/", "https://127.0.0.1/"]:
            self.assertFalse(_trusted(url))
        self.assertTrue(_trusted("https://release-assets.githubusercontent.com/file"))

    def test_duplicate_checksum_is_rejected(self):
        line = f"{DIGEST}  {NAME}\n"
        with self.assertRaises(UpdateError):
            checksum_for(line + line, NAME)
        with self.assertRaises(UpdateError):
            checksum_for(line, "wrong.msi")

    def test_verified_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            offer = release_offer(release(), "0.7.2", "pt-BR")
            path, digest = download_verified(offer, tmp, opener)
            self.assertEqual(path.read_bytes(), PAYLOAD)
            self.assertEqual(digest, DIGEST)
            self.assertEqual(path.suffix, ".msi")
            self.assertFalse(list(Path(tmp).glob("*.part")))

    def test_tampered_and_oversized_download_removed(self):
        for wrong in [b"x" * len(PAYLOAD), PAYLOAD + b"x", PAYLOAD[:-1]]:
            with tempfile.TemporaryDirectory() as tmp:
                def bad(url, offset=0):
                    return io.BytesIO(wrong) if url == PREFIX + NAME else opener(url)
                with self.assertRaises(UpdateError):
                    download_verified(release_offer(release(), "0.7.2", "pt-BR"), tmp, bad)
                self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_disagreement_with_github_digest_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            offer = release_offer(release(), "0.7.2", "pt-BR")
            offer["digest"] = "0" * 64
            with self.assertRaises(UpdateError):
                download_verified(offer, tmp, opener)

    def test_api_lag_or_outage_uses_published_release(self):
        for mode in ("lag", "network", "invalid"):
            with self.subTest(mode=mode):
                def source(url):
                    if url == MANIFEST:
                        return opener(LATEST)
                    self.assertEqual(url, LATEST)
                    if mode == "network":
                        raise TimeoutError()
                    if mode == "invalid":
                        return io.BytesIO(b"not JSON")
                    return io.BytesIO(json.dumps(release()).replace("0.8.0", "0.7.2").encode())
                offer, version, channel = check_release("0.7.2", "pt-BR", source)
                self.assertEqual((version, channel, offer["name"]), ("0.8.0", "release", NAME))

    def test_current_outdated_and_unavailable_are_distinct(self):
        def source(url):
            return opener(LATEST)
        self.assertEqual(check_release("0.8.0", "pt-BR", source), (None, "0.8.0", "release"))
        with self.assertRaisesRegex(UpdateError, "stale"):
            check_release("0.8.1", "pt-BR", source)

        def offline(url):
            raise TimeoutError()
        with self.assertRaisesRegex(UpdateError, "network"):
            check_release("0.8.0", "pt-BR", offline)

        def missing_digest(url):
            if url == LATEST:
                raise TimeoutError()
            raw = release()
            del raw["assets"][0]["digest"]
            return io.BytesIO(json.dumps(raw).encode())
        with self.assertRaisesRegex(UpdateError, "metadata"):
            check_release("0.7.2", "pt-BR", missing_digest)

        def cached_only(url):
            if url == MANIFEST:
                raise TimeoutError()
            return opener(url)
        with self.assertRaisesRegex(UpdateError, "metadata"):
            check_release("0.8.0", "pt-BR", cached_only)

    def test_release_manifest_matches_both_official_installers(self):
        script = Path(__file__).resolve().parents[1] / "packaging/windows/release_manifest.py"
        create = runpy.run_path(str(script))["create"]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            names = [NAME, NAME.replace("pt-BR", "en-US")]
            for name in names:
                (folder / name).write_bytes(PAYLOAD)
            (folder / "SHA256SUMS.txt").write_text("".join(f"{DIGEST}  {n}\n" for n in names))
            manifest = create(folder, "v0.8.0")
            for lang, name in zip(["pt-BR", "en-US"], names):
                self.assertEqual(release_offer(manifest, "0.7.2", lang)["name"], name)
            (folder / names[-1]).write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                create(folder, "v0.8.0")

    def test_resume_short_download_or_restart_if_range_ignored(self):
        for mode in ("resume", "restart", "bad-range"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                requests = []

                def source(url, offset=0):
                    if url != PREFIX + NAME:
                        return opener(url)
                    requests.append(offset)
                    if offset == 0:
                        return io.BytesIO(PAYLOAD[:7])
                    if mode == "restart":
                        return io.BytesIO(PAYLOAD)
                    resp = io.BytesIO(PAYLOAD[offset:])
                    resp.status = 206
                    start = offset if mode == "resume" else 0
                    resp.headers = {"Content-Range": f"bytes {start}-{len(PAYLOAD)-1}/{len(PAYLOAD)}"}
                    return resp
                offer = release_offer(release(), "0.7.2", "pt-BR")
                if mode == "bad-range":
                    with self.assertRaises(UpdateError):
                        download_verified(offer, tmp, source)
                    self.assertEqual(list(Path(tmp).iterdir()), [])
                else:
                    result, digest = download_verified(offer, tmp, source)
                    self.assertEqual((result.read_bytes(), digest), (PAYLOAD, DIGEST))
                self.assertEqual(requests, [0, 7])

    def test_only_running_version_can_confirm_installation(self):
        for version, outcome in (("0.7.2", "interrupted"), ("0.8.0", "updated")):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                m = UpdateManager(tmp, "0.7.2", opener)
                m.check("pt-BR")
                self.wait(m, "available")
                m.download()
                self.wait(m, "ready")
                self.assertFalse(m.receipt.exists())
                self.assertEqual(m.handoff(), m.installer())
                restarted = UpdateManager(tmp, version, opener)
                self.assertEqual(restarted.snapshot()["state"], outcome)
                with self.assertRaises(UpdateError):
                    restarted.installer()
                self.assertFalse(m.receipt.exists())
                self.assertEqual(UpdateManager(tmp, version).snapshot()["state"], "idle")

    def test_download_reserves_state_atomically(self):
        release_download = threading.Event()
        def blocked(url):
            if url == PREFIX + NAME:
                release_download.wait(3)
            return opener(url)
        with tempfile.TemporaryDirectory() as tmp:
            m = UpdateManager(tmp, "0.7.2", blocked)
            m.check("pt-BR")
            self.wait(m, "available")
            m.download()
            try:
                with self.assertRaises(UpdateError):
                    m.download()
                with self.assertRaises(UpdateError):
                    m.check("pt-BR")
            finally:
                release_download.set()
            self.wait(m, "ready")
            self.assertEqual(len(list(Path(tmp).glob("*.msi"))), 1)

    def wait(self, m, target):
        for _ in range(300):
            if m.snapshot()["state"] == target:
                return
            time.sleep(.01)
        self.fail(m.snapshot())

    def test_recheck_discards_only_own_staged_installer(self):
        with tempfile.TemporaryDirectory() as tmp:
            unrelated = Path(tmp) / "manual.msi"
            unrelated.write_bytes(b"keep")
            m = UpdateManager(tmp, "0.7.2", opener)
            m.check("pt-BR")
            self.wait(m, "available")
            m.download()
            self.wait(m, "ready")
            path = m.installer()
            m.check("pt-BR")
            self.wait(m, "available")
            self.assertFalse(path.exists())
            self.assertEqual(unrelated.read_bytes(), b"keep")

    def test_missing_verified_installer_is_update_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = UpdateManager(tmp, "0.7.2", opener)
            m.check("pt-BR")
            self.wait(m, "available")
            m.download()
            self.wait(m, "ready")
            m.installer().unlink()
            with self.assertRaises(UpdateError):
                m.installer()

    def test_manager_explicit_check_download_and_recheck(self):
        def wait(m, target):
            for _ in range(300):
                if m.snapshot()["state"] == target:
                    return
                time.sleep(.01)
            self.fail(m.snapshot())
        with tempfile.TemporaryDirectory() as tmp:
            m = UpdateManager(tmp, "0.7.2", opener)
            with self.assertRaises(UpdateError):
                m.download()
            m.check("pt-BR")
            wait(m, "available")
            m.download()
            wait(m, "ready")
            p = m.installer()
            self.assertEqual(p.read_bytes(), PAYLOAD)
            p.write_bytes(b"tampered")
            with self.assertRaises(UpdateError):
                m.installer()


if __name__ == "__main__":
    unittest.main()
