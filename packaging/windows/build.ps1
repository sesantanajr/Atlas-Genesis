<#
.SYNOPSIS
  Builds the Atlas Genesis Windows installer (.msi) with every dependency inside.

.DESCRIPTION
  1. Downloads the official Python embeddable distribution (pinned version and SHA-256).
  2. Stages the application: runtime\ (Python), app\ (the three packages, precompiled).
  3. Tests and compiles the Rust policy, then compiles the two launchers (AtlasGenesis.exe, bin\atlas.exe) with the C# compiler
     of the .NET Framework 4.x that ships with Windows.
  4. Builds one MSI per culture with WiX Toolset 5 (wix.exe must be on PATH, with the
     WixToolset.UI.wixext and WixToolset.Util.wixext extensions).

  Output: dist\AtlasGenesis-<version>-x64-<culture>.msi and dist\SHA256SUMS.txt

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
#>
[CmdletBinding()]
param(
    [string]$PythonVersion = '3.14.11',
    [string]$PythonSha256  = '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964',
    [string[]]$Cultures    = @('pt-BR', 'en-US'),
    [string]$OutDir        = '',
    [string]$PythonArchive = '',
    [string]$Library = '',
    [string]$SigningThumbprint = '',
    [string]$SignToolPath = '',
    [ValidateSet('CurrentUser', 'LocalMachine')]
    [string]$SigningStore = 'CurrentUser',
    [string]$SigningTimestampUrl = 'https://timestamp.digicert.com',
    [switch]$RequireSigning
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ------------------------------------------------------ release signing
# The signing key stays in the Windows certificate store / provider (token or HSM).
# Never import a private key or store a certificate password in the repository.
$SigningThumbprint = ($SigningThumbprint -replace '\s','').ToUpperInvariant()
if ($RequireSigning -and -not $SigningThumbprint) {
    throw 'Release signing required: configure a trusted code-signing certificate thumbprint.'
}
if ($SigningThumbprint) {
    if ($SigningThumbprint -notmatch '^[0-9A-F]{40}$') { throw 'Invalid certificate thumbprint.' }
    $Timestamp = [Uri]$SigningTimestampUrl
    if (-not $Timestamp.IsAbsoluteUri -or $Timestamp.Scheme -ne 'https' -or $Timestamp.UserInfo) {
        throw 'Use a trusted HTTPS RFC 3161 timestamp service.'
    }
    $Certificate = Get-Item -LiteralPath "Cert:\$SigningStore\My\$SigningThumbprint" -ErrorAction Stop
    if (-not $Certificate.HasPrivateKey -or $Certificate.NotAfter -le (Get-Date) -or $Certificate.NotBefore -gt (Get-Date)) {
        throw 'Signing certificate is unavailable, expired, not yet valid or has no private key.'
    }
    if (-not $SignToolPath) {
        $tool = Get-Command signtool.exe -ErrorAction SilentlyContinue
        if ($tool) { $SignToolPath = $tool.Source }
        else {
            $sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
            if (Test-Path -LiteralPath $sdk) {
                $candidate = Get-ChildItem -LiteralPath $sdk -Directory |
                    Where-Object { $_.Name -match '^\d+\.\d+\.\d+\.\d+$' } |
                    Sort-Object { [Version]$_.Name } -Descending |
                    ForEach-Object { Join-Path $_.FullName 'x64\signtool.exe' } |
                    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
                    Select-Object -First 1
                if ($candidate) { $SignToolPath = $candidate }
            }
        }
    }
    if (-not $SignToolPath -or -not (Test-Path -LiteralPath $SignToolPath -PathType Leaf)) {
        throw 'SignTool not found. Install the Windows SDK or set -SignToolPath.'
    }
    $SignToolPath = (Resolve-Path -LiteralPath $SignToolPath).Path
} else {
    Write-Warning 'Development build is UNSIGNED. SmartScreen may warn; do not describe it as verified or signed.'
}
function Invoke-AtlasSigning([string]$Path) {
    if (-not $SigningThumbprint) { return }
    $arguments = @('sign','/s','My','/sha1', $SigningThumbprint, '/fd','SHA256',
                   '/tr', $SigningTimestampUrl, '/td','SHA256')
    if ($SigningStore -eq 'LocalMachine') { $arguments += '/sm' }
    & $SignToolPath @arguments $Path
    if ($LASTEXITCODE -ne 0) { throw "SignTool signing failed: $Path" }
    & $SignToolPath verify /pa /v $Path
    if ($LASTEXITCODE -ne 0) { throw "SignTool verification failed: $Path" }
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.Thumbprint -ne $SigningThumbprint -or
        -not $signature.TimeStamperCertificate) {
        throw "Signature, publisher or RFC 3161 timestamp not verified: $Path"
    }
    Write-Host "Verified Authenticode: $Path"
}

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Repo = (Resolve-Path (Join-Path $Here '..\..')).Path
if (-not $OutDir) { $OutDir = Join-Path $Repo 'dist' }
$Work  = Join-Path $Repo ('build\windows-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
Write-Host "Staging in $Work"
$Stage = Join-Path $Work 'stage'

# ---------------------------------------------------------------- version
$Version = (Select-String -Path (Join-Path $Repo 'atlas_genesis\__init__.py') `
            -Pattern '^__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"').Matches[0].Groups[1].Value
Write-Host "Atlas Genesis $Version  (Python $PythonVersion)"

New-Item -ItemType Directory -Force -Path $Stage, $OutDir | Out-Null

# ---------------------------------------------------------------- python
$Zip = Join-Path $Work "python-$PythonVersion-embed-amd64.zip"
$Url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
if ($PythonArchive) {
    $Zip = (Resolve-Path -LiteralPath $PythonArchive).Path
} else {
    Write-Host "Downloading $Url"
    Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
}
$Actual = (Get-FileHash -Algorithm SHA256 $Zip).Hash.ToLowerInvariant()
if ($Actual -ne $PythonSha256.ToLowerInvariant()) {
    throw "SHA-256 mismatch for the Python embeddable package: $Actual (expected $PythonSha256)"
}
$Runtime = Join-Path $Stage 'runtime'
Expand-Archive -Path $Zip -DestinationPath $Runtime
$Pth = Get-ChildItem $Runtime -Filter 'python*._pth' | Select-Object -First 1
$ZipName = (Get-ChildItem $Runtime -Filter 'python*.zip' | Select-Object -First 1).Name
# Paths are relative to the runtime folder; no "import site": nothing outside is loaded.
Set-Content -Path $Pth.FullName -Encoding ascii -Value @($ZipName, '.', '..\app')

# ------------------------------------------------------------------- app
Copy-Item -LiteralPath (Join-Path $Repo 'Iniciar-Atlas-Demo.cmd') -Destination $Stage
$App = Join-Path $Stage 'app'
New-Item -ItemType Directory -Force -Path $App | Out-Null
$Allowed = @('.py', '.js', '.css', '.html', '.webmanifest', '.svg', '.png', '.jpg')
foreach ($pkg in 'atlas_genesis', 'atlas_lab', 'atlas_desktop', 'atlas_research') {
    foreach ($item in (Get-ChildItem -LiteralPath (Join-Path $Repo $pkg) -File -Recurse)) {
        if ($item.Extension -notin $Allowed) { continue }
        $dest = Join-Path $App $item.FullName.Substring($Repo.Length + 1)
        New-Item -ItemType Directory -Path (Split-Path -Parent $dest) -Force | Out-Null
        Copy-Item -LiteralPath $item.FullName -Destination $dest
    }
}
$Rust = Join-Path $Repo 'native\policy.rs'
$Flags = @('--edition', '2021')
if ((rustc -vV) -match '^host: x86_64-pc-windows-gnu') { $Flags += @('-C', 'link-self-contained=yes') }
$TestExe = Join-Path $Work 'policy-tests.exe'
& rustc @Flags --test $Rust -o $TestExe
if ($LASTEXITCODE -ne 0) { throw 'Rust test build failed' }
& $TestExe
if ($LASTEXITCODE -ne 0) { throw 'policy tests failed' }
$Native = Join-Path $Work 'atlas_policy.dll'
& rustc @Flags -O --crate-type cdylib $Rust -o $Native
if ($LASTEXITCODE -ne 0) { throw 'Rust policy build failed' }
Copy-Item $Native (Join-Path $App 'atlas_research')
$Py = Join-Path $Runtime 'python.exe'
& $Py -I -c "from atlas_research.policy import load_policy; p = load_policy(); assert p.engine == 'Rust' and p.studio(1, 'test\ntest') == [0,1000,0]"
if ($LASTEXITCODE -ne 0) { throw 'native policy did not load' }
& $Py -I -B (Join-Path $Here 'companion.py') $App
if ($LASTEXITCODE -ne 0) { throw 'failed to bundle companion dependencies' }
& $Py -I -B -c "from atlas_lab.private import _fernet; f = _fernet(); box = f(f.generate_key()); assert box.decrypt(box.encrypt(b'local')) == b'local'"
if ($LASTEXITCODE -ne 0) { throw 'companion dependencies did not load' }
Copy-Item -LiteralPath (Join-Path $Repo 'docs\atlas-studio.pt-BR.md') -Destination $Stage
if (-not $Library) {
    & $Py -I (Join-Path $Repo 'packaging\offline\build.py')
    if ($LASTEXITCODE -ne 0) { throw 'Offline library build failed' }
    $Library = Join-Path $Repo 'build\cache\ptwiki.sqlite3'
}
$Reference = Join-Path $App 'atlas_genesis\knowledge\ptwiki.sqlite3'
Copy-Item -LiteralPath $Library -Destination $Reference -Force
Copy-Item -LiteralPath (Join-Path $Repo 'packaging\offline\CREDITOS.txt') -Destination $Stage
& $Py -I -c "from atlas_genesis.knowledge.library import describe,search; d=describe(); print(d); assert d['entries']>1000000 and search('fotossintese',direct=True)[0]['exact']"
if ($LASTEXITCODE -ne 0) { throw 'Reference index is missing or incomplete' }
& $Py -I -m compileall -q -j 2 $App
if ($LASTEXITCODE -ne 0) { throw 'compileall failed' }
& $Py -I -c "import sys; sys.path.insert(0, r'$App'); import atlas_desktop.__main__, atlas_desktop.cli, atlas_lab.server, atlas_research.research, ssl; print('imports ok')"
if ($LASTEXITCODE -ne 0) { throw 'the staged application does not import' }
Copy-Item (Join-Path $Repo 'README.md'), (Join-Path $Repo 'README.pt-BR.md') $Stage
Copy-Item (Join-Path $Runtime 'LICENSE.txt') (Join-Path $Stage 'PYTHON-LICENSE.txt')

# -------------------------------------------------------------- launchers
$Icon = Join-Path $Here 'atlas-genesis.ico'
Copy-Item $Icon (Join-Path $Stage 'AtlasGenesis.ico')
$Csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path $Csc)) { throw "C# compiler not found at $Csc" }
$Source = Join-Path $Work 'Launcher.cs'
(Get-Content -Raw (Join-Path $Here 'launcher\Launcher.cs')).Replace('"0.2.0.0"', "`"$Version.0`"") |
    Set-Content -Encoding utf8 $Source
New-Item -ItemType Directory -Force -Path (Join-Path $Stage 'bin') | Out-Null
& $Csc /nologo /optimize+ /platform:anycpu /target:winexe /define:GUI /r:System.Windows.Forms.dll `
       "/win32icon:$Icon" "/out:$(Join-Path $Stage 'AtlasGenesis.exe')" $Source
if ($LASTEXITCODE -ne 0) { throw 'compiling AtlasGenesis.exe failed' }
& $Csc /nologo /optimize+ /platform:anycpu /target:exe "/win32icon:$Icon" `
       "/out:$(Join-Path $Stage 'bin\atlas.exe')" $Source
if ($LASTEXITCODE -ne 0) { throw 'compiling atlas.exe failed' }

# Sign project-owned PE files before WiX embeds them. Do not modify signed upstream Python.
Invoke-AtlasSigning (Join-Path $Stage 'AtlasGenesis.exe')
Invoke-AtlasSigning (Join-Path $Stage 'bin\atlas.exe')
Invoke-AtlasSigning (Join-Path $App 'atlas_research\atlas_policy.dll')

# ------------------------------------------------------------ smoke test
& (Join-Path $Stage 'bin\atlas.exe') --version
if ($LASTEXITCODE -ne 0) { throw 'atlas.exe --version failed' }
& $Py -I -c "import sys; sys.path.insert(0, r'$App'); from atlas_desktop.selftest import run_selftest; sys.exit(run_selftest())"
if ($LASTEXITCODE -ne 0) { throw 'self-test of the staged application failed' }
# Exercise the packaged, disposable lab with the isolated runtime and no system Python.
'quit' | & $Py -I -X utf8 -m atlas_lab.monitor_demo --port 0
if ($LASTEXITCODE -ne 0) { throw 'the packaged monitoring demo failed' }
Get-ChildItem $App -Recurse -Directory -Filter '__pycache__' | Out-Null   # kept: precompiled

# -------------------------------------------------------------------- msi
# Texts with accents live in a UTF-8 JSON file (Windows PowerShell reads .ps1 files as ANSI).
$Texts = Get-Content -Raw -Encoding UTF8 (Join-Path $Here 'texts.json') | ConvertFrom-Json
# Both UI languages use an identical set of staged files, including the reference edition.
# Isolate the cabinet cache by build so an earlier checkout cannot contribute stale data.
$CabCache = Join-Path $Work 'cabinet-cache'
New-Item -ItemType Directory -Force -Path $CabCache | Out-Null
$Sums = @()
foreach ($culture in $Cultures) {
    $t = $Texts.$culture
    $Msi = Join-Path $OutDir "AtlasGenesis-$Version-x64-$culture.msi"
    & wix build (Join-Path $Here 'AtlasGenesis.wxs') -arch x64 -culture $culture -cc $CabCache `
        -ext WixToolset.UI.wixext -ext WixToolset.Util.wixext `
        -bindpath "stage=$Stage\" `
        -d "Version=$Version" -d "IconFile=$Icon" -d "NoticeFile=$(Join-Path $Here 'notice.rtf')" `
        -d "LaunchText=$($t.Launch)" -d "DowngradeText=$($t.Downgrade)" -d "Comments=$($t.Comments)" `
        -pdbtype none -o $Msi
    if ($LASTEXITCODE -ne 0) { throw "wix build failed for $culture" }
    if ((Get-Item $Msi).Length -lt 300MB) { throw 'Offline resources missing in MSI' }
    Invoke-AtlasSigning $Msi
    $hash = (Get-FileHash -Algorithm SHA256 $Msi).Hash.ToLowerInvariant()
    $Sums += "$hash  $(Split-Path -Leaf $Msi)"
    Write-Host "built $Msi"
}

Set-Content -Path (Join-Path $OutDir 'SHA256SUMS.txt') -Value $Sums -Encoding ascii
Write-Host 'done'
