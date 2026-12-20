"""Text processing for the knowledge base: folding, tokens, a light stemmer,
sentences, and a small Portuguese/English glossary for cross-language search.

Everything is deterministic and table-driven, so every match can be
explained ("conformidade" matched "compliance" through the glossary).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, Iterable, List, Sequence, Tuple

_WORD = re.compile(r"[a-z0-9]+(?:[.\-+#][a-z0-9]+)*")


def fold(text: str) -> str:
    """Lower case without accents (``Configuração`` -> ``configuracao``)."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


STOPWORDS = frozenset("""
a o as os um uma uns umas de do da dos das e em no na nos nas para pra pro por pelo pela pelos pelas
com sem sob sobre ao aos à às que se ou mas mais menos muito muita muitos muitas como qual quais
quando onde quem cujo cuja isso isto aquilo esse essa este esta aquele aquela seu sua seus suas
meu minha meus minhas teu tua nosso nossa ele ela eles elas eu voce voces nos me te lhe lhes
ja nao sim tambem so ate apos entre cada todo toda todos todas outro outra outros outras
ser estar ter haver foi era sao esta estao tem ha pode podem deve devem vai vao fazer faz
the a an of to in on at for from by with without about into over under and or but not no yes
is are was were be been being do does did have has had can could should would will shall may might
this that these those it its i you he she we they me my your our their what which who whom whose
how why when where there here then than so such very also just only more most less some any each
all both either neither other others own same too out up down off again further once
""".split())

# Words that say what kind of answer is wanted, not what it is about.
GENERIC = frozenset("""
pesquise pesquisa pesquisar procure procurar busque buscar encontre investigue descubra estude estudar aprenda
aprender ensine ensinar explique explicar mostre mostrar diga dizer fale falar saber sei quero gostaria
preciso favor por gentileza ajude ajuda tutorial guia passo passos forma maneira jeito modo
research search find look learn teach explain show tell know want need please help guide step steps
way ways
""".split())

# A few hundred common IT and general terms, Portuguese -> English (folded).
# The reverse direction is derived. Users extend it by correcting the system.
GLOSSARY_PT_EN: Dict[str, str] = {
    "politica": "policy", "politicas": "policies", "conformidade": "compliance",
    "dispositivo": "device", "dispositivos": "devices", "configurar": "configure",
    "configuracao": "configuration", "configuracoes": "settings", "criar": "create",
    "excluir": "delete", "apagar": "delete", "remover": "remove", "instalar": "install",
    "instalacao": "installation", "desinstalar": "uninstall", "atualizar": "update",
    "atualizacao": "update", "atualizacoes": "updates", "usuario": "user", "usuarios": "users",
    "grupo": "group", "grupos": "groups", "aplicativo": "app", "aplicativos": "apps",
    "senha": "password", "seguranca": "security", "rede": "network", "registro": "enrollment",
    "registrar": "enroll", "atribuir": "assign", "atribuicao": "assignment", "perfil": "profile",
    "perfis": "profiles", "regra": "rule", "regras": "rules", "acesso": "access",
    "condicional": "conditional", "criptografia": "encryption", "permissao": "permission",
    "permissoes": "permissions", "licenca": "license", "licencas": "licenses", "requisito": "requirement",
    "requisitos": "requirements", "relatorio": "report", "relatorios": "reports", "monitorar": "monitor",
    "gerenciar": "manage", "gerenciamento": "management", "implantar": "deploy", "implantacao": "deployment",
    "ativar": "enable", "habilitar": "enable", "desativar": "disable", "desabilitar": "disable",
    "arquivo": "file", "arquivos": "files", "pasta": "folder", "pastas": "folders", "servidor": "server",
    "nuvem": "cloud", "conta": "account", "contas": "accounts", "computador": "computer",
    "impressora": "printer", "certificado": "certificate", "certificados": "certificates",
    "remediacao": "remediation", "remediacoes": "remediations", "manutencao": "maintenance",
    "script": "script", "erro": "error", "erros": "errors", "falha": "failure", "corrigir": "fix",
    "solucao": "solution", "problema": "problem", "diferenca": "difference", "exemplo": "example",
    "nao": "non", "conforme": "compliant", "acao": "action", "acoes": "actions", "agendar": "schedule",
    "tarefa": "task", "backup": "backup", "restaurar": "restore", "banco": "database", "dados": "data",
    "linguagem": "language", "programacao": "programming", "funcao": "function", "classe": "class",
    "biblioteca": "library", "tela": "screen", "janela": "window", "teclado": "keyboard",
    "memoria": "memory", "disco": "disk", "desempenho": "performance", "lento": "slow",
    "inicializacao": "startup", "inicializar": "boot", "reiniciar": "restart", "desligar": "shutdown",
    "navegador": "browser", "pagina": "page", "site": "website", "nome": "name", "dominio": "domain",
    "gestao": "management", "auditoria": "audit", "privacidade": "privacy", "chave": "key",
    "assinatura": "subscription", "inquilino": "tenant", "locatario": "tenant", "portal": "portal",
    "centro": "center", "administracao": "admin", "administrador": "administrator", "painel": "dashboard",
    "conexao": "connection", "conectar": "connect", "sincronizar": "sync", "sincronizacao": "sync",
    "verificar": "check", "validar": "validate", "testar": "test", "teste": "test",
    "versao": "version", "sistema": "system", "operacional": "operating", "celular": "phone",
    "aprendizado": "learning", "maquina": "machine", "inteligencia": "intelligence", "artificial": "artificial",
}
GLOSSARY_EN_PT: Dict[str, str] = {}
for _pt, _en in GLOSSARY_PT_EN.items():
    GLOSSARY_EN_PT.setdefault(_en, _pt)

