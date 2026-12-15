"""Local, printable file builders. No execution, downloads or page-provided code."""
from __future__ import annotations

import html
import re

from ..knowledge.textproc import fold


def artifact(name, content):
    return {"name": name, "content": content.strip() + "\n"}


# ASCII is deliberate. Windows PowerShell reads these UTF-8 files even without a BOM.
_WIN11 = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop
    if ($os.ProductType -ne 1 -or [int]$os.BuildNumber -lt 22000 -or $os.Version -notlike '10.*') {
        Write-Output 'Not applicable: expected a Windows 11 client.'
        exit 0
    }
    if (-not [Environment]::Is64BitProcess) {
        throw 'Select 64-bit PowerShell for this package.'
    }
    $status = Repair-WindowsImage -Online -CheckHealth -NoRestart -ErrorAction Stop
    switch ([string]$status.ImageHealthState) {
        'Healthy' { Write-Output 'No component store corruption flagged.'; exit 0 }
        'Repairable' {
"""
_END = r"""
        }
        default { throw 'Image not repairable or state unknown. Review the DISM log manually.' }
    }
}
catch {
    Write-Output ('Manual review required: ' + $_.Exception.Message.Substring(0, [Math]::Min(320, $_.Exception.Message.Length)))
    exit 2
}
"""
_DETECT = r"""
            Write-Output 'Component store flagged as repairable.'
            exit 1
"""
_REPAIR = r"""
            $repair = Repair-WindowsImage -Online -RestoreHealth -NoRestart -ErrorAction Stop
            $after = Repair-WindowsImage -Online -CheckHealth -NoRestart -ErrorAction Stop
            if ([string]$after.ImageHealthState -ne 'Healthy') {
                throw 'Repair not confirmed. Review the DISM log.'
            }
            Write-Output ('Component store healthy. Restart required: ' + [bool]$repair.RestartNeeded)
            exit 0
"""


def intune_files(deep=False):
    header = _WIN11.replace("-CheckHealth", "-ScanHealth") if deep else _WIN11
    return [artifact("Detect-Windows11.ps1", header.rstrip() + _DETECT.rstrip() + _END),
            artifact("Remediate-Windows11.ps1", _WIN11.rstrip() + _REPAIR.rstrip() + _END)]


def inventory(csv):
    script = r"""
$ErrorActionPreference = 'Stop'
$os = Get-CimInstance -ClassName Win32_OperatingSystem
$disks = Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType=3'
$report = foreach ($disk in $disks) {
    [pscustomobject]@{
        Device = $env:COMPUTERNAME
        OS = $os.Caption
        Build = $os.BuildNumber
        Drive = $disk.DeviceID
        SizeGiB = [math]::Round($disk.Size / 1GB, 2)
        FreeGiB = [math]::Round($disk.FreeSpace / 1GB, 2)
    }
}
"""
    script += ("$report | Export-Csv -Path '.\\inventory.csv' -Encoding UTF8 -NoTypeInformation -NoClobber\n"
               if csv else "$report | Format-Table -AutoSize\n")
    return [artifact("Inventory.ps1", script)]


def csv_tool(reverse, delimiter, unique):
    """Build a conversion pipeline with input checks and exclusive output creation."""
    source = '''"""Convert a table. Example: python convert.py input.EXT output.TARGET"""
import argparse
import csv
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
with args.source.open("r", encoding="utf-8-sig", newline="") as stream:
'''
    if reverse:
        source += '''    rows = json.load(stream)
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) and r for r in rows):
        parser.error("Expected a non-empty array of records")
    columns = list(dict.fromkeys(k for r in rows for k in r))
    if any(isinstance(v, (list, dict)) for r in rows for v in r.values()):
        parser.error("Expected a flat table")
'''
    else:
        source += '''    reader = csv.DictReader(stream, delimiter=DELIM)
    columns = reader.fieldnames or []
    if not columns or not all(columns) or len(columns) != len(set(columns)):
        parser.error("Missing or duplicate column names")
    rows = list(reader)
    if any(None in r or None in r.values() for r in rows):
        parser.error("Inconsistent column count")
'''
    if unique:
        source += '''rows = list({json.dumps(r, sort_keys=True): r for r in rows}.values())
'''
    source += '''with args.destination.open("x", encoding="utf-8", newline="") as stream:
'''
    if reverse:
        source += '''    writer = csv.DictWriter(stream, fieldnames=columns, delimiter=DELIM)
    writer.writeheader()
    writer.writerows(rows)
'''
    else:
        source += '''    json.dump(rows, stream, ensure_ascii=False, indent=2, allow_nan=False)
'''
    source = source.replace("DELIM", repr(delimiter))
    source = source.replace("EXT", "json" if reverse else "csv").replace("TARGET", "csv" if reverse else "json")
    return [artifact("convert.py", source + 'print(len(rows), "records written")')]


def text_tool(js):
    if js:
        return [artifact("words.js", r"""
// node words.js input.txt
const fs = require('node:fs');
const text = fs.readFileSync(process.argv[2], 'utf8').normalize('NFC');
const words = text.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
const counts = new Map();
for (const w of words) counts.set(w, (counts.get(w) || 0) + 1);
console.log({ total: words.length, distinct: counts.size });
console.table([...counts].sort((a, b) => b[1] - a[1]).slice(0, 10));
""")]
    return [artifact("words.py", r"""
# python words.py input.txt
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
words = re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold())
counts = Counter(words)
print(len(words), "words,", len(counts), "distinct")
for word, count in counts.most_common(10):
    print(word, count)
