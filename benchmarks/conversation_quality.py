"""Regression set collected after 0.9.0. Used during tuning, not a blind score."""
import csv
import sys
from pathlib import Path
from types import SimpleNamespace
from atlas_genesis.dialogue import studio
from atlas_research.policy import load_policy

# Pares criados depois do fechamento da revisão 0425836. Um alerta significa que
# as duas afirmações merecem comparação. Nenhuma delas ganha presunção de verdade.
cases = [
    ("total de despesas",1,"O conserto custa R$ 280,00.","O custo do conserto é de R$ 310,00."),
    ("horário",1,"A biblioteca abre às 7 horas.","A biblioteca abre às 9 horas."),
    ("disponibilidade",1,"A biblioteca está indisponível.","A biblioteca está disponível."),
    ("duração",1,"A aula dura 75 min.","A duração da aula é de 1 hora."),
    ("massa",1,"O envelope pesa 500 g.","O peso do envelope é de 0,8 kg."),
    ("trajeto",1,"O trecho mede 1,6 km.","O trecho mede 1850 metros."),
    ("negação",1,"O relatório foi entregue.","O relatório não foi entregue."),
    ("lugares",1,"O auditório comporta 310 visitantes.","A capacidade do auditório é de 290 visitantes."),
    ("número por extenso",1,"Foram reservadas doze mesas.","Foram reservadas 17 mesas."),
    ("sujeito na voz passiva",1,"O comitê aceitou a proposta.","A proposta foi recusada pelo comitê."),
    ("unidade escrita de outra forma",1,"A inscrição custa R$ 55.","A inscrição custa 75 reais."),
    ("mudança de ordem",1,"A filial recebeu 21 caixas ontem.","Ontem a filial recebeu 33 caixas."),
    ("percentual equivalente",0,"A taxa é 3,8%.","A taxa é 3,80%."),
    ("medidas equivalentes",0,"A trilha mede 3,4 km.","A trilha mede 3400 metros."),
    ("horas equivalentes",0,"O evento dura 180 minutos.","A duração do evento é de 3 horas."),
    ("contexto anual",0,"Em 2025 foram comprados 12 livros.","Em 2026 foram comprados 18 livros."),
    ("filiais distintas",0,"A agência leste está aberta.","A agência oeste está fechada."),
    ("itens distintos",0,"O produto 12 custa 5 reais.","O produto 18 custa 5 reais."),
    ("anos ao fim da frase",0,"O setor vendeu 20 peças em 2023.","O setor vendeu 22 peças em 2024."),
    ("pergunta",0,"O parque está fechado?","O parque está aberto."),
    ("mesma condição",0,"A antena está ligada.","A antena está ligada."),
    ("turnos",0,"De dia há 14 ônibus.","À noite há 9 ônibus."),
    ("ordens distintas",0,"O lote verde pesa 380 g.","O lote azul pesa 510 g."),
    ("estimativas independentes",0,"A primeira estimativa foi 2,2 kg.","A segunda estimativa foi 2,5 kg."),
]


def main():
    policy=load_policy()
    brain=SimpleNamespace(policy=policy,profile=lambda: {})
    counts=[0,0,0,0]
    cites=0
    summary=[]
    for label,expected,a,b in cases:
        result=studio.execute(brain,'review',a+'\n---\n'+b)
        found=any('↔' in line for line in result.get('alerts',[]))
        cites+=int(found and a+' [1.1]' in result['text'] and b+' [2.1]' in result['text'])
        counts[2*expected+int(found)]+=1
        if bool(expected)!=found:
            print("falso alerta" if found else "sem alerta",label)
        summary.append((label,a,b,'sim' if expected else 'não','sim' if found else 'não'))
    tn,fp,fn,tp=counts
    print(result['engine'],'TP',tp,'FP',fp,'TN',tn,'FN',fn,'citações',cites)
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('x',encoding='utf-8-sig',newline='') as out:
            w=csv.writer(out,delimiter=';')
            w.writerow(['Caso','Trecho A','Trecho B','Alerta esperado','Alerta recebido'])
            w.writerows(summary)

    if fp or fn or cites != tp:
        raise SystemExit(1)


if __name__=='__main__':
    main()
