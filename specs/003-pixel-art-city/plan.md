# Implementation Plan: Cidade em pixel art

**Branch**: `feature/cidade-pixel-art` (spec em `specs/003-pixel-art-city`) | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A página da feature 002 troca os blocos coloridos por uma cena de cidade. Cada projeto vira um prédio de
48×48 pixels (3×3 peças de 16×16), mostrado em tamanho inteiro (3×), com uma placa embaixo que traz o nome e o estado em texto. O
estado escolhe qual desenho aparece: oficina com chaminé (trabalhando), torre com farol e placa "!" (esperando
você), casinha de janelas fechadas (parado), prédio com antena e risco (sem sinal) e prédio com "?" (estado
desconhecido). Um sexto desenho, o prédio coberto por lona e andaime, aparece em todos os prédios quando a
conexão cai, junto com o aviso e a palavra "desatualizado" que já existem.

Os desenhos são arquivos PNG guardados em `src/cidadolandia/web/img/` e servidos pelo mesmo servidor, sem
internet. Quem os desenha sou eu, a seu pedido: cada desenho é uma grade de texto em `art/` (um caractere por
pixel), e um script pequeno converte as grades em PNG, o mesmo resultado que o Piskel entregaria. O estilo e o
tamanho de peça (16×16) seguem o [RPG Urban Pack, de Kenney](https://opengameart.org/content/rpg-urban-pack),
mas nenhuma peça dele é copiada. Um leitor de PNG pequeno, só para os testes e sem biblioteca nova, permite ao
teste converter cada desenho para tons de cinza e provar que os estados se distinguem sem a cor (FR-005,
SC-007), e reprovar PNG com metadados que vazariam dado pessoal num repositório público. Um arquivo
`images-licenses.toml` na raiz registra origem, autor e licença de cada imagem, e um teste reprova imagem sem
registro (FR-021). Como a arte é feita com apoio de IA, ela é registrada como `CC0-1.0`, por decisão sua (research.md,
item 7). A arte vem primeiro e a página usa as imagens de verdade (research.md, item 12).

O servidor não muda: o `GET /state`, o cálculo de estado, a consulta a cada segundo e o aviso de conexão
perdida ficam como estão. Só mudam o HTML, o CSS e a função do `main.js` que cria os elementos de cada
projeto. Sem dependência nova e sem etapa de build.

## Technical Context

**Language/Version**: Python 3.12 no servidor (sem mudança de código). JavaScript (módulos ES), HTML, CSS e
PNG no navegador.

**Primary Dependencies**: nenhuma nova. As imagens são servidas pelo `StaticFiles` que já serve a página. No
navegador não entra biblioteca nem CDN (FR-020). PixiJS e TypeScript, citados como proposta no `CLAUDE.md`,
ficam de fora: para uma cena estática com poucos desenhos seriam uma dependência e um build sem ganho (ver
research.md, item 1). Para ler PNG nos testes não entra Pillow: um leitor próprio com `zlib` e `struct`
(research.md, item 5). Se ele der trabalho, Pillow como dependência de desenvolvimento fica como alternativa e
só entra com a sua aprovação.

**Storage**: N/A. As imagens são arquivos versionados no repositório. O estado continua só em memória.

**Testing**: pytest para os desenhos (formato PNG, tamanho, sem metadados, distinção em tons de cinza), para o
leitor de PNG, para o registro de licenças, para o servir das imagens (tipo de conteúdo e cabeçalhos), para o CSS (cada estado aponta para o seu
desenho) e para o pacote (as imagens entram no `package-data`). `node --test` continua cobrindo `state.js` e
`watcher.js`, que não mudam. O trecho de DOM do `main.js` segue sem teste automático, como na feature 002, e
é conferido no quickstart, num navegador de verdade e com os seus olhos (a arte só se julga olhando).

**Target Platform**: macOS e Linux na máquina do usuário. Navegador atual no mesmo computador. Node 22.7 ou
mais novo, só para os testes da tela.

**Project Type**: serviço local (web-service) que também serve uma página, num projeto único.

**Performance Goals**: os mesmos da feature 002 (mudança de estado em até 2 s, abrir em até 2 s, aviso de queda
em até 5 s, recuperação em até 10 s). A cena completa, com as imagens, aparece em até 2 s (SC-003): são 8
arquivos PNG de poucos KB, servidos de `127.0.0.1`.

**Constraints**: só `127.0.0.1`, com o filtro de `Host` valendo também para as imagens. A política
`default-src 'self'` continua igual, então nenhuma imagem pode ser `data:` nem de outro endereço. A tela só faz
`GET /state` e não tem controle algum. O desenho do prédio de "desatualizado" precisa estar na página antes de
a conexão cair, porque com o servidor fora do ar ele não poderia mais ser baixado (research.md, item 4).
Sem animação, sem personagens e sem som. Textos em português, código em inglês, comentários de código e de
configuração em minúsculas.

**Scale/Scope**: um usuário, dezenas de projetos (SC-012 confere 20), uma ou duas abas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano atende | Resultado |
| --- | --- | --- |
| I. Toda feature tem teste | Testes novos para os desenhos, o registro de licenças, o servir das imagens e o pacote, e testes ajustados da tela (seletores e mapa estado → desenho). A lógica em JavaScript já testada não muda. O DOM do `main.js` segue sem teste automático e é conferido no quickstart (ver research.md, item 9). | Passa, com a lacuna anotada |
| II. A cidade só observa | Nada novo no servidor: só `GET /`, os arquivos da página, as imagens e `GET /state`, todos de leitura. A página continua sem botão, campo, formulário nem link, e o único pedido do JavaScript continua sendo `GET /state`. Os testes de varredura da feature 002 seguem valendo. | Passa |
| III. Servidor só local | O bind continua fixo em `127.0.0.1` e o `TrustedHostMiddleware` cobre as imagens como cobre a página. As imagens vêm do próprio servidor, sem CDN. Um teste procura endereço externo e `data:` também no CSS. | Passa |
| IV. Sem código nem segredos em log | O `/state` não muda e só leva nome, estado e rótulo. As imagens não carregam dado nenhum do projeto: são desenhos fixos escolhidos pelo estado. O log de acesso continua desligado. Um teste reprova PNG com metadados de texto ou de data, que poderiam levar nome de usuário ou caminho para o repositório público. | Passa |
| V. Nada é mesclado sem revisão | Processo: a implementação vai nesta branch e só entra na `main` com a sua revisão. A arte e o registro de licenças dependem do seu olho e da sua escolha de licença (research.md, item 7). | Passa |

Depois do desenho da fase 1 a avaliação continua igual: nenhum item mudou.

## Project Structure

### Documentation (this feature)

```text
specs/003-pixel-art-city/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── city-screen.md
│   └── image-assets.md
├── checklists/
│   └── requirements.md
└── tasks.md             # criado por /speckit-tasks
```

### Source Code (repository root)

```text
src/cidadolandia/
├── api.py, snapshot.py         # sem mudança
└── web/
    ├── state.js, watcher.js    # sem mudança
    ├── index.html              # muda: a lista de blocos vira a lista da cidade (#city)
    ├── screen.css              # muda: céu, horizonte, lote, placa, camadas e visual de desatualizado
    ├── main.js                 # muda: a função que cria os elementos de cada projeto
    └── img/                    # novo: desenhos em pixel art (PNG) gerados de art/
        ├── working.png         #   trabalhando (48×48)
        ├── waiting.png         #   esperando você (48×48)
        ├── stopped.png         #   parado (48×48)
        ├── no_signal.png       #   sem sinal (48×48)
        ├── unknown.png         #   estado desconhecido (48×48)
        ├── stale.png           #   conexão perdida, desatualizado (48×48)
        ├── ground.png          #   calçada e rua, em faixa que se repete (48×16)
        └── skyline.png         #   horizonte distante, em faixa que se repete (96×32)

art/                            # novo: a fonte dos desenhos
├── build.py                    #   converte as grades em PNG (só IHDR, IDAT e IEND) e escreve em web/img
├── palette.txt                 #   a paleta: uma letra por cor
└── *.txt                       #   uma grade por desenho (working, waiting, stopped, no_signal, unknown, stale,
                                #   ground, skyline)

images-licenses.toml            # novo: origem, autor e licença de cada imagem
pyproject.toml                  # package-data passa a incluir web/img/*
CLAUDE.md                       # regra do registro de licenças e a stack sem PixiJS

tests/
├── png_reader.py               # novo: leitor de PNG só para os testes (zlib e struct)
├── test_png_reader.py          # novo: o leitor, com PNGs pequenos montados na memória
├── test_art_build.py           # novo: o PNG gerado das grades é idêntico ao do repositório
├── test_city_images.py         # novo: formato, tamanho, sem metadados e distinção em tons de cinza
├── test_image_licenses.py      # novo: toda imagem registrada, nenhum registro órfão, licença permitida
├── test_package_data.py        # novo: todo arquivo de web/ entra no pacote
├── test_web_files.py           # ajustado: seletores da cidade e mapa estado → desenho
├── test_state_endpoint.py      # ajustado: imagens servidas com o tipo e os cabeçalhos certos
└── js/                         # sem mudança
```

**Structure Decision**: continua um projeto só, e a mudança fica toda dentro de `web/` mais um arquivo de
registro na raiz. O registro fica fora de `web/` de propósito: tudo o que está em `web/` é servido pelo
servidor, e o registro é para quem lê o repositório, não para o navegador. `state.js`, `watcher.js`,
`snapshot.py` e `api.py` não mudam, o que mantém a lógica já testada e o contrato do `/state` intactos.

## Complexity Tracking

Sem violações da constituição. Nada a justificar.
