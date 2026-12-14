![ARA 461 Selo em ação](assets/demo.gif)

<div align="center">

<img src="assets/logo.svg" width="150" alt="Logo do ARA 461 Selo: folha de livro de registro com carimbo APROVADO e selo de cera vermelha">

# ARA 461 — Selo

**Cada licença, com seu selo.**

Auditor local de licenças de dependências e do próprio projeto: lavra cada
dependência num livro de registro de cartório, carimba **APROVADO**,
**REVISAR** ou **IMPEDIDO** e fecha com selo de cera. Roda na sua máquina,
só lê texto local — sem rede e sem executar código auditado.

![print do livro de registro](assets/print.png)

</div>

## O que ele examina

- **Manifests e lockfiles locais**: `package.json`/`package-lock.json`,
  `requirements.txt`/`pyproject.toml`, `go.mod`, `Cargo.toml`/`Cargo.lock`,
  `Gemfile.lock`, `composer.json`/`composer.lock`.
- **Arquivos `LICENSE`/`NOTICE`** da raiz, com identificação heurística do
  texto (MIT, Apache-2.0, GPL, LGPL, BSD, MPL, EPL, Unlicense…).
- **Classificação** de cada licença declarada (SPDX quando houver):
  permissiva (MIT, Apache-2.0, BSD, ISC…), copyleft fraco (LGPL, MPL, EPL),
  copyleft forte (GPL, AGPL), proprietária, desconhecida ou ausente.
- **Licença dupla** com `OR`/`AND`: `MIT OR Apache-2.0` aprova pela opção
  permissiva; `MIT AND GPL-3.0-only` impede num projeto MIT.
- **Conflito com a licença do projeto**: GPL/AGPL dentro de projeto
  permissivo é IMPEDIDO; LGPL/MPL/EPL pedem REVISAR.
- **Dependência sem licença**, `LICENSE` ausente ou divergente do manifest,
  e `NOTICE` exigido (dependência Apache-2.0) e ausente.
- **Veredito por dependência**, nota 0–100 e risco agregado do livro.

## Exemplo lavrado (demo determinística)

Projeto `loja-exemplo`, licença MIT, LICENSE e NOTICE presentes, 7
dependências assentadas:

| folha | dependência | licença | carimbo |
|---|---|---|---|
| fl. 01 | codec-legado@0.9.3 | LGPL-2.1-only | REVISAR |
| fl. 02 | grafico-duplo@2.1.0 | MIT OR Apache-2.0 | APROVADO |
| fl. 03 | lodash@4.17.21 | MIT | APROVADO |
| fl. 04 | motor-copyleft@3.0.0 | GPL-3.0-only | IMPEDIDO |
| fl. 05 | pacote-misterioso@1.0.0 | *(sem licença)* | IMPEDIDO |
| fl. 06 | react@18.3.1 | MIT | APROVADO |
| fl. 07 | typescript@5.5.4 | Apache-2.0 | APROVADO |

Resultado: **4 aprovadas, 1 a revisar, 2 impedidas — nota 65/100, risco
alto**. A pasta [`exemplo/`](exemplo/) traz o mesmo projeto em arquivos
reais (`package.json`, `package-lock.json`, `LICENSE`, `NOTICE`), e
`bin/ara461 scan exemplo` reproduz exatamente esses valores.

![gráfico do livro](assets/grafico.svg)

## Como rodar

Requer apenas Python 3.11+ (biblioteca padrão; Pillow só para regenerar os
assets de imagem).

```bash
./bin/ara461 demo            # exemplo embutido, determinístico
./bin/ara461 scan .          # audita o diretório atual
./bin/ara461 scan ~/meu-app --json
./bin/ara461 scan . --licenca MIT   # força a licença do projeto
./bin/ara461 serve           # livro web em http://127.0.0.1:4610
./bin/ara461 grafico         # regenera assets/grafico.svg
./bin/ara461 help            # ajuda (aceita --help)
```

Ou via Makefile: `make demo`, `make test`, `make serve`, `make grafico`,
`make check`.

## Livro de registro web

`serve` abre em **127.0.0.1:4610** (só localhost) um livro de cartório
antigo: páginas pautadas numeradas por folha, margem vermelha com rubricas,
carimbos de borracha inclinados, fita de cetim e selo de cera vermelha em
relevo que gira ao passar o mouse. **Clicar num carimbo filtra o livro**
pelas folhas daquele veredito. Página única, sem CDN nem fontes externas —
100% offline, só fontes do sistema.

### API JSON

| rota | método | resposta |
|---|---|---|
| `/` | GET | livro de registro (HTML) |
| `/api/demo` | GET | relatório da demo em JSON |
| `/api/saude` | GET | `{"ok": true, "agente": "ara461", ...}` |
| `/api/auditar` | POST | audita o corpo enviado |

```bash
curl -s http://127.0.0.1:4610/api/auditar -H 'Content-Type: application/json' -d '{
  "projeto": {"nome": "meu-app", "licenca": "MIT",
              "tem_license": true, "tem_notice": false},
  "dependencias": [{"nome": "lib-x", "versao": "1.0",
                    "licenca": "GPL-3.0-only", "ecossistema": "npm"}]}'
```

Erros seguem o padrão da família: **400** corpo inválido, **404** rota
desconhecida, **405** método não permitido.

## Testes

```bash
make test
```

46 testes `unittest` cobrindo classificação e aliases SPDX, vereditos
(inclusive dupla OR/AND e NOTICE), valores-âncora da demo, achados do
projeto, todos os parsers, scan da pasta `exemplo/`, gráfico byte a byte,
página do cartório e API (200/400/404/405).

## Estrutura

```
bin/ara461            lançador executável
src/selo/core.py      parsers, classificação, auditoria, demo
src/selo/report.py    relatório em texto (livro de registro)
src/selo/web.py       página do cartório (HTML/CSS/JS embutidos)
src/selo/server.py    servidor 127.0.0.1:4610 + API JSON
src/selo/grafico.py   grafico.svg determinístico
src/selo/cli.py       comandos demo/scan/serve/grafico/help
exemplo/              projeto de exemplo auditável
tests/test_selo.py    46 testes
tools/make_assets.py  gera demo.gif e print.png (820×460) via Pillow
assets/               logo.svg, grafico.svg, demo.gif, print.png
```

## Limitações honestas

- Auditoria **heurística**: lê o que está declarado nos arquivos locais.
  Lockfiles de Python/Go/Rust/Ruby nem sempre trazem a licença de cada
  pacote — nesses casos a dependência entra como "sem licença" até você
  conferir; o Selo prefere carimbar REVISAR/IMPEDIDO a inventar.
- A identificação do texto do `LICENSE` cobre as licenças mais comuns;
  textos exóticos podem ficar sem identificação.
- Compatibilidade entre licenças tem nuances (vínculo dinâmico, exceções
  `WITH`, uso interno × distribuição) que um carimbo não captura.
- **Não é aconselhamento jurídico.** Para decisões de distribuição,
  consulte um advogado especializado.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE). Família ARA 4xx: ferramentas
de dev locais e privadas, um especialista por número, sem mandar seu
código pra nuvem.
