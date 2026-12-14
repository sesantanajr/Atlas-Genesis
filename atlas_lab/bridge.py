"""Optional language bridge: free conversation through a *local* model.

Atlas Genesis understands commands and learns from examples; it is not a
language model. For open-ended chat, the app can hand messages it did not
understand to a model the user already runs on this computer with Ollama
(https://ollama.com). The bridge is:

* **off by default** - the user turns it on in the conversation settings;
* **loopback only** - the address must be ``127.0.0.1``, ``::1`` or
  ``localhost``; nothing is sent to the internet;
* **advisory** - the model's text is shown, labelled with the model's name.
  It never executes anything: commands, actions and learning still go through
  the deterministic dialogue core, which the model cannot reach.

The cognitive core (``atlas_genesis``) still has no network code; this module
belongs to the app.
"""
from __future__ import annotations

import ipaddress
import json
import urllib.error
import urllib.request
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit

DEFAULT = {"enabled": False, "url": "http://127.0.0.1:11434", "model": ""}
TIMEOUT = 120
MAX_REPLY = 8_000
SYSTEM_PROMPT = {
    "pt-BR": ("Você é a voz conversacional do Atlas Genesis, um assistente local. Responda em "
              "português do Brasil, de forma breve e útil. Você não executa ações nem abre "
              "programas: se o usuário pedir algo assim, sugira o comando exato que o Atlas "
              "entende, por exemplo 'abra a calculadora', 'lembre que …', 'quanto é …' ou "
              "exemplos no formato [1, 2] -> [2, 1]. Não invente fatos sobre o usuário."),
    "en": ("You are the conversational voice of Atlas Genesis, a local assistant. Answer in "
           "English, briefly and helpfully. You do not execute actions or open programs: if "
           "the user asks for that, suggest the exact command Atlas understands, for example "
           "'open the calculator', 'remember that …', 'what is …' or examples written as "
           "[1, 2] -> [2, 1]. Do not invent facts about the user."),
}


class BridgeError(Exception):
    pass


def loopback_url(url: str) -> str:
    """Validate and normalise the bridge address; refuses anything not on this computer."""
    parts = urlsplit((url or "").strip())
    if parts.scheme != "http" or not parts.hostname:
        raise BridgeError("the address must look like http://127.0.0.1:11434")
    host = parts.hostname
    if host != "localhost":
        try:
            if not ipaddress.ip_address(host).is_loopback:
                raise BridgeError("only addresses on this computer are allowed")
        except ValueError:
            raise BridgeError("only addresses on this computer are allowed") from None
    if parts.path not in ("", "/") or parts.query or parts.fragment or parts.username:
        raise BridgeError("give only the scheme, host and port")
    netloc = f"[{host}]" if ":" in host else host
    return f"http://{netloc}:{parts.port or 11434}"


def settings_from(stored: Optional[dict]) -> dict:
    out = dict(DEFAULT)
    if isinstance(stored, dict):
        out.update({k: stored[k] for k in DEFAULT if k in stored})
    return out


def _request(url: str, path: str, payload: Optional[dict] = None, timeout: float = TIMEOUT) -> dict:
    base = loopback_url(url)
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, method="POST" if data else "GET",
                                 headers={"Content-Type": "application/json"})
    # No proxy: a loopback address must never be sent through one.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            return json.loads(resp.read(2_000_000).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise BridgeError(f"HTTP {exc.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        raise BridgeError(f"no local model at {base} ({reason})") from None


def models(url: str) -> List[str]:
    data = _request(url, "/api/tags", timeout=5)
    return sorted(m.get("name", "") for m in data.get("models", []) if m.get("name"))


def chat(settings: dict, message: str, lang: str, history: List[Dict[str, str]]) -> Tuple[str, str]:
    if not settings.get("enabled"):
        raise BridgeError("the language bridge is off")
    model = settings.get("model") or ""
    if not model:
        names = models(settings["url"])
        if not names:
            raise BridgeError("no model installed in Ollama")
        model = names[0]
    msgs = [{"role": "system", "content": SYSTEM_PROMPT.get(lang, SYSTEM_PROMPT["en"])}]
    for h in history[-8:]:
        role = "user" if h.get("role") == "user" else "assistant"
        if h.get("text"):
            msgs.append({"role": role, "content": str(h["text"])[:2_000]})
    msgs.append({"role": "user", "content": message[:4_000]})
    data = _request(settings["url"], "/api/chat",
                    {"model": model, "messages": msgs, "stream": False,
                     "options": {"temperature": 0.4}})
    text = ((data.get("message") or {}).get("content") or "").strip()
    if not text:
        raise BridgeError("the model returned an empty answer")
    return text[:MAX_REPLY], model
