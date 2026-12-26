# Implementation Plan: Tela de pastas

**Branch**: `feature/tela-pastas` (spec em `specs/004-tela-pastas`) | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A página troca a cidade em pixel art por uma grade de pastas. Cada projeto é uma pasta com uma cor da paleta
e o nome. Dentro dela há um selo neutro com ícone e texto do estado. A cor identifica o projeto e nunca o
estado. No topo, uma faixa traz a contagem de projetos por estado. A pasta de quem espera por você ganha
borda grossa e selo invertido, sem trocar de lugar. Tudo é HTML, CSS e SVG inline, sem arquivo de imagem.

A cor sai de uma paleta fixa de 12 cores. O mapa nome → cor fica no `localStorage` do navegador, sem mudar o
servidor. Quem já tem cor não muda. Projeto novo pega a primeira cor livre a partir da cor que o hash do nome
indica (FNV-1a, módulo 12), e acima de 12 projetos a cor pode repetir. Se o `localStorage` falhar, a mesma
função roda sem mapa guardado, só pelo hash. A escolha é uma função pura, `assignColors`, com testes
(research.md, item 2).

Só mudam arquivos da tela em `src/cidadolandia/web`. O servidor, o `GET /state`, o cálculo de estado e o
`watcher.js` ficam como estão. Também sai tudo o que sobrou do pixel art (`art/`, `web/img/`, os testes e o
registro das imagens dele), que é código fora da tela (ver Complexity Tracking).

## Technical Context

**Language/Version**: JavaScript de navegador (módulos ES), CSS e HTML na tela. Python 3.12 no servidor, sem mudança.

**Primary Dependencies**: nenhuma nova, nem de produção nem de teste. Sem build.

**Storage**: só o mapa nome → cor, no `localStorage` do navegador, numa chave só (`cidadolandia.cores`). Nada no servidor, em disco ou em cookie. O que o `localStorage` guarda é validado ao ler, e uma falha nunca derruba a tela.

**Testing**: `pytest` para os arquivos servidos e as regras do CSS e do HTML, e `node --test` para a lógica pura de `state.js` (cor, contagem). Verificação no navegador pelo quickstart.

**Target Platform**: navegador atual e comum no mesmo computador do servidor, em `http://127.0.0.1:<porta>/`.

**Project Type**: página servida pelo próprio servidor local (web-service de um usuário só).

**Performance Goals**: mudança de estado na tela em até 2 s, como hoje. Página completa em até 2 s, sem internet.

**Constraints**: `default-src 'self'` (sem estilo nem script inline, sem `data:`); sem animação nem som; nenhum controle que envie algo; um único `fetch("/state")`; sem endereço externo no texto de nenhum arquivo da tela; o único uso de armazenamento é o mapa de cores, só em `colors.js` e no `main.js`.

**Scale/Scope**: até 12 projetos legíveis numa janela de 1280×720 sem rolagem. Acima disso, rolagem.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Resultado | Por quê |
| --- | --- | --- |
| I. Toda feature tem teste | Passa | Cor e contagem têm teste em `node`. Estrutura, paleta, contraste, ícones, destaque e foco têm teste em `pytest`. O resto vai pelo quickstart. |
| II. Ver é opcional e controlar é opt-in | Passa | A tela não mostra terminal nem tem controle. Pasta com foco não faz nada ao ser ativada (FR-026). Os testes que proíbem `<button>`, `<input>` e `<a>` continuam. |
| III. Servidor só local | Passa | O servidor não muda. Os testes de `Host` e do endereço local continuam. |
| IV. Sem código nem segredos em log | Passa | A tela mostra só nome e estado, e `test_privacy.py` continua valendo para a página e os scripts. O `localStorage` não é log e guarda só nome do projeto e um número de 0 a 11, que a tela já mostra. |
| V. Nada é mesclado sem revisão | Passa | Entra por pull request, com a revisão do mantenedor. |

**Re-check após o design**: continua tudo certo. O design não adiciona rota, rede, escrita em disco do servidor nem controle. A constituição não diz nada sobre armazenamento do navegador, e as regras do projeto (`CLAUDE.md`) só proíbem guardar código, comandos e segredos vindos dos eventos, que o mapa não tem. Por isso o `localStorage` não viola nenhum princípio.

## Project Structure

### Documentation (this feature)

```text
specs/004-tela-pastas/
├── plan.md
├── test-changes.md       # cada teste que sai, ao lado do que entra no lugar
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── folder-screen.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks, ainda não criado
```

### Source Code (repository root)

