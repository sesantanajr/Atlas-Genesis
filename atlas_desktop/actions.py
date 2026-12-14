"""Carry out the actions the conversation asks for, on this computer.

The dialogue core only *describes* actions (:mod:`atlas_genesis.dialogue.commands`).
This host executes the ones it knows, from fixed tables:

* ``open_app``    - a fixed list of Windows programs, started by name;
* ``open_folder`` - the user's known folders (Downloads, Documents, ...);
* ``open_url``    - an ``http``/``https`` address, only after the user confirms;
* ``sysinfo``     - memory, disk and processor figures, read only.

Nothing else runs: no shell, no arbitrary path, no command line typed by the
user. On systems other than Windows, opening things is reported as
unavailable (the conversation still works).
"""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Callable, Dict, Optional
from urllib.parse import urlsplit

# Windows programs: executable or shell URI, started without a shell.
WINDOWS_APPS: Dict[str, str] = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "explorer": "explorer.exe",
    "paint": "mspaint.exe",
    "settings": "ms-settings:",
    "taskmgr": "taskmgr.exe",
    "control": "control.exe",
    "snip": "ms-screenclip:",
    "browser": "microsoft-edge:",
}

KNOWN_FOLDERS = {"downloads": "Downloads", "documents": "Documents", "desktop": "Desktop",
                 "pictures": "Pictures", "music": "Music", "videos": "Videos", "home": ""}

TEXT = {
    "done": ("Pronto: abri {label}.", "Done: I opened {label}."),
    "unavailable": ("Abrir programas só funciona no app para Windows. Neste sistema eu apenas "
                    "descrevo a ação.",
                    "Opening programs only works in the Windows app. On this system I only "
                    "describe the action."),
    "failed": ("Não consegui abrir {label}: {err}", "I couldn't open {label}: {err}"),
    "bad_url": ("Só abro endereços http ou https.", "I only open http or https addresses."),
    "denied": ("Ação não permitida.", "Action not allowed."),
    "sysinfo": ("Memória: {mem_used} de {mem_total} em uso ({mem_pct}) · Disco {drive} livre: "
                "{disk_free} de {disk_total} · Processadores lógicos: {cpus} · Sistema: {os}",
                "Memory: {mem_used} of {mem_total} in use ({mem_pct}) · Disk {drive} free: "
                "{disk_free} of {disk_total} · Logical processors: {cpus} · System: {os}"),
}


def _t(key: str, lang: str, **kw) -> str:
    pt, en = TEXT[key]
    return (pt if lang == "pt-BR" else en).format(**kw)


def _gb(n: Optional[int]) -> str:
    return "—" if n is None else f"{n / 1024 ** 3:.1f} GB"


def memory_status():
    """(total, available) bytes of physical memory, or (None, None)."""
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            return int(st.ullTotalPhys), int(st.ullAvailPhys)
        return None, None
    try:
        info = {}
        with open("/proc/meminfo", encoding="ascii") as fh:
            for line in fh:
                k, v = line.split(":", 1)
                info[k] = int(v.split()[0]) * 1024
        return info.get("MemTotal"), info.get("MemAvailable")
    except (OSError, ValueError):
        return None, None


def system_summary(lang: str) -> dict:
    total, avail = memory_status()
    used = None if total is None or avail is None else total - avail
    drive = os.environ.get("SystemDrive", "C:") + "\\" if sys.platform == "win32" else "/"
    try:
        du = shutil.disk_usage(drive)
        disk_total, disk_free = du.total, du.free
    except OSError:
        disk_total = disk_free = None
    figures = {"mem_total": total, "mem_available": avail, "disk_total": disk_total,
               "disk_free": disk_free, "cpus": os.cpu_count(), "os": platform.platform(terse=True)}
    text = _t("sysinfo", lang, mem_used=_gb(used), mem_total=_gb(total),
              mem_pct="—" if not total or used is None else f"{100 * used / total:.0f}%",
              drive=drive.rstrip("\\"), disk_free=_gb(disk_free), disk_total=_gb(disk_total),
              cpus=os.cpu_count() or "—", os=figures["os"])
    return {"text": text, "figures": figures}


def _known_folder(key: str) -> Path:
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    if sys.platform == "win32" and key in ("downloads", "documents", "desktop", "pictures", "music", "videos"):
        try:  # follows folders redirected to OneDrive or another drive
            import ctypes.wintypes as wt
            ids = {"downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
                   "documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",
                   "desktop": "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}",
                   "pictures": "{33E28130-4E1E-4676-835A-98395C3BC3BB}",
                   "music": "{4BD8D571-6D19-48D3-BE97-422220080E43}",
                   "videos": "{18989B1D-99B5-455B-841C-AB7C74E4DDFC}"}

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]
            guid = GUID()
            ctypes.windll.ole32.CLSIDFromString(ids[key], ctypes.byref(guid))
            out = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None,
                                                         ctypes.byref(out)) == 0:
                path = Path(out.value)
                ctypes.windll.ole32.CoTaskMemFree(out)
                return path
        except (OSError, AttributeError, KeyError):
            pass
    return home / KNOWN_FOLDERS[key] if KNOWN_FOLDERS[key] else home


class HostActions:
    """Executes action descriptors. ``opener`` is injectable for tests."""

    def __init__(self, opener: Optional[Callable[[str], None]] = None, platform_name: str = sys.platform):
        self.platform = platform_name
        self.opener = opener
        self.can_open = opener is not None or platform_name == "win32"

    def _open(self, what: str) -> None:
        if self.opener is not None:
            self.opener(what)
        elif what.startswith(("http://", "https://")):
            webbrowser.open(what)
        elif what.endswith(".exe"):
            subprocess.Popen([what], close_fds=True)  # noqa: S603 - fixed table, no shell
        else:
            os.startfile(what)  # type: ignore[attr-defined]  # Windows only

    def execute(self, action: dict, lang: str = "pt-BR", confirmed: bool = False) -> dict:
        """Run one action; returns ``{"status": "done|failed|unavailable|denied", "message": ...}``."""
        kind, target = action.get("kind"), str(action.get("target") or "")
        label = action.get("label") or target
        if kind == "sysinfo":
            out = system_summary(lang)
            return {"status": "done", "message": out["text"], "figures": out["figures"]}
        if kind == "open_url":
            parts = urlsplit(target)
            if parts.scheme not in ("http", "https") or not parts.netloc:
                return {"status": "denied", "message": _t("bad_url", lang)}
            if not confirmed:
                return {"status": "needs_confirmation", "message": ""}
            what = target
        elif kind == "open_app" and target in WINDOWS_APPS:
            what = WINDOWS_APPS[target]
        elif kind == "open_folder" and target in KNOWN_FOLDERS:
            what = str(_known_folder(target))
        else:
            return {"status": "denied", "message": _t("denied", lang)}
        if not self.can_open:
            return {"status": "unavailable", "message": _t("unavailable", lang)}
        try:
            self._open(what)
        except OSError as exc:
            return {"status": "failed", "message": _t("failed", lang, label=label, err=exc.strerror or exc)}
        return {"status": "done", "message": _t("done", lang, label=label)}
