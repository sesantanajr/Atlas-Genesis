"""Commands for the computer: what the dialogue layer may ask a host to do.

The cognitive core never touches the operating system. It turns a request
such as "abra a calculadora" into an *action descriptor*; a host (the Windows
app, the command line) decides whether and how to carry it out. Only the
kinds below exist, each target comes from a fixed list, and anything that
could destroy data or change the system is refused here, before any host
sees it.
"""
from __future__ import annotations

import re
from typing import Dict, Optional, Tuple

from .text import fold

OPEN_WORDS = r"(?:abra|abrir|abre|abra pra mim|inicie|iniciar|execute|rode|mostre|lance|open|launch|start|run|show me)"

# key -> (folded names, English label, Portuguese label)
APPS: Dict[str, Tuple[Tuple[str, ...], str, str]] = {
    "notepad": (("bloco de notas", "notepad", "editor de texto", "text editor"), "Notepad", "Bloco de Notas"),
    "calc": (("calculadora", "calculator", "calc"), "Calculator", "Calculadora"),
    "explorer": (("explorador de arquivos", "explorador", "gerenciador de arquivos", "file explorer",
                  "explorer", "meus arquivos", "arquivos"), "File Explorer", "Explorador de Arquivos"),
    "paint": (("paint", "mspaint"), "Paint", "Paint"),
    "settings": (("configuracoes do windows", "configuracoes", "settings", "ajustes"),
                 "Settings", "Configurações"),
    "taskmgr": (("gerenciador de tarefas", "task manager", "taskmgr"), "Task Manager",
                "Gerenciador de Tarefas"),
    "control": (("painel de controle", "control panel"), "Control Panel", "Painel de Controle"),
    "snip": (("ferramenta de captura", "captura de tela", "snipping tool", "recorte"),
             "Snipping Tool", "Ferramenta de Captura"),
    "browser": (("navegador", "browser", "edge", "internet"), "web browser", "navegador"),
}

FOLDERS: Dict[str, Tuple[Tuple[str, ...], str, str]] = {
    "downloads": (("downloads", "download", "transferencias"), "Downloads", "Downloads"),
    "documents": (("documentos", "meus documentos", "documents"), "Documents", "Documentos"),
    "desktop": (("area de trabalho", "desktop"), "Desktop", "Área de Trabalho"),
    "pictures": (("imagens", "fotos", "pictures", "photos"), "Pictures", "Imagens"),
    "music": (("musicas", "musica", "music"), "Music", "Músicas"),
    "videos": (("videos", "video"), "Videos", "Vídeos"),
    "home": (("pasta pessoal", "minha pasta", "home folder", "home"), "home folder", "pasta pessoal"),
}

PAGES: Dict[str, Tuple[str, ...]] = {
    "lab": ("laboratorio", "lab"),
    "evolution": ("evolucao", "evolution"),
    "training": ("treino", "treinamento", "training"),
    "memory": ("memoria", "memory"),
    "safety": ("seguranca", "auditoria", "safety", "audit"),
}

FORBIDDEN = re.compile(
    r"\b(deslig\w*|reinici\w*|formate|formatar|format|apag\w*|delet\w*|exclu\w*|remov\w* (?:o |os |a |as )?arquivo\w*"
    r"|desinstal\w*|instal\w*|regedit|registro do windows|shutdown|restart|reboot|uninstall|install"
    r"|erase|wipe|kill|mate o processo|encerre o processo|powershell|cmd|prompt de comando|terminal)\b")

_IMPERATIVE = re.compile(
    r"^(?:por favor,? |please,? |pode |can you |could you |voce pode |atlas,? )?"
    r"(?:deslig|reinici|format|apag|delet|exclu|remov|desinstal|instal|shutdown|restart|reboot|"
    r"uninstall|install|erase|wipe|kill|mate|encerre|abr|inicie|execut|rode|open|run|launch|start)")
_URL = re.compile(r"\b((?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,24}(?:/[^\s]*)?)", re.I)
_SYSINFO = re.compile(
    r"\b(informacoes do sistema|info do sistema|uso de memoria|memoria ram|quanta memoria|espaco em disco"
    r"|espaco livre|disco livre|bateria|system info|system information|memory usage|disk space|free space"
    r"|como esta o (?:computador|pc|sistema)|how is (?:my|the) (?:computer|pc|system))\b")


def _find(table, folded: str) -> Optional[str]:
    best, best_len = None, 0
    for key, (names, *_rest) in table.items():
        for name in names:
            if re.search(rf"\b{re.escape(name)}\b", folded) and len(name) > best_len:
                best, best_len = key, len(name)
    return best


def label(kind: str, key: str, lang: str) -> str:
    table = APPS if kind == "open_app" else FOLDERS if kind == "open_folder" else None
    if table and key in table:
        return table[key][2] if lang == "pt-BR" else table[key][1]
    return key


def parse(text: str, lang: str) -> Optional[dict]:
    """An action descriptor for a command to the computer, or ``None``.

    A refused command returns ``{"kind": "refused", ...}`` so the dialogue
    can explain why.
    """
    folded = fold(text)
    starts_open = re.match(rf"^(?:por favor,? |please,? |pode |can you |could you |voce pode |atlas,? )?{OPEN_WORDS}\b", folded)
    forbidden = FORBIDDEN.search(folded)
    if forbidden and _IMPERATIVE.match(folded):
        return {"kind": "refused", "target": forbidden.group(1), "confirm": False}
    if _SYSINFO.search(folded):
        return {"kind": "sysinfo", "target": "summary", "confirm": False}
    if not starts_open and not re.match(r"^(?:va|vai|ir|go|navegue|navigate|leve-me|take me)\b", folded):
        return None
    rest = folded[starts_open.end():] if starts_open else folded
    for page, names in PAGES.items():
        if any(re.search(rf"\b(?:pagina (?:de |do |da )?|aba (?:de |do |da )?|page )?{n}\b", rest) for n in names) \
                and re.search(r"\b(pagina|aba|page|tela|screen|laboratorio|lab|evolucao|evolution|treino|training|seguranca|safety)\b", rest):
            return {"kind": "navigate", "target": page, "confirm": False}
    folder = _find(FOLDERS, rest)
    if folder and (re.search(r"\b(pasta|folder|diretorio)\b", rest) or folder in ("downloads", "documents", "desktop", "pictures")):
        return {"kind": "open_folder", "target": folder, "confirm": False}
    app = _find(APPS, rest)
    m = _URL.search(text)
    if m and not app:
        url = m.group(1)
        if not url.lower().startswith(("http://", "https://")):
            url = "https://" + url
        return {"kind": "open_url", "target": url, "confirm": True}
    if app:
        return {"kind": "open_app", "target": app, "confirm": False}
    if folder:
        return {"kind": "open_folder", "target": folder, "confirm": False}
    if starts_open:
        return {"kind": "unknown_target", "target": rest.strip(" .!?"), "confirm": False}
    return None