```text
src/cidadolandia/web/
├── index.html            # muda: sprite de ícones, faixa de contagem, template da pasta
├── main.js               # muda: monta a pasta pelo template, cor, contagem
├── state.js              # muda: acrescenta assignColors e countByState (puras)
├── colors.js             # novo: ler e gravar o mapa de cores no localStorage, com o storage por parâmetro
├── screen.css            # muda: reescrito, pastas, paleta, selo, destaque, foco
├── watcher.js            # igual
└── img/                  # removida

tests/
├── js/state.test.js      # muda: casos de assignColors e de countByState
├── js/colors.test.js     # novo: ler e gravar o mapa, com storage falhando ou com dados inválidos
├── js/main.test.js       # novo (da revisão): o main.js inteiro num DOM de mentira, sem navegador
├── svg_reader.py         # novo: desenha os ícones do sprite em grade, para o teste de silhueta
├── test_svg_reader.py    # novo: testes do svg_reader
├── test_web_files.py     # muda: testes da cidade viram testes da pasta
├── test_image_licenses.py  # muda: sai o que depende das imagens da cidade
├── test_package_data.py  # muda: sai o teste da pasta img
├── test_privacy.py       # muda: sai o pedido às imagens; o teste de pasta da máquina passa a olhar web/
├── test_state_endpoint.py  # muda: os testes de imagem servida viram testes dos arquivos que sobraram
├── test_art_build.py     # removido
├── test_city_images.py   # removido
├── test_png_reader.py    # removido
└── png_reader.py         # removido

art/                      # removida
images-licenses.toml      # fica, sem registros
pyproject.toml            # sai "web/img/*" do package-data
NOTICE, CLAUDE.md         # saem as frases sobre a arte
```

**Structure Decision**: continua a estrutura de página única das features 002 e 003, que é a da pasta
`web/`. Nada de pasta nova.

## Ordem do trabalho e commits

Dois commits, cada um com os testes verdes. Mensagem de uma linha, sem `Co-Authored-By`, como no `CLAUDE.md`.

1. **A tela nova** (`feat: troca a cidade por pastas`, ou mais de um commit se a mudança lógica pedir): `web/`
   novo, `colors.js`, testes novos e testes trocados de `test_web_files.py`. As imagens e o `art/` ainda
   existem, então `test_city_images.py`, `test_image_licenses.py`, `test_package_data.py` e `test_privacy.py`
   seguem passando sem mudança.
2. **A remoção do pixel art** (`chore: remove o pixel art`), separada:
   - Apaga só arquivos que o git já versiona. Conferido em 2026-12-26: os 10 arquivos de `art/`, os 8 PNG de
     `src/cidadolandia/web/img/` e os 4 arquivos de teste (`test_art_build.py`, `test_city_images.py`,
     `test_png_reader.py` e `png_reader.py`) estão todos versionados e não há nenhum arquivo solto nessas
     pastas. Se na hora da remoção aparecer algum que não esteja, para e avisa antes.
   - Muda `images-licenses.toml` (fica sem registros), `pyproject.toml` (sai `web/img/*`),
     `test_image_licenses.py`, `test_package_data.py` e `test_privacy.py` (saem as partes das imagens).
   - No `NOTICE` e no `CLAUDE.md` tira só as frases sobre a arte: no `NOTICE`, o parágrafo das imagens de
     `web/img/`; no `CLAUDE.md`, o comando "Gerar a arte", a nota sobre `art/` no Stack e "A arte é CC0". A regra
     de que toda imagem precisa de registro com licença `MIT` ou `CC0-1.0` continua.

A lista de cada teste que sai, com o que entra no lugar, está em [test-changes.md](./test-changes.md).

## Complexity Tracking

> Você pediu que mudem só os arquivos de `src/cidadolandia/web` e também que saia o pixel art que sobrar. Os
> dois pedidos se encontram aqui: o código do servidor não muda, mas o pixel art vive fora de `web/`.

| Desvio | Por que é preciso | Alternativa mais simples rejeitada porque |
| --- | --- | --- |
| Apagar `art/`, os 4 testes e o leitor de PNG dele | Existiam só para gerar e provar as imagens da cidade, que saem | Deixar quebraria o `pytest` (os testes leem `web/img`) e manteria código morto |
| Apagar de `test_web_files.py`, `test_image_licenses.py`, `test_package_data.py` e `test_privacy.py` só o que prova as imagens ou o visual da cidade | O assunto desses testes deixa de existir | Mantê-los reprovaria. Cada um é trocado por um que prova o mesmo requisito na pasta (research.md, item 8), então nada é enfraquecido |
| `images-licenses.toml` fica, sem registros | Mantém viva a regra do projeto: imagem sem registro reprova | Apagar tiraria a proteção caso uma imagem volte a entrar |
| Tirar `web/img/*` de `pyproject.toml` | Não há mais pasta `img` para empacotar | Deixar é configuração morta |
| `localStorage` para o mapa de cores | Cor estável e distinta para até 12 projetos, sem mudar o servidor (decisão sua, 2026-12-26) | Hash puro repete cor antes do 13º projeto. Guardar no servidor muda o servidor |
| O teste que proibia `localStorage` em qualquer script passa a permitir só no `main.js`, que abre o armazenamento e o entrega ao `colors.js` | O mapa precisa de um lugar para ler e gravar | Manter a proibição inteira impediria a decisão. A regra fica mais estreita para o resto: nenhum outro script, nenhuma outra chave, nenhum `sessionStorage`, cookie ou `indexedDB` (test-changes.md) |
