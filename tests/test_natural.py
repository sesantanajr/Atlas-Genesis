"""Conversation tests with local offer fixtures and no live shopping."""
import json
import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from atlas_genesis.core.atlas import AtlasGenesis
from atlas_genesis.dialogue import Conversation, shopping, studio
from atlas_genesis.reasoning.studio import portable
from atlas_lab.service import ChatHost, op_chat, op_new_chat
from atlas_research import catalog
from atlas_research.net import Blocked
from atlas_research.policy import load_policy


def product(sku=1, name="TV 50 polegadas UHD", **changes):
    offer = {"@type":"Offer","priceCurrency":"BRL","price":1800.09,
             "url":f"https://www.kabum.com.br/produto/{sku}/teste",
             "availability":"https://schema.org/InStock"}
    return {"@type":"Product", "name":name, "offers":dict(offer,**changes)}


def html(*products):
    return '<script type="application/ld+json">'+json.dumps(
        {"itemListElement":[{"item":p} for p in products]})+"</script>"


ITEMS = catalog.extract(html(
    product(1,"Smart TV 50 pol 4K QLED TCL",price="2089.09"),
    product(2,"TV 50 polegadas UHD LG",price=2000),
    product(3,"Suporte para TV 50 polegadas 4K",price=90),
    product(4,"TV 55 polegadas 4K",price=1000),
    product(5,"TV 50 polegadas HD",price=1200),
    product(6,'TV 50" 4K Samsung',price=2090)))
