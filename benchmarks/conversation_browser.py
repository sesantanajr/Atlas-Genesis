"""Opt-in Edge regression with an isolated pre-0.9.1 transcript and invented prices."""
import argparse
import json
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation
from atlas_lab.server import LabApp
from atlas_research.catalog import extract


class Catalogue:
    def __init__(self):
        self.calls = []

    def run(self, request, progress, engines):
        self.calls.append(request["query"])
        data = [{"@type":"Product", "name":f"TV de exemplo {i} • 50 polegadas 4K "+features,
                 "offers":{"@type":"Offer","priceCurrency":"BRL","price":price,
                           "url":f"https://www.kabum.com.br/produto/{i}/simulacao"}}
                for i,(price,features) in enumerate([(1980,"Roku TV"),(2079,"QLED HDR10"),
                                                       (2199,"Google TV"),(2299,"QLED Bluetooth")],1)]
        return extract('<script type="application/ld+json">'+json.dumps(data)+'</script>'),{}


def exercise(browser, lab, fixtures, screenshot):
    page = browser.new_page(locale="pt-BR",viewport={"width":1480,"height":940})
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(lab.url)
    chat = page.locator("#chat-input")

    def ask(text):
        chat.fill(text)
        chat.press("Enter")

    page.locator(".retry-original").click()
    expect(page.locator(".rewrite-box")).to_have_value("Compare TVs 4K de 50 polegadas")
    page.locator("dialog .primary").click()
    expect(page.locator(".catalogue-consent")).to_contain_text("KaBuM!")
    assert not fixtures.calls
    ask("Até R$ 2.200")
    expect(page.locator(".catalogue-consent")).to_have_count(1)
    expect(page.locator(".msg.atlas").last).to_contain_text("2.200")
    page.locator(".catalogue-consent .primary").click()
    expect(page.locator(".price-item")).to_have_count(3)
    expect(page.locator(".tradeoff")).to_contain_text("99,00")
    if screenshot:
        page.screenshot(path=screenshot)
    page.set_viewport_size({"width":390,"height":844})
    page.get_by_text("Compare as duas primeiras",exact=True).last.click()
    panel = page.locator(".prices").last
    expect(panel.locator(".price-item")).to_have_count(2)
    assert panel.evaluate("el => el.getBoundingClientRect().top >= document.querySelector('.chat-log').getBoundingClientRect().top")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert fixtures.calls == ["tv 50 4k"]
    page.set_viewport_size({"width":1360,"height":830})
    page.locator(".edit-message").last.click()
    page.locator(".rewrite-box").fill("Escreva um e-mail pedindo orçamento para 18 cadeiras")
    page.locator("dialog .primary").click()
    expect(page.locator(".letter")).to_contain_text("18 cadeiras")
    page.get_by_text("Mais curto",exact=True).last.click()
    expect(page.locator(".letter")).to_have_count(2)
    page.keyboard.press("Control+k")
    field = page.locator(".find-chat input")
    expect(field).to_be_focused()
    field.fill("orcamento")
    expect(page.locator(".history-hit")).to_contain_text("18 cadeiras")
    expect(field).to_be_focused()
    expect(field).to_have_value("orcamento")
    field.press("Enter")
    expect(page.locator(".found-message")).to_contain_text("18 cadeiras")
    field.press("Escape")
    page.locator(".create-chat").click()
    expect(page.locator(".pick").first).to_be_visible()
    page.keyboard.press("Control+k")
    field.fill("cadeiras")
    page.locator(".history-hit").first.click()
    expect(page.locator(".found-message")).to_contain_text("18 cadeiras")
    expect(page.locator(".retry-original")).to_have_count(1)
    expect(page.locator(".price-list")).to_have_count(2)
    assert not errors, errors
    print("OK · retry, consent, price filters, narrow screen, revision, drafts and cross-chat search")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default=None)
    parser.add_argument("--screenshot", default=None)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        db = str(Path(folder)/"test.db")
        with AtlasGenesis(db) as atlas:
            conv = Conversation(atlas)
            conv.record({"role":"user","text":"Compare TVs 4K de 50 polegadas","lang":"pt-BR"})
            conv.record({"role":"atlas","text":"Não entendi esse pedido.","intent":{"name":"unknown"},"lang":"pt-BR"})
        fixtures = Catalogue()
        lab = LabApp(db,"test",autopilot=False,researcher=fixtures)
        lab.start(port=0,background=True)
        try:
            lab.research.update({"internet":"allow"})
            browser = playwright.chromium.launch(channel=args.channel,headless=True)
            try:
                exercise(browser,lab,fixtures,args.screenshot)
            finally:
                browser.close()
        finally:
            lab.stop()


if __name__ == "__main__":
    main()
