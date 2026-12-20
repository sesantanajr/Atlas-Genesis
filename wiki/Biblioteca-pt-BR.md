# Biblioteca offline e memória pessoal · 0.9.0

[Início](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [English](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) · [Baixar o MSI](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.0/AtlasGenesis-0.9.0-x64-pt-BR.msi) · [Guia completo](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md)

A Biblioteca reúne duas fontes de informação. O acervo enciclopédico acompanha a instalação. As lembranças pessoais pertencem ao seu perfil e sobrevivem à atualização do programa.

![Busca por Sistema Solar](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/biblioteca.png)

## Consulte uma referência

Use `offline: fotossíntese`, `pesquise offline astronomia` ou `compare energia solar e energia eólica`. O primeiro comando também aceita palavras sem acento. Comparar mostra trechos e termos compartilhados quando encontrados. Se um título direto falhar, experimente a caixa de busca da Biblioteca com termos mais curtos.

A coleção contém 1.111.309 introduções de verbetes da [Wikipédia em português de novembro de 2023](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). Ocupa cerca de 923 MB. O índice SQLite FTS5 inclui os títulos e os primeiros 350 caracteres. Cada texto tem até 1.800 caracteres. A conversa usa um trecho mais curto. Os artigos podem ter mudado desde a extração. [Créditos e licença](https://github.com/sesantanajr/Atlas-Genesis/blob/main/packaging/offline/CREDITOS.txt)

Ao clicar em **Ajudou** ou **Não era isso**, você altera a ordem dos resultados para a consulta correspondente. A influência diminui com o tempo. Em **Biblioteca** é possível zerar as avaliações.

## Ensine e revise

1. Digite `observação: sala da reunião = sala 3`. A informação fica provisória por 7 dias. Um assunto com alta afinidade pode ficar 14 dias.
2. Se confirmar a mesma informação pelo menos 24 horas depois e antes de vencer, o Atlas a consolida por 120 dias. Ler a resposta novamente não constitui confirmação.
3. Use `aprenda: banco do projeto = SQLite` para fixar uma lembrança sem vencimento. Abra outra conversa e escreva `banco do projeto?`.
4. Se ensinar `aprenda: banco do projeto = PostgreSQL`, a resposta fica suspensa. Em **Biblioteca**, escolha **Manter anterior** ou **Usar nova**.

![Revisão das lembranças](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/lembrancas.png)

**Carregar texto** aceita TXT e Markdown de até 3.600 caracteres. Revise o conteúdo antes de salvar. Use `minhas notas: projeto` para localizar as notas. Para apagar somente a nota, use `esqueça a nota: banco do projeto`. A conversa mantém seu próprio histórico. Evite registrar dados sensíveis. O banco pessoal não é criptografado pelo Atlas.

[Como funciona a pesquisa web](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) · [Instalação no Windows](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Como gerar a coleção pelo código-fonte](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md#recriar-o-acervo-ao-usar-o-código-fonte)
