"""Pequena avaliação funcional em português. Rode com python -m benchmarks.conversation_examples."""
import csv
from pathlib import Path
import sys
from atlas_genesis import AtlasGenesis,__version__
from atlas_genesis.dialogue import Conversation
from atlas_research.policy import load_policy

# Casos usados nos ajustes posteriores à 0.9.1. A verificação não usa internet. Para pesquisa, o resultado esperado é o encaminhamento,
# com os critérios preservados. Não conta como acerto a resposta final de uma página externa.
cenarios=[
("Conversa","Oi, como vai?","greet",""),
("Conversa","Boa noite Atlas! Tudo certo?","greet",""),
("Conversa","O que você consegue fazer?","help",""),
("Conversa","Consegue me dar uma mão?","clarify",""),
("Conversa","Bom dia!|Qual foi minha última mensagem?","recall","bom dia"),
("Conversa","Como posso usar o Atlas?","help",""),
("Preços","Queria achar uma TV 4K de 50 polegadas em promoção.","shop","tv 50 4k"),
("Preços","Alguma sugestão de smart TV 55” UHD?","shop","tv 55 4k"),
("Preços","Pode cotar um SSD de 1 TB?","shop","ssd 1tb"),
("Preços","Me ajude a escolher um notebook de 16 GB até 4 mil.","shop","notebook 16gb"),
("Preços","Estou procurando um monitor de 27 polegadas e 144 Hz.","shop","monitor 27 144hz"),
("Preços","Quero uma TV de 43 polegadas.|E se for de 55, 4K?","shop","tv 55 4k"),
("Preços","Tem algum celular em oferta com 256 GB?","shop","smartphone 256gb"),
("Preços","Um monitor de vinte e sete polegadas por até mil reais","shop","monitor 27"),
("Pesquisa","Pesquise os motores de 3 cilindros.","research","motor"),
("Pesquisa","Como funciona a transmissão de um carro de 6 marchas?","research","marcha"),
("Pesquisa","Pesquise sobre o ano de 1918 no Brasil","research","1918"),
("Pesquisa","Quais eram as principais fontes de energia em 1990?","research","energia"),
("Pesquisa","Pesquise as cidades mais visitadas.|E em 2024?","research","2024"),
("Pesquisa","Encontre informações sobre as Olimpíadas de 2016","research","2016"),
("Escrita","Por favor, escreva uma mensagem de agradecimento pela entrega.","draft","pela entrega"),
("Escrita","Pode escrever um e-mail solicitando cotação para 4 monitores?","draft","4 monitores"),
("Escrita","Redija um e-mail sobre a reunião de amanhã.|Mais amigável","draft","oi, tudo bem"),
("Escrita","Precisava de um e-mail para agradecer pela visita.","draft","pela visita"),
("Escrita","Escreva uma mensagem marcando uma reunião para sexta.|Mais formal","draft","prezados"),
("Escrita","Crie um e-mail para remarcar a reunião para amanhã às 14h.","draft","14h"),
("Local","A 5x R$ 130 + frete R$ 20\nB R$ 660","studio","10,00"),
("Local","Alfa R$ 1.658,99\nBeta R$ 1.659,01","studio","0,02"),
("Local","A R$ 50\nB R$ 49\nC R$ 49","studio","empate"),
("Local","Quanto é 15 vezes 7?","math","105"),
("Privacidade","Não pesquise na internet. Quanto custa uma TV de 55?","offline",""),
("Privacidade","Procure offline os preços de notebook de 8 GB.","offline",""),
("Privacidade","Sem internet, explique como funciona o GPS.","offline",""),
("Privacidade","Me ajude a escrever uma mensagem sem pesquisar.","offline",""),
("Revisão","Analise: Hoje a inscrição custa 45 reais. A inscrição custa R$ 60 hoje.","studio","↔"),
("Revisão","Analise: A mesa da sala pesa 1,5 kg. A mesa da sala pesa 1500 g.","same",""),
("Revisão","Analise: A filial 11 abriu 15 vagas. A filial 12 abriu 14 vagas.","same",""),
("Revisão","Analise: O conselho aceitou a emenda. A emenda foi recusada pelo conselho.","studio","↔"),
("Revisão","Analise: A mala pesa dois quilos. O peso da mala é de 3 kg.","studio","↔"),
("Revisão","Analise: A previsão é de 100 visitantes. Esperamos 80 pessoas.","studio","↔"),
]
def check():
    rows=[]
    for group,pattern,expected,fragment in cenarios:
        with AtlasGenesis(":memory:") as a:
            a.route_policy=load_policy()
            c=Conversation(a)
            c.internet='ask'
            for step in pattern.split('|'):
                res=c.handle(step,"pt-BR")
            name=res['intent']['name']
            action=(res.get("actions") or [{}])[0]
            if expected=='offline':
                ok=not res.get("actions")
            elif expected=='same':
                ok=name=='studio' and "↔" not in res["text"] and not res.get("actions")
            elif expected in ('shop','research'):
                ok=action.get("kind")=="research" and bool(action.get("shopping"))==(expected=='shop') and fragment in action.get("query","").lower()
            else:
                ok=name==expected and fragment in res["text"].lower() and not res.get("actions")
            if not ok: print(group,pattern,'=>',name,action.get("query",""),res["text"][:64])
            rows.append((group,pattern.replace('|',' → '),expected,fragment or '—','Passou' if ok else 'Rever',name,action.get('query','')))
    print(__version__,sum(row[4]=='Passou' for row in rows),'/',len(rows))
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['Área','Mensagem ou sequência','Critério','Trecho esperado','Resultado','Intenção','Termos para consulta'])
            writer.writerows(rows)
    if not all(row[4]=='Passou' for row in rows):
        raise SystemExit(1)


if __name__=="__main__": check()