QUESTION = "Quero pesquisar os principais modelos de TVs 4K de 50 polegadas com bom custo-benefício"


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.now = 1700000000
        self.app = AtlasGenesis(":memory:")
        self.addCleanup(self.app.close)
        self.app.route_policy = load_policy()
        self.c = Conversation(self.app, clock=lambda:self.now)
        self.c.internet = "ask"

    def ask(self, text):
        return self.c.handle(text,"pt-BR")

    def request(self, text=QUESTION):
        r = self.ask(text)
        self.assertEqual(r["intent"]["name"],"research",text)
        return r["actions"][0]

    def test_conversation_including_numbers_and_typography(self):
        for q in (QUESTION, 'Pesquise TV de 50” 4K', 'me indica uma smart tv 50 4k?',
                  'Procure uma televisão 4k de 50 polegadas', 'Qual TV UHD de 50 pol vale a pena?'):
            task = self.request(q)
            self.assertEqual(task["shopping"]["slug"],"tv-50-4k",q)
        for q in ("Pesquise sobre o Windows 11", "Quais são as novidades do Python 3.14?",
                  "Preciso que pesquise sobre motores de 4 tempos"):
            self.assertNotIn("shopping",self.request(q))
        follow = self.request("E no Brasil?")
        self.assertIn("brasil",follow["query"].lower())
        self.assertIn("motor",follow["query"].lower())

    def test_confine_catalogue_to_shopping(self):
        for q in ("Como configurar minha TV 4K?", "Minha TV de 50 polegadas não liga.",
                  "Quero um suporte para TV 4K", "O que é uma TV 4K?", "Como limpar o teclado?",
                  "Qual a diferença entre TV 4K e Full HD?", "Explique o funcionamento de um SSD 512 GB"):
            self.assertIsNone(shopping.handle(self.c,q,"pt-BR"),q)

    def test_actual_filters_and_continuation(self):
        reply = self.c.study(ITEMS,self.request())
        card = reply["comparison"]
        self.assertEqual([i["cents"] for i in card["items"]],[200000,208909,209000])
        self.assertIn("89,09",card["pick"])
        self.assertIn("QLED",card["pick"])
        self.assertEqual(len(self.ask("Compare as duas primeiras")["comparison"]["items"]),2)
        self.assertEqual(len(self.ask("E até R$ 2.050?")["comparison"]["items"]),1)
        self.assertIn("50,00",self.ask("Quanto sobra?")["text"])
        self.assertIn("acima",self.ask("E até R$ 1.999,99?")["text"])
        self.assertEqual(len(self.ask("Sem limite de preço")["comparison"]["items"]),3)
        self.assertEqual(len(self.ask("Só da LG")["comparison"]["items"]),1)
        self.assertEqual(len(self.ask("Qualquer marca")["comparison"]["items"]),3)
        self.assertEqual(self.request("E de 55?")["query"],"tv 55 4k")

    def test_follow_up_expiration_refresh_and_isolation(self):
        self.c.study(ITEMS,self.request())
        other = Conversation(self.app,thread=op_new_chat(self.app,None)["thread"])
        self.assertNotIn("comparison",other.handle("A mais barata?","pt-BR"))
        self.request("Atualize os preços")
        self.now += 901
        self.request("A mais barata?")
        self.assertNotIn("shopping",self.request("Qual é a capital da França?"))
        self.assertNotIn("comparison",self.ask("A mais barata?"))

    def test_use_case_requires_evidence(self):
        rows = ITEMS + catalog.extract(html(product(9,"TV 50 pol 4K 120 Hz VRR",price=2100)))
        self.c.study(rows,self.request())
        self.assertIn("120 Hz",self.ask("E para jogar?")["comparison"]["pick"])
        self.assertIn("dados suficientes",self.ask("E para ver filmes?")["comparison"]["pick"])
        self.assertNotIn("comparison",self.ask("Qual a capital do Japão?"))

    def test_delayed_or_cleared_chat(self):
        request = self.request()
        self.request("E de 55?")
        self.assertTrue(self.c.study(ITEMS,request)["delayed"])
        self.assertNotIn("comparison",self.c.history()[-1])
        request = self.request()
        self.c.clear_history()
        self.c.study(ITEMS,request)
        self.assertFalse(self.c.history())
        self.assertFalse(getattr(self.app,"_offer_cache",{}))

    def test_approval_each_time_even_when_web_allowed(self):
        provider = Mock()
        provider.mode.return_value = "allow"
        host = ChatHost(research=provider)
        reply = op_chat(self.app,None,host,"Procure notebook 16 GB até R$ 3 mil","pt-BR")
        task = reply["actions"][0]
        self.assertEqual(task["status"],"consent")
        request = host.take(task["token"],"main")["requests"][0]
        self.assertEqual(request["query"],"notebook 16gb")
        self.assertEqual(request["shopping"]["limit"],300000)
        self.assertIsNone(host.take(task["token"],"main"))
        provider.start_many.assert_not_called()
        self.assertNotIn("token",self.c.history()[-1]["actions"][0])

    def test_offline_no_prices_and_no_fake_result(self):
        self.c.internet = "deny"
        r = self.ask(QUESTION)
        self.assertFalse(r["actions"])
        self.assertIn("desligada",r["text"])
        self.c.internet = "allow"
        for q in ("Pesquise preços de TV sem internet","Explique energia solar sem usar a internet",
                  "Não pesquise modelos de celular","Sem pesquisar, o que é uma galáxia?"):
            self.assertFalse(self.ask(q)["actions"],q)
        self.assertNotIn("comparison",self.c.study([],self.request()))
        self.assertNotIn("Traceback",self.c.research_failed(self.request(),"Traceback")["text"])

    def test_quotes_installments_shipping_ties_and_invalid(self):
        r = self.ask("Loja A 10x de R$ 99,90 + R$ 35 de frete\nLoja B R$ 1.000,01")
        self.assertIn("Loja B sai mais barato",r["text"])
        self.assertIn("33,99",r["text"])
        self.assertIn("1.034,00",r["text"])
        self.assertFalse(r["actions"])
        self.assertIn("empate",self.ask("A R$ 500; B 2x R$ 250")["text"])
        for text in ("A R$ 0","A R$ 123,456","A 0x R$ 1","A 121x R$ 1","A R$ 10 + frete"):
            self.assertEqual(self.ask(text+"\nB R$ 250")["intent"]["name"],"clarify",text)

    def test_drafting_and_revisions(self):
        r = self.ask("Preciso que você escreva um e-mail pedindo orçamento para 20 notebooks")
        self.assertIn("20 notebooks",r["text"])
        self.assertIn("Prezados",self.ask("Mais formal")["text"])
        self.assertIn("Oi,",self.ask("Mais amigável")["text"])
        self.assertLess(len(self.ask("Mais curto")["text"]),len(r["text"]))
        self.assertFalse(self.ask("Envie uma mensagem de agradecimento pela ajuda")["actions"])
        self.assertIn("assunto",self.ask("Escreva uma mensagem")["text"])
        self.assertIn("reunião",self.ask("Remarcar a reunião para quarta-feira")["text"])
        self.assertIn("quarta",self.ask("Qual foi a minha última pergunta?")["text"])
        self.assertIn("Olá",self.ask("Olá Atlas, tudo bem?")["text"])
        self.assertNotIn("20 notebooks",self.ask("Mais formal")["text"])

    def test_additional_claims(self):
        def diff(a,b):
            return any("↔" in warning for warning in studio.execute(self.c.brain,"review",a+"\n---\n"+b)["alerts"])
        self.assertTrue(diff("A diretoria aprovou o orçamento.","O orçamento foi rejeitado pela diretoria."))
        self.assertTrue(diff("Hoje a equipe enviou três cartas.","A equipe enviou 6 cartas hoje."))
        self.assertTrue(diff("O item 42 custa R$20.","O item 42 custa 21 reais."))
        self.assertFalse(diff("O item 1 custa R$55.","O item 2 custa 67 reais."))
        self.assertFalse(diff("O comitê recusou o anexo.","O anexo foi aceito pelo conselho."))
        self.assertFalse(diff("A equipe enviou 8 cartas em maio.","A equipe enviou 6 cartas em junho."))
        self.assertFalse(diff("O curso custa R$ 1.200,00.","O preço do curso é 1200 reais."))

    def test_help_and_drafts_never_trigger_external_search(self):
        for q in ("Você pode me dar uma força?", "Consegue me dar uma mão?", "Me dá uma ajuda?"):
            self.assertEqual(self.ask(q)["intent"]["name"],"clarify")
        for q in ("Como posso usar o Atlas?", "Como usar este aplicativo?", "Como eu uso o Atlas Genesis?"):
            self.assertEqual(self.ask(q)["intent"]["name"],"help")
        draft = self.ask("Precisava de um e-mail para agradecer pela visita.")
        self.assertIn("pela visita", draft["text"])
        self.assertFalse(draft["actions"])
        self.assertIn("2016", self.request("Encontre informações sobre os jogos de 2016")["query"])

    def test_spelled_measurements_preserve_both_filters(self):
        for q,query,limit in (
                ("Um monitor de vinte e sete polegadas por até mil reais","monitor 27",100000),
                ("Procure uma TV de cinquenta e cinco polegadas por até três mil reais","tv 55",300000),
                ("Quero TV de sessenta e cinco polegadas até 4 mil reais","tv 65",400000),
                ("Um notebook com dezesseis GB até dois mil","notebook 16gb",200000)):
            task = self.request(q)
            self.assertEqual((task["query"],task["shopping"]["limit"]),(query,limit),q)

    def test_estimated_headcounts_do_not_collapse_regions_or_dates(self):
        for other,alert in (("Esperamos 80 pessoas.", True),("Prevemos 80 participantes.", True),
                            ("Esperamos 100 visitantes.",False),("Esperamos 80 pessoas em Lima.",False),
                            ("Hoje esperamos 80 visitantes.",False),("Esperamos 80 encomendas.",False)):
            result = self.ask("Analise: A previsão é de 100 visitantes. "+other)
            self.assertEqual("↔" in result["text"],alert,other)


