"""Small, inspectable pt-BR challenge set. Illustrative, not a held-out accuracy estimate."""
from types import SimpleNamespace

from atlas_genesis.dialogue import studio
from atlas_research.policy import load_policy

# True asks for a lead worth checking, not a judgment about which source is true.
PAIRS = [
    ("preço", True, "O piloto custa 120 reais.", "O piloto custa 150 reais."),
    ("negação", True, "A bomba está funcionando.", "A bomba não está funcionando."),
    ("prazo", True, "A obra leva 9 dias.", "A obra leva 7 dias."),
    ("decimal", True, "A taxa é 4,2%.", "A taxa é 4,5%."),
    ("data de entrega", True, "A entrega ocorre em 2027.", "A entrega ocorre em 2028."),
    ("moeda", True, "O item custa R$ 1.300,00.", "O item custa R$ 900,00."),
    ("duração", True, "A viagem dura 2 horas.", "A viagem dura 90 minutos."),
    ("massa", True, "O pacote pesa 1,5 kg.", "O pacote pesa 1200 g."),
    ("distância", True, "O percurso tem 8 km.", "O percurso tem 700 m."),
    ("paráfrase", True, "A sala comporta 40 pessoas.", "A capacidade da sala é de 50 pessoas."),
    ("antônimos", True, "A loja está aberta.", "A loja está fechada."),
    ("repetição", False, "O piloto custa 150 reais.", "O piloto custa 150 reais."),
    ("precisão", False, "A taxa é 4,2%.", "A taxa é 4,20%."),
    ("milhares", False, "O item custa R$ 1.300,00.", "O item custa R$ 1300."),
    ("duração equivalente", False, "A viagem dura 2 horas.", "A viagem dura 120 minutos."),
    ("massa equivalente", False, "O pacote pesa 1,5 kg.", "O pacote pesa 1500 g."),
    ("distância equivalente", False, "O percurso tem 8 km.", "O percurso tem 8000 m."),
    ("períodos", False, "Em 2022 o preço foi 90 reais.", "Em 2023 o preço foi 120 reais."),
    ("objetos", False, "A peça azul custa 10 reais.", "A peça verde custa 30 reais."),
    ("regiões", False, "No Norte foram 30 votos.", "No Sul foram 50 votos."),
]
# Focus, source and whether the source is on-topic.
FOCUS = [
    ("fotossíntese", "A fotossíntese depende da luz.", True),
    ("café", "O cultivo de café exige cuidado.", True),
    ("produção de energia", "A produção de energia solar cresceu.", True),
    ("IA", "O sistema de IA funciona localmente.", True),
    ("xilofone", "A previsão indica que vai chover.", False),
    ("IA", "A economia cresceu.", False),
    ("mar", "Uma porta de mármore.", False),
    ("café", "O barco já chegou.", False),
]


def main():
    brain = SimpleNamespace(policy=load_policy(), profile=lambda: {})
    tp = fp = fn = tn = cited = 0
    for name, expected, a, b in PAIRS:
        r = studio.execute(brain, "review", a+"\n---\n"+b)
        found = any("↔" in s for s in r.get("alerts", ()))
        if found and expected:
            tp += 1
        elif found:
            fp += 1
        elif expected:
            fn += 1
        else:
            tn += 1
        if found:
            cited += int(f"{a} [1.1]" in r["output"] and f"{b} [2.1]" in r["output"])
        if found != expected:
            print("Alerta indevido" if found else "Divergência sem alerta", name)
    print(f"Alertas úteis {tp}, indevidos {fp}, ausentes {fn}, pares sem alerta esperado {tn}")
    print(f"Alertas com os dois trechos literais citados {cited}/{tp+fp}")
    hits = 0
    for query, source, expected in FOCUS:
        found = bool(studio.execute(brain, "review", source, query)["output"])
        hits += int(found == expected)
        if found != expected:
            print("Falha de foco", query, source)
    print(f"Seleção ou abstenção conforme o esperado {hits}/{len(FOCUS)}")


if __name__ == "__main__":
    main()
