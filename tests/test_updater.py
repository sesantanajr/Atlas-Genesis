"""Offline tests of release selection and update verification; no installer runs."""
import hashlib
import io
import json
import tempfile
import time
import threading
import unittest
from pathlib import Path

from atlas_desktop.updater import (
    LATEST, RELEASE, UpdateError, UpdateManager, _trusted,
    checksum_for, download_verified, release_offer,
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
                def bad(url):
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
