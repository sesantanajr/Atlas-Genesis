"""Capture the real offline local UI, using a fresh illustrative database."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from atlas_lab.server import LabApp
from atlas_genesis import __version__

OUT = Path("screenshots")
OUT.mkdir(exist_ok=True)
with TemporaryDirectory() as tmp:
    app = LabApp(str(Path(tmp) / "demo.db"), "test", autopilot=False)
    port = app.start("127.0.0.1", 0, background=True)
    url = f"http://127.0.0.1:{port}/"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width":1366,"height":860}, device_scale_factor=1,
                                    color_scheme="dark", locale="pt-BR")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url+"#/chat")
            page.wait_for_selector("#chat-input")
            page.get_by_role("button", name="PT", exact=True).click()
            page.wait_for_selector(".welcome-hero")
            page.wait_for_function("(version) => document.getElementById('brand-sub').textContent.includes(version)", arg=__version__)
            def snap(name):
                page.wait_for_timeout(350)
                page.screenshot(path=str(OUT / name), animations="disabled", type="jpeg", quality=75)
            snap("atlas-chat.jpg")
            page.locator("#chat-input").fill("Crie um script Python para converter CSV em JSON sem duplicatas.")
            page.locator("#chat-input").press("Enter")
            page.wait_for_selector(".msg.atlas", timeout=20000)
            page.wait_for_timeout(700)
            snap("atlas-delivery.jpg")
            page.goto(url+"#/knowledge")
            page.wait_for_selector("#page-title")
            page.wait_for_timeout(800)
            snap("atlas-knowledge.jpg")
            page.set_viewport_size({"width":390, "height":844})
            page.goto(url+"#/chat")
            page.wait_for_selector("#chat-input")
            page.wait_for_timeout(400)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), "mobile overflow"
            assert not errors, errors
            browser.close()
    finally:
        app.stop()
print("Screenshots captured and mobile overflow checked.")
