# Assinatura dos instaladores Windows | Windows code signing

## PT-BR

A assinatura Authenticode reduz os alertas de publicador desconhecido, mas não garante reputação SmartScreen instantânea. Certificados autoassinados não resolvem a distribuição pública. Consulte a [documentação da Microsoft para SmartScreen](https://learn.microsoft.com/pt-br/windows/apps/package-and-deploy/smartscreen-reputation).

O build de desenvolvimento continua disponível sem certificado. Para produção, obtenha um certificado de assinatura de código de confiança pública (OV, ou EV quando exigido), com o provedor/token/HSM conforme a CA; confirme elegibilidade e custo. Não envie chaves privadas, PFX ou PIN ao GitHub.

No Windows, instale o SDK (SignTool), WiX e dependências do build. Com o certificado e a chave disponíveis pelo provedor no repositório de certificados adequado:

```powershell
Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert |
    Select-Object Subject, Thumbprint, NotAfter, HasPrivateKey

.\packaging\windows\build.ps1 -RequireSigning -SigningThumbprint 'THUMBPRINT_DO_CERTIFICADO'
```

Para um certificado em LocalMachine\My, use também `-SigningStore LocalMachine`. Use `-SignToolPath` se não estiver no PATH/SDK padrão. O parâmetro `-RequireSigning` aborta sem identidade de assinatura. O build assina o launcher, CLI, DLL Rust e cada MSI, valida a assinatura e o carimbo RFC 3161 e só depois calcula SHA-256. O Python upstream não é modificado. Se uma validação falhar, não publique os artefatos remanescentes do build.

```powershell
Get-ChildItem .\dist\*.msi | Get-AuthenticodeSignature |
    Select-Object Path, Status, SignerCertificate, TimeStamperCertificate
Get-FileHash .\dist\*.msi -Algorithm SHA256
```

Compare os hashes com SHA256SUMS.txt da release oficial. Hash sozinho não prova identidade do publicador. Não desative SmartScreen, Defender ou UAC para instalar o Atlas.

O CI atual do GitHub produz builds sem assinatura até configurar um provedor legítimo de assinatura no ambiente de release. Não há certificado provisionado por esta alteração. A disponibilidade de serviços de assinatura depende da região e identidade do desenvolvedor. Teste o MSI assinado em Windows 10/11 limpos, inclusive atualização sobre a versão anterior.

## EN

For public distribution use a publicly trusted Authenticode code-signing identity with a provider-backed key. The optional build settings above sign project-owned PE files before packaging, sign both MSIs, validate trust and timestamps, and compute checksums only after signing. Unsigned development builds remain possible but must not be described as signed. Never upload signing keys, PFX files or PINs. Microsoft SmartScreen reputation still takes time to establish; signing does not guarantee that warnings disappear.
