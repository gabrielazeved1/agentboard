# Implementation Plan: Tela de estado no navegador

**Branch**: `feature/tela-cidade` (spec em `specs/002-browser-state-screen`) | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

## Summary

O servidor da feature 001 passa a servir também uma página para o navegador, no mesmo endereço e na
mesma porta (`http://127.0.0.1:<porta>/`). A página consulta `GET /state` a cada segundo, recebe o
estado de cada projeto (nome, estado e rótulo em português) e mantém um bloco por projeto, trocando só
o texto e a cor dos blocos que mudaram. Se uma consulta falha ou passa de 2 s, a página mostra um
aviso de conexão perdida, marca os blocos como desatualizados e segue tentando; na primeira consulta
que funciona, tudo volta ao normal sozinho. O estado vem do mesmo `Tracker` que alimenta o terminal,
então tela e terminal nunca discordam. A página é HTML, CSS e JavaScript puros, sem etapa de build e
sem dependência nova.

## Technical Context

**Language/Version**: Python 3.12 no servidor. JavaScript (módulos ES, sem TypeScript) no navegador.

**Primary Dependencies**: nenhuma nova. A página é servida pelo `StaticFiles` do Starlette, que já vem com
o FastAPI. No navegador não entra biblioteca nem CDN (FR-021). Para testar a lógica em JavaScript uso o
executor de testes que vem no Node (`node --test`), sem pacote npm. Ver research.md, itens 3 e 9.

**Storage**: N/A. O estado continua só em memória, como na feature 001.

**Testing**: pytest para o endpoint, os cabeçalhos e os arquivos da página. `node --test` para a lógica
da tela (planejar as mudanças dos blocos e o laço de consulta e reconexão). O trecho que mexe no DOM é
pequeno e fica coberto pelo quickstart, num navegador de verdade.

**Target Platform**: macOS e Linux na máquina do usuário. Navegador atual no mesmo computador. Node 22.7
ou mais novo, só para rodar os testes da tela (na máquina há o 25.9).

**Project Type**: serviço local (web-service) que também serve uma página, num projeto único.

**Performance Goals**: mudança de estado na tela em até 2 s (SC-002), estado inicial em até 2 s
(SC-003), aviso de queda em até 5 s (SC-004) e recuperação em até 10 s (SC-005). Consulta a cada 1 s
com limite de 2 s por consulta. Resposta do `/state` sem I/O: só lê o `Tracker` em memória.

**Constraints**: só `127.0.0.1`, com filtro de `Host` valendo também para a página e o `/state`. A tela
só faz `GET /state` e não tem botão, campo nem formulário. Só nome e estado saem do servidor, nunca
pasta, código, comando nem segredo. Falha na tela ou no `/state` não afeta o `POST /events` nem o Claude
Code. Textos da tela em português e código em inglês. Comentários em minúsculas, como no resto do projeto.

**Scale/Scope**: um usuário, dezenas de projetos, uma ou duas abas abertas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano atende | Resultado |
| --- | --- | --- |
| I. Toda feature tem teste | pytest cobre o conteúdo e os cabeçalhos do `/state`, o `Host` não local, a página sem controles nem endereço externo e a ausência de pasta e de marcador secreto nas respostas. `node --test` cobre a lógica da tela. O trecho de DOM, que não tem teste automático, é validado no quickstart (ver research.md, item 9). | Passa, com a lacuna anotada |
| II. A cidade só observa | Só existem `GET /` e `GET /state`, ambos de leitura. A página não tem botão, campo nem formulário, e o único pedido que o JavaScript faz é `GET /state`. Um teste procura controles e outros métodos HTTP nos arquivos da página. | Passa |
| III. Servidor só local | O bind continua fixo em `127.0.0.1`. O `TrustedHostMiddleware` já cobre todas as rotas, então a página e o `/state` recusam `Host` não local, inclusive contra DNS rebinding. Não há CORS, então outra página aberta no navegador não consegue ler o `/state`. | Passa |
| IV. Sem código nem segredos em log | O `/state` devolve só nome, estado e rótulo. O log de acesso do Uvicorn continua desligado, o que importa porque a tela faz 1 pedido por segundo. O JavaScript não escreve no console o que recebe. Um teste procura a pasta do projeto e um marcador secreto nas respostas. | Passa |
| V. Nada é mesclado sem revisão | Processo, não código: a implementação vai nesta branch e só entra na `main` com a sua revisão. | Passa |

Depois do desenho da fase 1 a avaliação continua igual: nenhum item mudou.

## Project Structure

### Documentation (this feature)

```text
specs/002-browser-state-screen/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── state-endpoint.md
│   └── screen.md
├── checklists/
│   └── requirements.md
└── tasks.md             # criado por /speckit-tasks
```

### Source Code (repository root)

```text
src/cidadolandia/
├── api.py                      # já existe: ganha GET /state, a página estática e os cabeçalhos
├── snapshot.py                 # novo: estados do Tracker → lista de nome, estado e rótulo
└── web/                        # novo: o que o navegador recebe
    ├── index.html              # estrutura: título, aviso, lista de blocos
    ├── screen.css              # cores dos estados, aviso, bloco desatualizado
    ├── state.js                # lógica pura: validar a resposta, planejar as mudanças dos blocos
    ├── watcher.js              # laço de consulta, limite de tempo, conectada ou perdida
    └── main.js                 # liga tudo ao DOM e ao fetch (única parte sem teste automático)

pyproject.toml                  # inclui src/cidadolandia/web nos dados do pacote

tests/
├── test_snapshot.py            # novo
├── test_state_endpoint.py      # novo: /state, Host, cabeçalhos, página servida
├── test_web_files.py           # novo: sem controles, sem endereço externo, só GET
├── test_privacy.py             # já existe: ganha os casos do /state e da página
└── js/
    ├── state.test.js           # novo
    └── watcher.test.js         # novo
```

**Structure Decision**: continua um projeto só. O servidor só ganha uma rota e um arquivo pequeno
(`snapshot.py`), e a página fica em `web/`, separada do Python. A lógica do navegador é dividida para
poder ser testada sem navegador: `state.js` e `watcher.js` não tocam o DOM nem o `fetch` de verdade
(recebem tudo por parâmetro), e só o `main.js` os liga ao navegador. `display.py` não muda: `snapshot.py`
reaproveita os rótulos dele, para tela e terminal usarem sempre os mesmos textos.

## Complexity Tracking

Sem violações da constituição. Nada a justificar.