class CatalogTests(unittest.TestCase):
    def test_extract_only_available_valid_and_distinct(self):
        raw = html(product(),product(),product(2,availability="OutOfStock"),product(3,price="0"),
                   product(4,url="https://example.org/produto/4"),product(5,priceCurrency="USD"),
                   product(6,name="<script>"),product(7,name="\udfff"),product(8,price=-30),
                   product(9,url="https://www.kabum.com.br@evil.invalid/produto/9"),
                   product(10,price="1e6"),product(11,price="1.111"))
        rows = catalog.extract('<script type="application/ld+json">{</script>'+raw)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["cents"],180009)

    def test_bounded_fetch_uses_only_slug_and_robots(self):
        dest = "https://www.kabum.com.br/busca/tv-50-4k"
        fetcher = Mock()
        fetcher.get.return_value = SimpleNamespace(url=dest,text=lambda:html(product()))
        task = {"shopping":{"slug":"tv-50-4k","limit":175000},"question":"private data"}
        self.assertTrue(catalog.search(fetcher,task,Mock())[0])
        fetcher.get.assert_called_once_with(dest,check_robots=True)
        fetcher.get.side_effect = Blocked()
        self.assertEqual(catalog.search(fetcher,task,Mock())[1]["catalogue"],"unavailable")
        with self.assertRaises(ValueError):
            catalog.search(fetcher,{"shopping":{"slug":"../profile"}},Mock())

    def test_native_price_parity(self):
        run = getattr(load_policy(),"studio",portable)
        randomizer = random.Random(91)
        for n in range(1,61):
            values = [(randomizer.randint(1,500000),randomizer.randint(1,36),randomizer.randint(0,15000))
                      for _ in range(n)]
            raw = "\n".join(f"{a},{b},{c}" for a,b,c in values)
            result = run(4,raw)
            self.assertEqual(result,portable(4,raw))
            self.assertEqual(result[1::3], sorted(a*b+c for a,b,c in values))
        for raw in ("100,2,-1","4294967295,2,0","1,121,0","1,2,3,4","1,1,1\n"*61):
            for impl in (portable,run):
                with self.assertRaises(ValueError):
                    impl(4,raw)
