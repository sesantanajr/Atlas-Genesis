"""Open the app in a window of its own.

Windows 10 and 11 ship Microsoft Edge (WebView2's browser), which can show a
page as an application window (``--app=URL``): no tabs, no address bar, its
own entry in the taskbar. The window gets a private browser profile under the
data folder, so it never mixes with the user's browsing. Chrome or Chromium
are used when Edge is missing; if neither exists, the default browser opens
the page instead.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

WINDOW_SIZE = "1280,860"


def _registry_app_path(exe: str) -> Optional[str]:
    if sys.platform != "win32":
        return None
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}") as k:
                value, _ = winreg.QueryValueEx(k, None)
                if value and Path(value).is_file():
                    return value
        except OSError:
            continue
    return None


def candidates() -> List[str]:
    """Browsers able to open an app window, best first."""
    found: List[str] = []
    if sys.platform == "win32":
        for exe in ("msedge.exe", "chrome.exe"):
            p = _registry_app_path(exe)
            if p:
                found.append(p)
        roots = [os.environ.get(v) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        for root in filter(None, roots):
            for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                p = Path(root) / rel
                if p.is_file():
                    found.append(str(p))
    else:
        for name in ("microsoft-edge", "microsoft-edge-stable", "google-chrome", "chromium",
                     "chromium-browser"):
            p = shutil.which(name)
            if p:
                found.append(p)
    out: List[str] = []
    for p in found:
        if p not in out:
            out.append(p)
    return out


def app_window_command(browser: str, url: str, profile_dir: Path) -> List[str]:
    return [browser, f"--app={url}", f"--user-data-dir={profile_dir}", "--no-first-run",
            "--no-default-browser-check", f"--window-size={WINDOW_SIZE}",
            "--disable-features=msEdgeSidebarV2,msImplicitSignin,msUndersideButton,Translate",
            "--disable-sync", "--lang=" + ("pt-BR" if _system_is_portuguese() else "en-US")]


def _system_is_portuguese() -> bool:
    if sys.platform == "win32":
        try:
            import ctypes
            return (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x16
        except (OSError, AttributeError):
            return False
    return os.environ.get("LANG", "").lower().startswith("pt")


def open_window(url: str, profile_dir: Path) -> Optional[subprocess.Popen]:
    """Start an app window; ``None`` when no suitable browser exists."""
    profile_dir.mkdir(parents=True, exist_ok=True)
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    for browser in candidates():
        try:
            return subprocess.Popen(app_window_command(browser, url, profile_dir),  # noqa: S603
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags)
        except OSError:
            continue
    return None


def message_box(title: str, text: str) -> None:
    """A blocking notice (Windows); printed elsewhere."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x40 | 0x40000)  # info, topmost
    else:
        print(f"{title}: {text}")


def confirm_update() -> bool:
    """Native confirmation, independent of content displayed in the conversation."""
    if sys.platform != "win32":
        return False
    import ctypes
    return ctypes.windll.user32.MessageBoxW(
        None,
        "Fechar o Atlas Genesis e abrir o instalador verificado?\n"
        "Salve seu trabalho em todas as janelas. O MSI não é assinado. "
        "Conclua o assistente do Windows e reabra o Atlas pelo menu Iniciar.\n\n"
        "Close Atlas Genesis and open the verified installer? "
        "Save your work in every window. The MSI is unsigned. Finish Windows Setup "
        "and reopen Atlas from the Start menu.",
        "Atlas Genesis", 0x04 | 0x30 | 0x100 | 0x40000) == 6
