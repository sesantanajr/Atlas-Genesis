"""Opt-in browser regression. Uses temporary memory, fixtures and a simulated HTTPS proxy.

Install Playwright and the companion extra in a development environment.
Run python -m benchmarks.studio_browser --channel msedge on Windows.
"""
from __future__ import annotations

import argparse
import io
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from atlas_lab.presenter import Presenter
from atlas_lab.private import Companion
from atlas_lab.server import LabApp
from atlas_research.extract import extract_html


class Fixtures:
    def run(self, request, progress, engines):
        html = (Path(__file__).resolve().parents[1]/"tests/fixtures/docs_page.html").read_text(encoding="utf-8")
        doc = extract_html(html, "https://docs.example.com/pt-br/painel/acesso/criar-politica")
        return [dict(doc, engine="duckduckgo")], {}


def proxy(app, route):
    request = route.request
    parsed = urlsplit(request.url)
    if parsed.hostname != app.host:
        route.abort()
        return
    raw = request.post_data_buffer or b""
    env = {"HTTP_"+k.upper().replace("-", "_"):v for k, v in request.all_headers().items()}
    env.update(REMOTE_ADDR="127.0.0.1", HTTP_HOST=parsed.hostname, PATH_INFO=parsed.path,
               QUERY_STRING=parsed.query, REQUEST_METHOD=request.method, CONTENT_LENGTH=str(len(raw)),
               CONTENT_TYPE=env.get("HTTP_CONTENT_TYPE"), **{"wsgi.input":io.BytesIO(raw)})
    meta = {}
    data = b"".join(app(env, lambda status, headers: meta.update(status=int(status[:3]), headers=dict(headers))))
    route.fulfill(body=data, **meta)


def exercise(browser, lab):
    errors = []
    computer = browser.new_page(locale="pt-BR", viewport={"width":1280, "height":860})
    phone = browser.new_page(locale="pt-BR", viewport={"width":390, "height":844})
    for page in (computer, phone):
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_default_timeout(8000)
    computer.goto(lab.url)
    computer.locator(".pick").nth(1).click()
    computer.locator(".cv-sample").click()
    computer.locator(".cv-controls button").click()
    expect(computer.locator(".cv-chart .cv-row strong")).to_contain_text("Plano A")
    computer.locator(".cv-chart button").click()
    computer.locator("dialog input[type=range]").nth(1).fill("8")
    computer.locator("dialog .primary").click()
    expect(computer.locator(".cv-chart .cv-row strong")).to_contain_text("Plano B")
    computer.locator(".cv-footer .primary").click()
    expect(computer.locator(".cv-state")).to_contain_text("Salvo")
    computer.locator("textarea.cv-paper").fill("# Primeira página\nSigiloso\n---\n# Segunda página\nRevisão")
    computer.locator('.cv-tools [aria-label="Apresentar"]').click()
    expect(computer.locator(".cv-slide")).to_contain_text("Primeira página")
    remote = Companion(lab.db_path, "atlas.example.ts.net", "phone", [], presenter=lab.presenter)
    phone.route("**/*", lambda route: proxy(remote, route))
    phone.goto("https://" + remote.host + "/")
    phone.locator("[name=device]").fill("phone")
    phone.locator("[name=code]").fill(remote.pair())
    phone.locator("#connect").click()
    expect(phone.locator("#notice")).to_have_text("1 / 2")
    phone.get_by_text("Avançar", exact=True).click()
    expect(computer.locator(".cv-slide")).to_contain_text("Segunda página")
    phone.get_by_text("Voltar", exact=True).click()
    expect(computer.locator(".cv-slide")).to_contain_text("Primeira página")
    expect(phone.locator("body")).not_to_contain_text("Sigiloso")
    phone.locator("#exit").click()
    expect(phone.locator("#access")).to_be_visible()
    computer.keyboard.press("Escape")
    computer.locator(".canvas-trigger").click()
    computer.get_by_text("Ferramentas", exact=True).click()
    for i, question in enumerate(("Como criar uma política de acesso no painel exemplo?",
                                  "O que é uma política de acesso no painel exemplo?")):
        computer.locator("dialog input").nth(i).fill(question)
    computer.locator("dialog .primary").click()
    computer.locator("#chat-input").press("Enter")
    computer.locator(".consent .primary").click()
    computer.get_by_text("Abrir relatório no Canvas", exact=True).click()
    computer.locator("dialog .primary").click()
    report = computer.locator("textarea.cv-paper").input_value()
    assert "docs.example.com" in report and "## 2." in report
    computer.set_viewport_size({"width":390, "height":844})
    assert computer.evaluate("document.body.scrollWidth <= innerWidth")
    assert not errors, errors
    print("OK · matrix, version, local presentation, simulated paired remote, two web fixtures, Canvas report")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default=None)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        lab = LabApp(str(Path(folder)/"test.db"), "test", autopilot=False, researcher=Fixtures())
        lab.presenter = Presenter()
        lab.start(port=0, background=True)
        try:
            browser = playwright.chromium.launch(channel=args.channel, headless=True)
            try:
                exercise(browser, lab)
            finally:
                browser.close()
        finally:
            lab.stop()


if __name__ == "__main__":
    main()
