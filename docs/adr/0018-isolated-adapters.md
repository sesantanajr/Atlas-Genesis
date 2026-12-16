# ADR 0018 · Adaptadores opcionais e acesso privado

Proposed · 2026-12-16 · Validação local

**Motivação.** Um leitor de metas não precisa de controle do computador. A autorização administrativa do Lab se limita ao operador local.

**Decisão.** Separar o gateway em processo e porta próprios. Pareamento efêmero, sessões revogáveis, origem HTTPS esperada, CSRF e permissões por meta. O gateway abre o SQLite com `mode=ro`. A biblioteca opcional `cryptography` implementa Fernet para autenticação dos dados da sessão e backups de laboratório com chaves distintas. O OCR fica no host e usa Pillow para limitar e ler imagens e pytesseract para obter palavras e regiões do Tesseract. O núcleo e a demonstração local mantêm apenas a biblioteca padrão. Catálogos imutáveis transportam observações autorizadas ao trabalhador cognitivo.

**Alternativa.** Encaminhar a interface administrativa daria acesso a operações de treinamento, pesquisa e ações locais. Implementar criptografia ou OCR no núcleo ampliaria a superfície de confiança.

**Custo e risco.** Dependências opcionais, chaves sob custódia do operador e memória para a exportação lógica. O código de pareamento é confidencial. O rótulo de dispositivo não comprova identidade física. O arquivo em uso fica legível no disco. Acesso real requer ensaio independente.

**Teste.** [Sessão, restauração e rejeições](../../tests/test_companion.py), [transportes injetados](../../tests/test_read_adapters.py) e [Chrome com ponte WSGI sintética](../tools/monitor-ui.cjs).

**Reversão.** Revogar o pareamento, encerrar o processo, remover apenas a rota de teste e descartar o ambiente virtual opcional. O Lab continua local. [Procedimento e fontes](../privacidade-evolucao.md).
