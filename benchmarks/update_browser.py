"""Exercise the Windows update UI with synthetic assets and a harmless native prompt.

Run python -m benchmarks.update_browser --channel msedge
Optional --screenshots DIR writes a clean guide illustration of the current app.
"""
import argparse
import hashlib
import io
import json
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from atlas_desktop.updater import LATEST, RELEASE, UpdateManager
from atlas_genesis import __version__
from atlas_lab.server import LabApp


def exercise(browser, folder, screenshots):
    from playwright.sync_api import expect

    payload = b"synthetic MSI for an isolated test"
    digest = hashlib.sha256(payload).hexdigest()
    tag = "v" + str(int(__version__.split(".")[0]) + 1) + ".0.0"
    prefix = RELEASE + tag + "/"
    name = "AtlasGenesis-" + tag[1:] + "-x64-pt-BR.msi"
    sums = "SHA256SUMS.txt"
    data = {"draft": False, "prerelease": False, "tag_name": tag, "assets": [
        {"name": name, "size": len(payload), "browser_download_url": prefix + name,
         "digest": "sha256:" + digest}, {"name": sums, "browser_download_url": prefix + sums}]}
    requests = []
    allow = threading.Event()
    offline = threading.Event()

    def open_asset(url):
        requests.append(url)
        if offline.is_set():
            raise TimeoutError()
        if url == LATEST:
            return io.BytesIO(json.dumps(data).encode())
        if url == prefix + sums:
            return io.BytesIO(f"{digest}  {name}".encode())
        if url == prefix + name:
            if not allow.wait(30):
                raise TimeoutError()
            return io.BytesIO(payload)
        raise AssertionError(url)

    manager = UpdateManager(folder / "updates", __version__, open_asset)
    lab = LabApp(str(folder / "qa.db"), updater=manager, autopilot=False)
    lab.start(port=0, background=True)
    errors = []
    page = browser.new_page(locale="pt-BR", viewport={"width": 1366, "height": 768})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(9500)
    try:
        page.goto(lab.url)
        entry = page.locator("#updater button")
        expect(entry).to_have_text("Verificar atualização")
        entry.focus()
        page.wait_for_timeout(2800)
        expect(entry).to_be_focused()
        assert not requests
        if screenshots:
            screenshots.mkdir(parents=True, exist_ok=True)
            page.set_viewport_size({"width": 1500, "height": 900})
            page.locator(".pick").nth(1).click()
            page.locator(".cv-sample").click()
            page.locator(".cv-controls button").click()
            expect(page.locator(".cv-chart button")).to_be_visible()
            page.locator(".cv-footer .primary").click()
            page.wait_for_timeout(800)
            page.mouse.move(0, 0)
            page.screenshot(path=str(screenshots / "studio.png"))
            page.locator(".canvas-trigger").click()
            page.set_viewport_size({"width": 1366, "height": 768})
        offline.set()
        entry.click()
        dialog = page.locator(".update-details")
        action = dialog.locator(".primary")
        expect(action).to_have_text("Tentar novamente", timeout=9000)
        expect(page.locator("dialog[open]")).not_to_contain_text("null")
        expect(dialog.locator("a")).to_have_attribute("href", "https://github.com/sesantanajr/Atlas-Genesis/releases/latest")
        offline.clear()
        action.click()
        expect(action).to_contain_text("Baixar", timeout=9000)
        assert requests[-1] == LATEST and prefix + name not in requests
        page.reload()
        expect(entry).to_contain_text("Atualizar para")
        entry.click()
        action.click()
        expect(dialog.locator("progress")).to_be_visible(timeout=9000)
        page.reload()
        expect(entry).to_contain_text("Baixando")
        entry.click()
        allow.set()
        expect(action).to_contain_text("Instalar", timeout=9000)
        expect(dialog).to_contain_text("SHA-256 verificado")
        assert requests.count(prefix + name) == 1
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        chat = page.locator("#chat-input")
        chat.fill("texto ainda não enviado")
        with patch("atlas_desktop.window.confirm_update", return_value=False) as native:
            entry.click()
            action.click()
            expect(dialog.locator("[role=alert]")).to_contain_text("Salve")
            native.assert_not_called()
            page.keyboard.press("Escape")
            chat.fill("")
            entry.click()
            action.click()
            expect(dialog.locator("[role=alert]")).to_contain_text("cancelada")
            native.assert_called_once()
            assert lab.pending_installer is None
            page.reload()
            expect(entry).to_contain_text("Instalar")
            page.locator("#prefs").get_by_text("EN", exact=True).click()
            expect(entry).to_contain_text("Install")
            page.set_viewport_size({"width": 390, "height": 844})
            page.locator("#drawer").click()
            entry.click()
            expect(action).to_be_in_viewport()
            expect(dialog).to_contain_text("SHA-256 verified")
            assert dialog.evaluate("e => e.scrollWidth <= e.clientWidth")
            native.return_value = True
            action.click()
            expect(dialog).to_contain_text("Opening setup")
            assert lab.pending_installer == manager.installer()
            # No desktop launcher is running. No file is executed.
        assert not errors, errors
        print("OK: offline, retry, focus, reload, download, drafts, native cancel/accept, PT/EN and small screen")
    finally:
        allow.set()
        page.close()
        lab.stop()


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--channel")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as engine:
        browser = engine.chromium.launch(channel=args.channel, headless=True)
        try:
            exercise(browser, Path(folder), args.screenshots)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
