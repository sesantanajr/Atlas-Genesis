# Atlas Genesis 0.9.0

[Home](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home) · [Windows](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Arquivos-no-chat)

## Files in chat

Ask for the result directly. Local builders prepare supported files from the request. You can preview, copy or download them. Atlas never runs these drafts. With permission, it can check for expected terms on specific documentation pages. Matches show what was found. They cannot validate a script in your environment.

| Ask | Output |
| --- | --- |
| `Create a Windows 11 maintenance script for Intune remediation` | Detection and remediation PowerShell files for Windows component store health |
| `Create a PowerShell inventory script for Windows in CSV` | OS version and free disk space in a new CSV |
| `Create a Python CSV to JSON converter without duplicates` | UTF-8 flat table conversion. Reverse direction and semicolon delimiters supported. |
| `Write JavaScript code to count words` | Node.js text statistics. Python is also supported. |
| `Create an HTML portfolio titled "My work" with a dark theme` | A responsive HTML page with local CSS and optional contact section. A form is a non-submitting preview. |
| `Change the color to green` then `Save this style` | Edit the previous page, then remember color and theme across chats. Use `Forget style` to remove the preference. |
| `Create an HTML page about fotossíntese offline` | Escaped extracts and credits from the Portuguese edition |
| `Make a study plan about fotossíntese in 5 days` | Study text, recall questions and answers. Plans support 1–30 days, plus summaries and flashcards. |

![Intune files and documentation checks](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/entregas.png)

The Intune example scopes maintenance to component store health. Detection returns 1 only for a repairable image. The default `CheckHealth` inspects existing flags. Ask for a full scan to use `ScanHealth`. Remediation checks again, uses `RestoreHealth` if indicated and verifies the result. Code 2 requests manual review. Windows Update may be required. No automatic restart. Review signing policy, use UTF-8 and pilot in 64-bit system context. See [Microsoft Intune](https://learn.microsoft.com/en-us/intune/device-management/tools/deploy-remediations) and [DISM](https://learn.microsoft.com/en-us/powershell/module/dism/repair-windowsimage?view=windowsserver2025-ps).

Local draft files are available in the most recent 30 messages. Save study files made from web extracts before leaving the active response. A reopened conversation retains source references. Web text is kept out of program code and escaped in educational HTML. The builders cover a bounded range of requests. For other tasks Atlas can ask for details or offer research.

[Intent and source rules](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/dialogue/workshop.py) · [File builders](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/dialogue/recipes.py) · [Regression tests](https://github.com/sesantanajr/Atlas-Genesis/blob/main/tests/test_workshop.py)