""")]


def page_title(text, pt):
    """Prefer an explicit title, then a subject. Keep user data out of code and attributes."""
    quoted = re.search(r'["“«]([^"”»\n]{1,90})["”»]', text)
    if quoted:
        return quoted[1].strip()
    cleaned = re.sub(r"\s+", " ", text).strip()
    key = fold(cleaned)
    cue = re.search(r"\b(?:sobre|chamad[ao]|intitulad[ao]|titulo|about|named|titled|para|for|de)\s+", key)
    if cue:
        label = cleaned[cue.end():]
        stop = re.search(r"(?:[,;.!?]|\s+(?:com|with|na cor|em html|and include|usando|using)\s+)", fold(label))
        label = label[:stop.start() if stop else 70].strip(" .:,")
        if label:
            return label[:1].upper() + label[1:70]
    return "Meu projeto" if pt else "My project"


def web_page(plan, pt, facts=(), sources=()):
    """Compose local sections from a plan. A page is never mounted inside the chat."""
    title = html.escape(plan["title"], quote=True)
    t = lambda br, en: br if pt else en
    lang = t("pt-BR", "en")
    bg, ink, card = ("#111827", "#f8fafc", "#1f2937") if plan["dark"] else ("#f6f8fc", "#17233a", "#ffffff")
    palette = {"green": ("#12614c", "#64efbe"), "violet": ("#6236bb", "#c4abff"),
               "blue": ("#144db4", "#93c5fd"), "red": ("#b12241", "#ff9ca9")}
    accent = palette[plan["color"]][int(plan["dark"])]
    heading = t("Conheça o projeto", "Explore the project")
    lead = t("Uma visão geral, em três partes.", "An overview in three parts.")
    labels = [(t("Objetivo", "Purpose"), t("Qual problema queremos resolver?", "What problem are we solving?")),
              (t("Método", "Approach"), t("Como vamos trabalhar?", "How will we work?")),
              (t("Resultado", "Outcome"), t("O que muda para você?", "What changes for you?"))]
    if plan["portfolio"]:
        heading, lead = t("Portfólio", "Portfolio"), t("Uma seleção de trabalhos recentes.", "Selected recent work.")
        labels = [(t("Pesquisa", "Research"), t("Da pergunta inicial às primeiras descobertas.", "From the first question to discovery.")),
                  (t("Design", "Design"), t("Do esboço ao protótipo.", "From sketch to prototype.")),
                  (t("Desenvolvimento", "Engineering"), t("Do protótipo à entrega.", "From prototype to launch."))]
    blocks = "\n".join(f'    <article><b>0{i}</b><h2>{a}</h2><p>{b}</p></article>'
                       for i, (a, b) in enumerate(labels, 1))
    credits = ""
    if facts:
        # The only permitted web-derived fields are escaped human-readable text nodes.
        heading = t("Guia de estudo", "Study notes")
        lead = t("Trechos selecionados para estudo. Confira as fontes ao final.",
                 "Selected study excerpts. Check the sources below.")
        blocks = "\n".join(f'    <article><b>{i:02d}</b><p>{html.escape(s)}</p></article>'
                           for i, s in enumerate(facts[:4], 1))
        credit = "".join(f"<li>{html.escape(s)}</li>" for s in sources)
        credits = f'<section><h2>{t("Fontes", "Sources")}</h2><ol>{credit}</ol></section>'
    contact = t("Contato", "Contact")
    form = ""
    if plan["contact"]:
        form = f"""
  <section id="contact"><h2>{contact}</h2>
    <p>{t("Edite o endereço antes de publicar.", "Edit the address before publishing.")}</p>
    <a href="mailto:contato@example.com">contato@example.com</a>
  </section>"""
    if plan["form"]:
        form = f"""
  <section id="contact"><h2>{contact}</h2>
    <p>{t("Prévia local. O envio está desativado.", "Local preview. Submission is disabled.")}</p>
    <form><label>Email <input type="email" autocomplete="off"></label>
      <label>{t("Mensagem", "Message")} <textarea rows="4"></textarea></label>
      <button type="button" disabled>{t("Enviar", "Send")}</button></form>
  </section>"""
    nav = f'<a href="#contact">{contact} ↘</a>' if form else ""
    return [artifact("index.html", f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title}</title>
<style>
* {{box-sizing:border-box}}
body {{margin:0;background:{bg};color:{ink};font:1.05rem/1.6 system-ui,sans-serif}}
main {{width:min(1080px,90%);margin:auto;overflow-wrap:anywhere}}
nav,.cards {{display:flex;gap:1.2rem;flex-wrap:wrap}}
nav {{justify-content:space-between;padding:1.5rem 0;border-bottom:1px solid {accent}}}
header {{padding:clamp(3rem,9vw,8rem) 0}}
h1 {{font-size:clamp(2.5rem,8vw,6rem);line-height:1.04;letter-spacing:-.055em;margin:.2em 0}}
a,b {{color:{accent};font-weight:700;text-underline-offset:.25em}}
article {{background:{card};padding:1.6rem;border-radius:18px;flex:1 1 230px}}
h2 {{line-height:1.2;margin:1.5rem 0 .5rem}}
section,footer {{padding:2rem 0}}
input,textarea,button {{display:block;padding:.75rem;width:min(32rem,100%);margin:.6rem 0;font:inherit}}
</style>
</head>
<body>
<main>
  <nav><b>{heading}</b>{nav}</nav>
  <header><h1>{title}</h1><p>{lead}</p>
    <a href="#overview">{t("Ver destaques", "See highlights")} ↓</a></header>
  <div id="overview" class="cards">
{blocks}
  </div>{credits}{form}
  <footer>© {title}</footer>
</main>
</body>
</html>""")]