_SUFFIXES = sorted("""
amentos imentos amento imento acoes icoes acao icao adores adoras ador adora mente idades idade
ismos ismo istas ista avel ivel ando endo indo ados adas idos idas ado ada ido ida
ations ation ments ment ings ing ies ied ed es s ar er ir as os a e o
""".split(), key=len, reverse=True)


def stem(word: str) -> str:
    """A light, language-agnostic suffix stripper (Portuguese and English).
    Conservative: a stem keeps at least four letters."""
    w = word
    if len(w) <= 4 or not w.isalpha():
        return w
    for suf in _SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def words(text: str) -> List[str]:
    """Folded word tokens (keeps ``windows10``, ``c#``, ``v2.1``)."""
    return _WORD.findall(fold(text))


def content_words(text: str) -> List[str]:
    return [w for w in words(text) if w not in STOPWORDS and (len(w) > 1 or w.isdigit())]


def terms(text: str) -> List[str]:
    """Index terms: content words, stemmed."""
    return [stem(w) for w in content_words(text)]


def expand(query_words: Sequence[str]) -> List[Tuple[str, float]]:
    """Stemmed query terms with weights, plus glossary translations (0.7)."""
    out: Dict[str, float] = {}
    for w in query_words:
        s = stem(w)
        out[s] = max(out.get(s, 0.0), 0.5 if w in GENERIC else 1.0)
        for other in (GLOSSARY_PT_EN.get(w), GLOSSARY_EN_PT.get(w)):
            if other:
                for part in other.split():
                    so = stem(part)
                    out[so] = max(out.get(so, 0.0), 0.7 * (0.5 if w in GENERIC else 1.0))
    return sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))


_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý0-9“\"(])")


def sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    parts = _SENT.split(text)
    return [p.strip() for p in parts if len(p.strip()) > 1]


def clip(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    space = cut.rfind(" ")
    if space > limit * 0.6:
        cut = cut[:space]
    return cut.rstrip(" ,;:") + "…"


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    a, b = set(a), set(b)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def topic_key(text: str) -> str:
    """A canonical key for "what this is about": sorted distinct stems of the
    content words, without the words that only say what kind of answer is wanted."""
    stems = sorted({stem(w) for w in content_words(text) if w not in GENERIC})
    return " ".join(stems[:16])


__all__ = ["fold", "stem", "words", "content_words", "terms", "expand", "sentences", "clip",
           "jaccard", "topic_key", "STOPWORDS", "GENERIC", "GLOSSARY_PT_EN", "GLOSSARY_EN_PT"]
