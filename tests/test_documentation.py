"""Offline checks for the release guides and the two GitHub documentation surfaces."""

import os
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

from atlas_genesis import __version__ as VERSION


ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/sesantanajr/Atlas-Genesis"
WIKI = REPO + "/wiki/"
RAW = "https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/"
DOWNLOAD = REPO + "/releases/download/v" + VERSION + "/"
INSTALLERS = [f"AtlasGenesis-{VERSION}-x64-{lang}.msi" for lang in ("pt-BR", "en-US")]
GUIDES = (
    "README.md", "README.pt-BR.md", "docs/windows-app.md", "docs/memoria-adaptativa.md",
    "wiki/Home.md", "wiki/Home-pt-BR.md", "wiki/Windows-App.md",
)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def documents():
    yield from ROOT.glob("*.md")
    for folder in ("docs", "wiki", "research", "experiments"):
        yield from (ROOT / folder).rglob("*.md")


def targets(markdown):
    """Inline links, reference definitions and embedded asset paths outside code blocks."""
    prose = re.sub(r"^```.*?^```[^\n]*", "", markdown, flags=re.M | re.S)
    yield from re.findall(r"\]\(([^\s)]+)", prose)
    yield from re.findall(r"^\[[^\]\n]+\]:\s+(\S+)", prose, re.M)
    yield from re.findall(r'(?:href|src|srcset)="([^"]+)"', prose)


class DocumentationTests(unittest.TestCase):
    def test_release_and_downloads(self):
        self.assertIn(f'version = "{VERSION}"', read("pyproject.toml").splitlines())
        self.assertEqual(VERSION, re.search(r"^## \[(\d+\.\d+\.\d+)\]", read("CHANGELOG.md"), re.M)[1])
        for path in GUIDES:
            with self.subTest(path=path):
                body = read(path)
                self.assertIn(VERSION, next(line for line in body.splitlines() if line.startswith("# ")))
                for name in INSTALLERS + ["SHA256SUMS.txt"]:
                    self.assertIn(DOWNLOAD + name, body)
        for path in ("wiki/_Sidebar.md", "wiki/_Footer.md", "wiki/FAQ.md"):
            self.assertIn(REPO + "/releases/tag/v" + VERSION, read(path), path)
        for path in ("wiki/Biblioteca-pt-BR.md", "wiki/Offline-Library.md", "wiki/Files-in-chat.md",
                     "wiki/Arquivos-no-chat.md", "docs/offline-library.md"):
            self.assertIn(VERSION, read(path), path)
        for path in list((ROOT / "wiki").glob("*.md")) + [ROOT / p for p in GUIDES]:
            for link in targets(read(path)):
                if link.startswith(REPO + "/releases/download/"):
                    self.assertIn(link, [DOWNLOAD + n for n in INSTALLERS + ["SHA256SUMS.txt"]], path)

    def test_visible_download_labels(self):
        for lang in ("en", "pt-BR"):
            badge = ET.parse(ROOT / "docs" / "assets" / f"download-msi-{lang}.svg")
            visible = " ".join(node.text or "" for node in badge.iter("{http://www.w3.org/2000/svg}text"))
            self.assertIn("MSI " + VERSION, visible)
            size = re.search(r"\b[0-9]+ MB\b", visible)[0]
            for path in GUIDES:
                self.assertIn(size, read(path), path)

    def test_current_release_surfaces(self):
        screenshot = "atlas-" + VERSION.replace(".", "") + "-studio.png"
        for path in ("README.md", "README.pt-BR.md", "wiki/Home.md", "wiki/Home-pt-BR.md"):
            body = read(path)
            top = body.split("![Atlas Genesis]", 1)[0]
            self.assertIn("# Atlas Genesis " + VERSION, top, path)
            self.assertIn(REPO + "/releases/latest", top, path)
            for name in INSTALLERS:
                self.assertIn(DOWNLOAD + name, top, path)
            self.assertIn(WIKI + "Windows-App", top, path)
            self.assertEqual(re.findall(r"atlas-\d+-[a-z]+\.(?:png|jpg)", body), [screenshot], path)
        for path in ("ROADMAP.md", "wiki/Roadmap.md"):
            self.assertIn(REPO + "/releases/tag/v" + VERSION, read(path), path)
        self.assertIn("CACHE_PREFIX + '" + VERSION + "'", read("atlas_lab/static/sw.js"))
        self.assertIn(f'version = "{VERSION}"', read("native/Cargo.toml").splitlines())
        self.assertIn("/static/updater.js", read("atlas_lab/static/sw.js"))

    def test_repository_links(self):
        checked = set()
        for page in documents():
            for link in targets(read(page)):
                dest = unquote(link.split("#")[0].split("?")[0])
                if not dest:
                    continue
                if dest.startswith(WIKI):
                    local = ROOT / "wiki" / (dest[len(WIKI):] + ".md")
                elif dest.startswith((REPO + "/blob/main/", REPO + "/tree/main/", REPO + "/raw/main/")):
                    local = ROOT / dest.split("/main/", 1)[1]
                elif dest.startswith(RAW):
                    local = ROOT / dest[len(RAW):]
                elif urlsplit(dest).scheme:
                    continue
                else:
                    local = page.parent / dest
                if local in checked:
                    continue
                checked.add(local)
                with self.subTest(page=str(page.relative_to(ROOT)), link=link):
                    self.assertTrue(local.resolve().is_relative_to(ROOT))
                    self.assertTrue(local.exists(), f"Missing target {local}")

    def test_wiki_navigation(self):
        menu = set(targets(read("wiki/_Sidebar.md")))
        for page in (ROOT / "wiki").glob("*.md"):
            if not page.name.startswith("_"):
                self.assertIn(WIKI + page.stem, menu, page.name)

    def test_wiki_publication(self):
        """Compare an independent checkout only when explicitly supplied."""
        checkout = os.environ.get("ATLAS_WIKI_DIR")
        if not checkout:
            self.skipTest("Set ATLAS_WIKI_DIR to compare a separate Wiki checkout")
        published = Path(checkout).resolve()
        source = ROOT / "wiki"
        self.assertNotEqual(source, published)
        self.assertTrue(published.is_dir(), str(published))
        expected = {p.name for p in source.glob("*.md")}
        actual = {p.name for p in published.glob("*.md")}
        self.assertEqual(expected, actual)
        for name in sorted(expected):
            with self.subTest(page=name):
                self.assertEqual(read(source / name), read(published / name))
